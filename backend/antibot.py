"""Self-hosted ALTCHA v1 SHA-256 challenges, verified once before authentication.

Protocol reference: altcha-org/altcha-lib-py, altcha/v1.py. The browser searches
for the number; the server performs only one SHA-256 and one HMAC. No external
service, third-party cookies or telemetry. Database nonce/action/expiry checks
also reject signed proof replay across process restarts.
"""

import base64
import binascii
import hashlib
import hmac
import json
import re
import secrets

from .identity import RequestBudget
from .storage import ApiError


ACTIONS = frozenset({'login', 'register', 'recover', 'change-password'})
CHALLENGE_SECONDS = 300
MAX_NUMBER = 100000
MAX_PENDING = 2000
_HEX = re.compile(r'[0-9a-f]{64}\Z', re.ASCII)
_ERROR = 'Подтверди проверку ALTCHA ещё раз.'


def _object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError('Duplicate field')
        result[key] = value
    return result


class Antibot:
    def __init__(self, store, *, max_number=MAX_NUMBER):
        if type(max_number) is not int or not 1 <= max_number <= MAX_NUMBER:
            raise ValueError('Invalid ALTCHA work bound')
        self.store, self.max_number = store, max_number
        self.budget = RequestBudget()
        # A private database row avoids file-creation races between WSGI workers
        # and keeps restored backups usable without a separate secret file.
        with store.transaction() as conn:
            conn.execute('INSERT OR IGNORE INTO security_settings VALUES (?,?)',
                         ('altcha_hmac', secrets.token_bytes(32)))
            self._key = conn.execute('SELECT value FROM security_settings WHERE name=?', ('altcha_hmac',)).fetchone()[0]
        if not isinstance(self._key, bytes) or len(self._key) != 32:
            raise RuntimeError('Invalid private ALTCHA signing key')

    def challenge(self, action, *, address=''):
        if action not in ACTIONS:
            raise ApiError(400, 'Неизвестная форма проверки.')
        address_key = hashlib.sha256(str(address)[:128].encode('utf8', errors='replace')).hexdigest()
        self.budget.consume('altcha-global', 180, 60)
        # Allows an entire class on one network; it is not an account lockout.
        self.budget.consume('altcha-ip:' + address_key, 120, 300)
        now = self.store.clock()
        expires = int(now + CHALLENGE_SECONDS)
        salt = secrets.token_hex(16) + '?expires=' + str(expires) + '&action=' + action + '&'
        number = secrets.randbelow(self.max_number + 1)
        challenge = hashlib.sha256((salt + str(number)).encode('ascii')).hexdigest()
        signature = hmac.new(self._key, challenge.encode('ascii'), hashlib.sha256).hexdigest()
        with self.store.transaction() as conn:
            conn.execute('DELETE FROM antibot_challenges WHERE expires_at<=?', (now,))
            if conn.execute('SELECT COUNT(*) FROM antibot_challenges').fetchone()[0] >= MAX_PENDING:
                raise ApiError(503, 'Проверка сейчас занята. Попробуй через несколько минут.')
            conn.execute('INSERT INTO antibot_challenges VALUES (?,?,?,?,?)',
                         (challenge, salt, action, expires, self.max_number))
        return {'algorithm': 'SHA-256', 'challenge': challenge, 'salt': salt,
                'signature': signature, 'maxNumber': self.max_number}

    def consume(self, encoded, action):
        try:
            if not isinstance(encoded, str) or not 1 <= len(encoded) <= 2048 or action not in ACTIONS:
                raise ValueError('Invalid payload')
            raw = base64.b64decode(encoded.encode('ascii'), validate=True)
            payload = json.loads(raw.decode('utf8'), object_pairs_hook=_object)
            required = {'algorithm', 'challenge', 'number', 'salt', 'signature'}
            if not isinstance(payload, dict) or not required <= set(payload) or set(payload) - required - {'took'}:
                raise ValueError('Invalid fields')
            challenge, salt, signature, number = (payload[key] for key in ('challenge', 'salt', 'signature', 'number'))
            if (payload['algorithm'] != 'SHA-256' or type(number) is not int or not 0 <= number <= MAX_NUMBER
                    or not isinstance(challenge, str) or not _HEX.fullmatch(challenge)
                    or not isinstance(signature, str) or not _HEX.fullmatch(signature)
                    or not isinstance(salt, str) or not 1 <= len(salt) <= 256 or not salt.isascii()):
                raise ValueError('Invalid values')
            calculated = hashlib.sha256((salt + str(number)).encode('ascii')).hexdigest()
            expected = hmac.new(self._key, challenge.encode('ascii'), hashlib.sha256).hexdigest()
            if not secrets.compare_digest(calculated, challenge) or not secrets.compare_digest(signature, expected):
                raise ValueError('Invalid solution')
        except (ValueError, TypeError, UnicodeError, binascii.Error, RecursionError):
            raise ApiError(403, _ERROR) from None
        with self.store.transaction() as conn:
            row = conn.execute('SELECT salt,action,expires_at,max_number FROM antibot_challenges WHERE challenge=?',
                               (challenge,)).fetchone()
            if (row is None or row[0] != salt or row[1] != action
                    or row[2] <= self.store.clock() or number > row[3]):
                raise ApiError(403, _ERROR)
            # BEGIN IMMEDIATE makes consumption single-use even across workers.
            conn.execute('DELETE FROM antibot_challenges WHERE challenge=?', (challenge,))
