"""Password accounts and revocable sessions; credentials never enter study JSON."""

import hashlib
import re
import secrets
import sqlite3
import threading
import uuid
from http.cookies import SimpleCookie

from .identity import BrowserIdentities, RequestBudget
from .storage import ApiError


COOKIE_NAME = '__Host-replay-account'
SESSION_SECONDS = 30 * 86400
SCRYPT_N, SCRYPT_R, SCRYPT_P = 2 ** 14, 8, 5
_PREFIX = f'scrypt${SCRYPT_N}${SCRYPT_R}${SCRYPT_P}$'
_USERNAME = re.compile(r'[a-z][a-z0-9_]{2,31}\Z', re.ASCII)
_GENERIC = 'Логин или пароль не подходят.'
LOCKOUT_SECONDS = 15 * 60
LOCKOUT_ATTEMPTS = 5
MAX_FAILURE_KEYS = 5000


def username(value):
    if not isinstance(value, str) or len(value) > 64:
        raise ApiError(400, 'Логин: 3–32 латинские буквы, цифры или _. Начни с буквы.')
    result = value.strip().lower()
    if not _USERNAME.fullmatch(result):
        raise ApiError(400, 'Логин: 3–32 латинские буквы, цифры или _. Начни с буквы.')
    return result


def password(value):
    if (not isinstance(value, str) or not 12 <= len(value) <= 128
            or any(ord(c) < 32 or ord(c) == 127 or 0xD800 <= ord(c) <= 0xDFFF for c in value)):
        raise ApiError(400, 'Пароль: от 12 до 128 символов. Можно использовать несколько слов.')
    return value


def _derive(value, salt):
    return hashlib.scrypt(value.encode('utf8'), salt=salt, n=SCRYPT_N,
                          r=SCRYPT_R, p=SCRYPT_P, maxmem=32 * 1024 * 1024, dklen=32)


def hash_password(value):
    salt = secrets.token_bytes(16)
    return _PREFIX + salt.hex() + '$' + _derive(value, salt).hex()


def verify_password(value, encoded):
    # Unknown accounts and malformed stored hashes still perform the same KDF.
    salt, expected, known = b'\x00' * 16, b'\x00' * 32, False
    if isinstance(encoded, str) and encoded.startswith(_PREFIX):
        parts = encoded[len(_PREFIX):].split('$')
        if len(parts) == 2 and re.fullmatch(r'[0-9a-f]{32}', parts[0]) and re.fullmatch(r'[0-9a-f]{64}', parts[1]):
            salt, expected, known = bytes.fromhex(parts[0]), bytes.fromhex(parts[1]), True
    result = secrets.compare_digest(_derive(value, salt), expected)
    return result and known


def _digest(value):
    return hashlib.sha256(value.encode('ascii')).hexdigest()


def _new_recovery():
    compact = secrets.token_hex(16).upper()
    return '-'.join(compact[i:i + 4] for i in range(0, len(compact), 4)), _digest(compact)


def _recovery_digest(value):
    if not isinstance(value, str) or len(value) > 80:
        return '0' * 64
    compact = value.replace('-', '').replace(' ', '').upper()
    return _digest(compact) if re.fullmatch(r'[A-F0-9]{32}', compact) else '0' * 64


def cookie(token, name=COOKIE_NAME, *, secure=True, clear=False):
    result = SimpleCookie()
    result[name] = '' if clear else token
    result[name].update({'path': '/', 'httponly': True, 'samesite': 'Lax', 'secure': secure,
                         'max-age': 0 if clear else SESSION_SECONDS})
    if clear:
        result[name]['expires'] = 'Thu, 01 Jan 1970 00:00:00 GMT'
    return result[name].OutputString()


class Accounts:
    """One KDF at a time limits memory on the pilot's small hosting instance."""
    def __init__(self, store, max_accounts=10000):
        self.store, self.max_accounts = store, max_accounts
        self.budget = RequestBudget()
        self.hash_slot = threading.BoundedSemaphore(1)

    def _throttle(self, action, name, address):
        # Do not trust forwarded headers, and never place raw identifiers in keys.
        account_key = hashlib.sha256(str(name)[:128].strip().lower().encode('utf8', errors='replace')).hexdigest()
        ip_key = hashlib.sha256(str(address)[:128].encode('utf8', errors='replace')).hexdigest()
        self.budget.consume('auth-global', 120, 600)
        self.budget.consume('auth-ip:' + ip_key, 60, 600)
        self.budget.consume('auth-user:' + action + ':' + account_key, 5 if action == 'recover' else 10, 600)

    def _hash(self, callback):
        if not self.hash_slot.acquire(blocking=False):
            raise ApiError(503, 'Вход сейчас занят. Попробуй ещё раз через несколько секунд.')
        try:
            return callback()
        finally:
            self.hash_slot.release()

    @staticmethod
    def _failure_key(name):
        return hashlib.sha256(name.encode('ascii')).hexdigest()

    @staticmethod
    def _locked(row, now):
        if row and row[2] > now:
            error = ApiError(429, 'Слишком много неверных попыток. Попробуй через 15 минут или восстанови доступ.')
            error.retry_after = max(1, int(row[2] - now + 0.999))
            raise error

    def _check_lock(self, conn, key, now):
        row = conn.execute('SELECT failures,window_start,blocked_until,updated_at FROM auth_failures WHERE account_key=?',
                           (key,)).fetchone()
        self._locked(row, now)
        return row

    def _wrong_password(self, conn, key, now):
        row = self._check_lock(conn, key, now)
        # Consecutive failures reset after 15 quiet minutes, measured from the
        # latest failure; an old first-attempt timestamp cannot reset an active
        # guessing sequence. Expired locks reset without extending a live lock.
        failures = row[0] + 1 if row and row[3] > now - LOCKOUT_SECONDS and not row[2] else 1
        started = row[1] if failures > 1 else now
        blocked = now + LOCKOUT_SECONDS if failures >= LOCKOUT_ATTEMPTS else 0
        conn.execute('DELETE FROM auth_failures WHERE updated_at<=? AND blocked_until<=?',
                     (now - LOCKOUT_SECONDS, now))
        if row is None and conn.execute('SELECT COUNT(*) FROM auth_failures').fetchone()[0] >= MAX_FAILURE_KEYS:
            raise ApiError(503, 'Вход сейчас занят. Попробуй позже.')
        conn.execute('''INSERT INTO auth_failures VALUES (?,?,?,?,?) ON CONFLICT(account_key)
            DO UPDATE SET failures=excluded.failures,window_start=excluded.window_start,
            blocked_until=excluded.blocked_until,updated_at=excluded.updated_at''',
                     (key, failures, started, blocked, now))
        return blocked

    @staticmethod
    def _wrong_error(blocked, now):
        if blocked:
            error = ApiError(429, 'Слишком много неверных попыток. Попробуй через 15 минут или восстанови доступ.')
            error.retry_after = max(1, int(blocked - now + 0.999))
            return error
        return ApiError(401, _GENERIC)

    def resolve(self, header, name=COOKIE_NAME):
        token = BrowserIdentities.token(header, name)
        if token is None:
            return None
        with self.store.transaction(write=False) as conn:
            row = conn.execute('''SELECT a.id,a.username FROM auth_sessions s JOIN accounts a ON a.id=s.account_id
                WHERE s.token_hash=? AND s.expires_at>?''', (_digest(token), self.store.clock())).fetchone()
        return {'id': row[0], 'username': row[1]} if row else None

    def _issue(self, conn, account_id):
        now = self.store.clock()
        conn.execute('DELETE FROM auth_sessions WHERE expires_at<=?', (now,))
        # Bound sessions per account without deleting account or progress records.
        conn.execute('''DELETE FROM auth_sessions WHERE account_id=? AND token_hash NOT IN
            (SELECT token_hash FROM auth_sessions WHERE account_id=? ORDER BY created_at DESC LIMIT 9)''',
                     (account_id, account_id))
        token = secrets.token_urlsafe(32)
        conn.execute('INSERT INTO auth_sessions VALUES (?,?,?,?)',
                     (_digest(token), account_id, now, now + SESSION_SECONDS))
        return token

    def register(self, raw_username, raw_password, *, guest_owner=None, address=''):
        self._throttle('register', raw_username, address)
        name, value = username(raw_username), password(raw_password)
        # Reject a full store or duplicate before the expensive password KDF;
        # the transaction below repeats both checks to handle racing requests.
        with self.store.transaction(write=False) as conn:
            if conn.execute('SELECT COUNT(*) FROM accounts').fetchone()[0] >= self.max_accounts:
                raise ApiError(503, 'Регистрация временно недоступна.')
            if conn.execute('SELECT 1 FROM accounts WHERE username=?', (name,)).fetchone():
                raise ApiError(409, 'Этот логин уже занят. Выбери другой.')
        encoded = self._hash(lambda: hash_password(value))
        recovery, recovery_hash = _new_recovery()
        now = self.store.clock()
        try:
            with self.store.transaction() as conn:
                if conn.execute('SELECT COUNT(*) FROM accounts').fetchone()[0] >= self.max_accounts:
                    raise ApiError(503, 'Регистрация временно недоступна.')
                account_id = uuid.uuid4().hex
                # Attaching the valid current guest keeps its owner ID and history.
                # Revocation in this transaction prevents its old cookie reading the account.
                if (isinstance(guest_owner, str) and re.fullmatch(r'[a-f0-9]{32}', guest_owner)
                        and conn.execute('SELECT 1 FROM browser_identities WHERE owner_id=? AND expires_at>?', (guest_owner, now)).fetchone()
                        and not conn.execute('SELECT 1 FROM accounts WHERE id=?', (guest_owner,)).fetchone()):
                    account_id = guest_owner
                    conn.execute('DELETE FROM browser_identities WHERE owner_id=?', (guest_owner,))
                conn.execute('INSERT INTO accounts VALUES (?,?,?,?,?,?)',
                             (account_id, name, encoded, recovery_hash, now, now))
                token = self._issue(conn, account_id)
        except sqlite3.IntegrityError:
            raise ApiError(409, 'Этот логин уже занят. Выбери другой.') from None
        return {'id': account_id, 'username': name}, token, recovery

    def login(self, raw_username, raw_password, *, address=''):
        self._throttle('login', raw_username, address)
        try:
            name = username(raw_username)
        except ApiError:
            raise ApiError(401, _GENERIC) from None
        key = self._failure_key(name)
        # An invalid/short password is still a failed attempt for a valid login.
        # Its bounded dummy value keeps account-existence timing equivalent.
        valid_shape = (isinstance(raw_password, str) and 1 <= len(raw_password) <= 128
                       and not any(ord(c) < 32 or ord(c) == 127 or 0xD800 <= ord(c) <= 0xDFFF for c in raw_password))
        value = raw_password if valid_shape else 'invalid password input'
        with self.store.transaction(write=False) as conn:
            self._check_lock(conn, key, self.store.clock())
            row = conn.execute('SELECT id,password_hash FROM accounts WHERE username=?', (name,)).fetchone()
        valid = self._hash(lambda: verify_password(value, row[1] if row else None)) and valid_shape
        blocked, failed = 0, False
        with self.store.transaction() as conn:
            now = self.store.clock()
            self._check_lock(conn, key, now)
            current = conn.execute('SELECT password_hash FROM accounts WHERE id=?', (row[0],)).fetchone() if row else None
            if not valid or not current or not secrets.compare_digest(current[0], row[1]):
                blocked = self._wrong_password(conn, key, now)
                failed = True
            else:
                conn.execute('DELETE FROM auth_failures WHERE account_key=?', (key,))
                token = self._issue(conn, row[0])
        # Raising inside the transaction would roll back the failure counter.
        if failed:
            raise self._wrong_error(blocked, now)
        return {'id': row[0], 'username': name}, token

    def revoke(self, header, name=COOKIE_NAME):
        token = BrowserIdentities.token(header, name)
        if token:
            with self.store.transaction() as conn:
                conn.execute('DELETE FROM auth_sessions WHERE token_hash=?', (_digest(token),))

    def change_password(self, account, current_password, new_password, *, address=''):
        self._throttle('change-password', account['username'], address)
        value = password(new_password)
        key = self._failure_key(account['username'])
        valid_shape = (isinstance(current_password, str) and 1 <= len(current_password) <= 128
                       and not any(ord(c) < 32 or ord(c) == 127 or 0xD800 <= ord(c) <= 0xDFFF for c in current_password))
        old = current_password if valid_shape else 'invalid password input'
        with self.store.transaction(write=False) as conn:
            self._check_lock(conn, key, self.store.clock())
            row = conn.execute('SELECT password_hash FROM accounts WHERE id=?', (account['id'],)).fetchone()
        valid = self._hash(lambda: verify_password(old, row[0] if row else None)) and valid_shape
        if not valid:
            with self.store.transaction() as conn:
                now = self.store.clock()
                blocked = self._wrong_password(conn, key, now)
            raise self._wrong_error(blocked, now)
        encoded = self._hash(lambda: hash_password(value))
        recovery, recovery_hash = _new_recovery()
        with self.store.transaction() as conn:
            self._check_lock(conn, key, self.store.clock())
            current = conn.execute('SELECT password_hash FROM accounts WHERE id=?', (account['id'],)).fetchone()
            if not current or not secrets.compare_digest(current[0], row[0]):
                raise ApiError(401, _GENERIC)
            conn.execute('UPDATE accounts SET password_hash=?,recovery_hash=?,password_changed_at=? WHERE id=?',
                         (encoded, recovery_hash, self.store.clock(), account['id']))
            conn.execute('DELETE FROM auth_sessions WHERE account_id=?', (account['id'],))
            conn.execute('DELETE FROM auth_failures WHERE account_key=?', (key,))
            token = self._issue(conn, account['id'])
        return account, token, recovery

    def recover(self, raw_username, recovery_code, new_password, *, address=''):
        self._throttle('recover', raw_username, address)
        try:
            name, value = username(raw_username), password(new_password)
        except ApiError:
            raise ApiError(400, 'Проверь логин, резервный код и новый пароль.') from None
        digest = _recovery_digest(recovery_code)
        with self.store.transaction(write=False) as conn:
            row = conn.execute('SELECT id,recovery_hash FROM accounts WHERE username=?', (name,)).fetchone()
        valid = secrets.compare_digest(digest, row[1] if row else 'f' * 64)
        if not valid or row is None:
            raise ApiError(401, 'Логин или резервный код не подходят.')
        encoded = self._hash(lambda: hash_password(value))
        recovery, recovery_hash = _new_recovery()
        with self.store.transaction() as conn:
            current = conn.execute('SELECT recovery_hash FROM accounts WHERE id=?', (row[0],)).fetchone()
            if not current or not secrets.compare_digest(current[0], row[1]):
                raise ApiError(401, 'Логин или резервный код не подходят.')
            conn.execute('UPDATE accounts SET password_hash=?,recovery_hash=?,password_changed_at=? WHERE id=?',
                         (encoded, recovery_hash, self.store.clock(), row[0]))
            conn.execute('DELETE FROM auth_sessions WHERE account_id=?', (row[0],))
            conn.execute('DELETE FROM auth_failures WHERE account_key=?', (self._failure_key(name),))
            token = self._issue(conn, row[0])
        return {'id': row[0], 'username': name}, token, recovery
