"""Proof format, replay, expiry, action boundaries and persistent lockout."""
import base64
from concurrent.futures import ThreadPoolExecutor
import hashlib
import hmac
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from backend.antibot import Antibot
from backend.accounts import Accounts, LOCKOUT_SECONDS
from backend.backup import copy_database
from backend.storage import ApiError, StudyStore
from backend.wsgi import ReplayApplication
from tests.antibot_helpers import solve
from tests.test_account_http import Client


PASSWORD = 'correct horse battery staple'
WRONG = 'a different long password'


class SecurityTests(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory(); self.addCleanup(self.folder.cleanup)
        self.now = 1000.0
        self.store = StudyStore(self.folder.name, clock=lambda: self.now)
        self.antibot = Antibot(self.store, max_number=20)
        self.accounts = Accounts(self.store)

    def denied(self, status, callback):
        with self.assertRaises(ApiError) as result:
            callback()
        self.assertEqual(result.exception.status, status)
        return result.exception

    def test_v1_official_sha256_hmac_format_and_restart_single_use(self):
        challenge = self.antibot.challenge('login')
        proof = solve(challenge)
        payload = json.loads(base64.b64decode(proof))
        self.assertEqual(challenge['algorithm'], 'SHA-256')
        self.assertTrue(challenge['salt'].endswith('&'))
        # Independent reference algorithm from official altcha/v1.py; no server
        # verifier call is used to produce or trust this proof.
        digest = hashlib.sha256((payload['salt'] + str(payload['number'])).encode()).hexdigest()
        self.assertEqual(digest, payload['challenge'])
        with self.store.transaction(write=False) as conn:
            key = conn.execute("SELECT value FROM security_settings WHERE name='altcha_hmac'").fetchone()[0]
        self.assertEqual(hmac.new(key, digest.encode(), hashlib.sha256).hexdigest(), payload['signature'])
        Antibot(self.store).consume(proof, 'login')
        self.denied(403, lambda: Antibot(self.store).consume(proof, 'login'))

    def test_expired_wrong_action_tampered_types_and_signature_rejected(self):
        challenge = self.antibot.challenge('register'); proof = solve(challenge)
        self.denied(403, lambda: self.antibot.consume(proof, 'login'))
        original = json.loads(base64.b64decode(proof))
        for key, value in [('number', True), ('number', -1), ('number', 100001), ('number', 1.0),
                           ('salt', original['salt'] + 'x'), ('signature', '0' * 64),
                           ('algorithm', 'SHA-1'), ('challenge', []), ('salt', '\ud800')]:
            payload = {**original, key: value}
            candidate = base64.b64encode(json.dumps(payload).encode()).decode()
            self.denied(403, lambda: self.antibot.consume(candidate, 'register'))
        for value in (None, '', {}, '!', 'x' * 2049, base64.b64encode(b'[]').decode(),
                      base64.b64encode(b'{"number":1,"number":2}').decode()):
            self.denied(403, lambda: self.antibot.consume(value, 'register'))
        self.now += 300
        self.denied(403, lambda: self.antibot.consume(proof, 'register'))

    def test_one_proof_only_one_concurrent_consumer(self):
        proof = solve(self.antibot.challenge('login'))
        competitors = [Antibot(self.store) for _ in range(4)]
        def consume(item):
            try:
                item.consume(proof, 'login'); return 200
            except ApiError as error:
                return error.status
        with ThreadPoolExecutor(max_workers=4) as pool:
            results = list(pool.map(consume, competitors))
        self.assertEqual(sorted(results), [200, 403, 403, 403])

    def test_challenge_pool_bounded_and_expired_entries_cleaned(self):
        with patch('backend.antibot.MAX_PENDING', 2):
            self.antibot.challenge('login'); self.antibot.challenge('login')
            self.denied(503, lambda: self.antibot.challenge('login'))
            self.now += 301
            self.antibot.challenge('login')
        with self.store.transaction(write=False) as conn:
            self.assertEqual(conn.execute('SELECT COUNT(*) FROM antibot_challenges').fetchone()[0], 1)

    def test_five_wrong_passwords_lock_for_900_seconds_restart_and_ip_independent(self):
        self.accounts.register('alice', PASSWORD)
        for index in range(4):
            self.denied(401, lambda: self.accounts.login(' ALICE ', 'x', address=str(index)))
        error = self.denied(429, lambda: self.accounts.login('alice', '', address='fifth'))
        self.assertEqual(error.retry_after, 900)
        restarted = Accounts(StudyStore(self.folder.name, clock=lambda: self.now))
        with patch('backend.accounts.verify_password', side_effect=AssertionError('KDF before locked guard')):
            self.now += 899
            self.assertEqual(self.denied(429, lambda: restarted.login('alice', PASSWORD, address='new-ip')).retry_after, 1)
        self.now += 1
        self.assertEqual(restarted.login('alice', PASSWORD)[0]['username'], 'alice')
        with self.store.transaction(write=False) as conn:
            self.assertEqual(conn.execute('SELECT COUNT(*) FROM auth_failures').fetchone()[0], 0)

    def test_unknown_login_same_lockout_and_success_resets_failure_count(self):
        self.accounts.register('alice', PASSWORD)
        for name in ('alice', 'missing'):
            for index in range(4):
                self.denied(401, lambda: self.accounts.login(name, WRONG))
            if name == 'alice':
                self.accounts.login(name, PASSWORD)
                self.denied(401, lambda: self.accounts.login(name, WRONG))
            else:
                self.assertEqual(self.denied(429, lambda: self.accounts.login(name, WRONG)).retry_after, 900)
        with self.store.transaction(write=False) as conn:
            row = conn.execute('SELECT failures FROM auth_failures WHERE account_key=?',
                               (Accounts._failure_key('alice'),)).fetchone()
            self.assertEqual(row[0], 1)

    def test_recovery_unlocks_and_change_password_failures_share_lock(self):
        account, _, code = self.accounts.register('alice', PASSWORD)
        for _ in range(4):
            self.denied(401, lambda: self.accounts.change_password(account, 'x', WRONG))
        self.denied(429, lambda: self.accounts.login('alice', WRONG))
        self.accounts.recover('alice', code, WRONG)
        self.assertEqual(self.accounts.login('alice', WRONG)[0]['id'], account['id'])

    def test_unknown_failure_state_bounded_without_evicting_active_locks(self):
        with patch('backend.accounts.MAX_FAILURE_KEYS', 1), patch('backend.accounts.verify_password', return_value=False):
            for _ in range(4): self.denied(401, lambda: self.accounts.login('first', WRONG))
            self.denied(429, lambda: self.accounts.login('first', WRONG))
            self.denied(503, lambda: self.accounts.login('second', WRONG))
            self.assertEqual(self.denied(429, lambda: self.accounts.login('first', PASSWORD)).retry_after, 900)
            self.now += 901
            self.denied(401, lambda: self.accounts.login('second', WRONG))
        with self.store.transaction(write=False) as conn:
            self.assertEqual(conn.execute('SELECT COUNT(*) FROM auth_failures').fetchone()[0], 1)

    def test_last_wrong_attempt_race_cannot_issue_session_after_lock(self):
        account, _, _ = self.accounts.register('alice', PASSWORD)
        for _ in range(4): self.denied(401, lambda: self.accounts.login('alice', WRONG))
        # Simulate another process committing the fifth failure while this
        # request is doing its slow KDF. The second check must reject even a
        # correct password, rather than resetting the newly committed lock.
        def other_process_failure(value, encoded):
            with self.store.transaction() as conn:
                self.accounts._wrong_password(conn, Accounts._failure_key('alice'), self.now)
            return True
        with patch('backend.accounts.verify_password', side_effect=other_process_failure):
            self.denied(429, lambda: self.accounts.login('alice', PASSWORD))
        with self.store.transaction(write=False) as conn:
            self.assertEqual(conn.execute('SELECT COUNT(*) FROM auth_sessions WHERE account_id=?',
                                          (account['id'],)).fetchone()[0], 1)

    def test_schema_three_migration_backup_preserves_lock_and_signing_key(self):
        self.accounts.register('alice', PASSWORD)
        for _ in range(4): self.denied(401, lambda: self.accounts.login('alice', WRONG))
        self.denied(429, lambda: self.accounts.login('alice', WRONG))
        proof = solve(self.antibot.challenge('login'))
        target = Path(self.folder.name) / 'copy.sqlite3'
        self.assertEqual(copy_database(self.store.path, target)['schemaVersion'], 4)
        copied = Path(self.folder.name) / 'restored'; copied.mkdir()
        copy_database(target, copied / 'study.sqlite3')
        store = StudyStore(copied, clock=lambda: self.now)
        Antibot(store).consume(proof, 'login')
        self.denied(429, lambda: Accounts(store).login('alice', PASSWORD))
        with self.store.transaction() as conn:
            for table in ('auth_failures', 'antibot_challenges', 'security_settings'):
                conn.execute('DROP TABLE ' + table)
            conn.execute('PRAGMA user_version=3')
        migrated = StudyStore(self.folder.name)
        with migrated.transaction(write=False) as conn:
            self.assertEqual(conn.execute('SELECT COUNT(*) FROM accounts').fetchone()[0], 1)
            self.assertEqual(conn.execute('PRAGMA user_version').fetchone()[0], 4)


class AntibotHTTPTests(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory(); self.addCleanup(self.folder.cleanup)
        self.now = 1000.0
        self.store = StudyStore(self.folder.name, clock=lambda: self.now)
        self.app = ReplayApplication(self.store, 'https://replay.example')
        self.app.antibot.max_number = 20
        self.client = Client(self)

    def test_required_before_kdf_and_all_sensitive_forms_protected(self):
        for path, data in [('login', {'username':'alice','password':PASSWORD}),
                           ('register', {'username':'alice','password':PASSWORD}),
                           ('recover', {'username':'alice','newPassword':PASSWORD,'recoveryCode':'bad'}),
                           ('change-password', {'currentPassword':PASSWORD,'newPassword':PASSWORD})]:
            with patch('backend.accounts._derive', side_effect=AssertionError('KDF without proof')):
                self.assertEqual(self.client.call('/api/auth/' + path, data, proof=False)['status'], 403)
        self.assertTrue(self.client.call('/api/auth/me')['data']['altchaRequired'])
        self.assertEqual(self.client.call('/api/auth/logout', {}, proof=False)['status'], 401)

    def test_challenge_get_only_query_validation_and_guard_before_consumption(self):
        for suffix in ('', '?action=unknown', '?action=login&action=register', '?action=login&x=1'):
            self.assertEqual(self.client.call('/api/auth/challenge' + suffix)['status'], 400)
        self.assertEqual(self.client.call('/api/auth/challenge?action=login', method='HEAD')['status'], 405)
        challenge = self.client.call('/api/auth/challenge?action=register')['data']
        proof = solve(challenge)
        data = {'username': 'alice', 'password': PASSWORD, 'altcha': proof}
        self.assertEqual(self.client.call('/api/auth/register', data, origin='https://evil.example')['status'], 403)
        self.assertEqual(self.client.call('/api/auth/register', data)['status'], 200)
        self.assertEqual(self.client.call('/api/auth/login', {**data, 'username': 'alice'})['status'], 403)

    def test_fifth_failure_retry_after_and_nonce_cannot_be_reused(self):
        self.client.call('/api/auth/register', {'username': 'alice', 'password': PASSWORD})
        proof = solve(self.client.call('/api/auth/challenge?action=login')['data'])
        wrong = {'username':'alice','password':'x','altcha':proof}
        self.assertEqual(self.client.call('/api/auth/login', wrong)['status'], 401)
        self.assertEqual(self.client.call('/api/auth/login', wrong)['status'], 403)
        for _ in range(3):
            self.assertEqual(self.client.call('/api/auth/login', {'username':'alice','password':'x'})['status'], 401)
        result = self.client.call('/api/auth/login', {'username':'alice','password':'x'})
        self.assertEqual(result['status'], 429)
        self.assertEqual(dict(result['headers'])['Retry-After'], '900')
        self.assertEqual(result['data']['retryAfter'], 900)


if __name__ == '__main__':
    unittest.main()
