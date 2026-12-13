"""Password and account tests use temporary databases, never personal profiles."""
import hashlib
from pathlib import Path
import sqlite3
import tempfile
import unittest
from unittest.mock import patch

from backend.accounts import Accounts, SESSION_SECONDS, hash_password, verify_password, username, password
from backend.backup import copy_database
from backend.identity import BrowserIdentities
from backend.storage import ApiError, StudyStore, SCHEMA_VERSION


PASSWORD = 'correct horse battery staple'
NEW_PASSWORD = 'another long memorable phrase'


class AccountsTests(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.now = 1000.0
        self.store = StudyStore(self.folder.name, clock=lambda: self.now)
        self.accounts = Accounts(self.store)

    def denied(self, status, callback):
        with self.assertRaises(ApiError) as caught:
            callback()
        self.assertEqual(caught.exception.status, status)
        return str(caught.exception)

    def test_password_salts_unicode_dummy_verification_and_bounded_stored_cost(self):
        a, b = hash_password(PASSWORD), hash_password(PASSWORD)
        self.assertNotEqual(a, b)
        self.assertTrue(verify_password(PASSWORD, a))
        self.assertFalse(verify_password(NEW_PASSWORD, a))
        self.assertTrue(verify_password('длинная фраза для входа', hash_password('длинная фраза для входа')))
        with patch('backend.accounts._derive', return_value=b'0' * 32) as derive:
            for encoded in (None, 'scrypt$999999999$8$1$invalid', 'malformed'):
                self.assertFalse(verify_password(PASSWORD, encoded))
            self.assertEqual(derive.call_count, 3)
        self.assertNotIn(PASSWORD, a)

    def test_username_password_validation_and_parameterized_queries(self):
        self.assertEqual(username(' Test_User '), 'test_user')
        self.assertEqual(password('a' * 12), 'a' * 12)
        for name in ('a', '2tester', '../admin', "alice' OR 1=1--", 'имя', 'a' * 33, None):
            self.denied(400, lambda: username(name))
        for value in ('a' * 11, 'a' * 129, 'valid length\n', 'a' * 12 + '\ud800', None):
            self.denied(400, lambda: password(value))

    def test_register_claims_only_valid_guest_and_revokes_guest_token(self):
        identities = BrowserIdentities(self.store)
        guest, header = identities.issue()
        cookie = header.split(';', 1)[0]
        state = self.store.for_owner(guest).start({'mode': 'practice', 'topics': ['linear'], 'count': 1})
        self.store.for_owner(guest).complete_lesson('linear')
        account, token, recovery = self.accounts.register('Alice', PASSWORD, guest_owner=guest)
        self.assertEqual(account['id'], guest)
        self.assertIsNone(identities.resolve(cookie))
        self.assertEqual(self.store.for_owner(account['id']).access(state['id'])['id'], state['id'])
        self.assertTrue(self.store.for_owner(account['id']).get_lesson('linear')['completed'])
        self.assertEqual(self.accounts.resolve('__Host-replay-account=' + token), account)
        other, _, _ = self.accounts.register('bob', PASSWORD, guest_owner=guest)
        self.assertNotEqual(other['id'], guest)
        self.denied(404, lambda: self.store.for_owner(other['id']).access(state['id']))
        with self.store.transaction(write=False) as conn:
            account_row = conn.execute('SELECT password_hash,recovery_hash FROM accounts WHERE id=?', (guest,)).fetchone()
            session_hash = conn.execute('SELECT token_hash FROM auth_sessions WHERE account_id=?', (guest,)).fetchone()[0]
        self.assertNotIn(PASSWORD, str(account_row))
        self.assertNotIn(recovery, str(account_row))
        self.assertEqual(session_hash, hashlib.sha256(token.encode()).hexdigest())

    def test_invalid_local_and_unissued_owners_never_claim_personal_history(self):
        self.store.complete_lesson('linear')
        for index, owner in enumerate(('local', 'f' * 32, '../local')):
            account, _, _ = self.accounts.register('user' + str(index), PASSWORD, guest_owner=owner)
            self.assertNotEqual(account['id'], owner)
            self.assertFalse(self.store.for_owner(account['id']).get_lesson('linear')['completed'])
        self.assertTrue(self.store.get_lesson('linear')['completed'])

    def test_duplicate_and_wrong_login_are_safe_and_nonexistent_user_runs_kdf(self):
        account, _, _ = self.accounts.register('alice', PASSWORD)
        self.denied(409, lambda: self.accounts.register('ALICE', NEW_PASSWORD))
        wrong = self.denied(401, lambda: self.accounts.login('alice', NEW_PASSWORD))
        with patch('backend.accounts.verify_password', wraps=verify_password) as verify:
            missing = self.denied(401, lambda: self.accounts.login('missing', NEW_PASSWORD))
            self.assertEqual(verify.call_count, 1)
        self.assertEqual(wrong, missing)
        self.assertEqual(self.accounts.login('ALICE', PASSWORD)[0], account)

    def test_recovery_rotates_code_and_revokes_every_old_login(self):
        account, first, code = self.accounts.register('alice', PASSWORD)
        _, second = self.accounts.login('alice', PASSWORD)
        recovered, third, replacement = self.accounts.recover('alice', code, NEW_PASSWORD)
        self.assertEqual(recovered, account)
        self.assertNotEqual(code, replacement)
        for token in (first, second):
            self.assertIsNone(self.accounts.resolve('__Host-replay-account=' + token))
        self.assertEqual(self.accounts.resolve('__Host-replay-account=' + third), account)
        self.denied(401, lambda: self.accounts.recover('alice', code, PASSWORD))
        self.denied(401, lambda: self.accounts.login('alice', PASSWORD))
        self.assertEqual(self.accounts.login('alice', NEW_PASSWORD)[0], account)

    def test_change_password_revokes_sessions_and_rotation_survives_expiry(self):
        account, first, code = self.accounts.register('alice', PASSWORD)
        _, second = self.accounts.login('alice', PASSWORD)
        self.denied(401, lambda: self.accounts.change_password(account, NEW_PASSWORD, NEW_PASSWORD))
        _, current, replacement = self.accounts.change_password(account, PASSWORD, NEW_PASSWORD)
        self.assertNotEqual(code, replacement)
        for token in (first, second):
            self.assertIsNone(self.accounts.resolve('__Host-replay-account=' + token))
        self.assertIsNotNone(self.accounts.resolve('__Host-replay-account=' + current))
        self.now += SESSION_SECONDS + 1
        self.assertIsNone(self.accounts.resolve('__Host-replay-account=' + current))
        self.assertEqual(self.accounts.login('alice', NEW_PASSWORD)[0], account)

    def test_pre_hash_budget_and_concurrency_guard(self):
        with patch('backend.accounts.verify_password', return_value=False) as verify:
            for _ in range(4):
                self.denied(401, lambda: self.accounts.login('unknown', PASSWORD))
            self.denied(429, lambda: self.accounts.login('unknown', PASSWORD))
            self.denied(429, lambda: self.accounts.login('unknown', PASSWORD))
            self.assertEqual(verify.call_count, 5)
        self.accounts.hash_slot.acquire()
        try:
            with patch('backend.accounts.hash_password', side_effect=AssertionError('must not hash')):
                self.denied(503, lambda: self.accounts.register('newuser', PASSWORD))
        finally:
            self.accounts.hash_slot.release()

    def test_staggered_consecutive_failures_lock_even_across_first_attempt_window(self):
        with patch('backend.accounts.verify_password', return_value=False):
            for moment in (1000.0, 1001.0, 1002.0, 1899.0):
                self.now = moment
                self.denied(401, lambda: self.accounts.login('unknown', PASSWORD))
            self.now = 1901.0
            self.denied(429, lambda: self.accounts.login('unknown', PASSWORD))
        with self.store.transaction(write=False) as conn:
            row = conn.execute('SELECT failures,blocked_until FROM auth_failures WHERE account_key=?',
                               (Accounts._failure_key('unknown'),)).fetchone()
        self.assertEqual(row, (5, 2801.0))

    def test_fifteen_quiet_minutes_reset_consecutive_failure_count(self):
        with patch('backend.accounts.verify_password', return_value=False):
            self.denied(401, lambda: self.accounts.login('unknown', PASSWORD))
            self.now += 900
            self.denied(401, lambda: self.accounts.login('unknown', PASSWORD))
        with self.store.transaction(write=False) as conn:
            row = conn.execute('SELECT failures,blocked_until FROM auth_failures WHERE account_key=?',
                               (Accounts._failure_key('unknown'),)).fetchone()
        self.assertEqual(row, (1, 0.0))

    def test_schema_two_migration_and_schema_three_backup_keep_account_access(self):
        # Construct an actual previous-version database and migrate additively.
        self.store.complete_lesson('linear')
        with self.store.transaction() as conn:
            conn.execute('DROP TABLE auth_sessions')
            conn.execute('DROP TABLE accounts')
            conn.execute('PRAGMA user_version=2')
        migrated = StudyStore(self.folder.name, clock=lambda: self.now)
        self.assertTrue(migrated.get_lesson('linear')['completed'])
        accounts = Accounts(migrated)
        account, token, recovery = accounts.register('alice', PASSWORD)
        migrated.for_owner(account['id']).complete_lesson('g7-integer-powers')
        root = Path(self.folder.name)
        backup = root / 'backup.sqlite3'
        self.assertEqual(copy_database(migrated.path, backup)['schemaVersion'], SCHEMA_VERSION)
        restored_dir = root / 'restore';restored_dir.mkdir()
        copy_database(backup, restored_dir / 'study.sqlite3')
        restored = StudyStore(restored_dir, clock=lambda: self.now)
        restored_accounts = Accounts(restored)
        self.assertEqual(restored_accounts.resolve('__Host-replay-account=' + token), account)
        self.assertEqual(restored_accounts.login('alice', PASSWORD)[0], account)
        self.assertTrue(restored.for_owner(account['id']).get_lesson('g7-integer-powers')['completed'])
        self.assertEqual(restored_accounts.recover('alice', recovery, NEW_PASSWORD)[0], account)

    def test_thirty_accounts_are_not_a_ten_user_limit(self):
        for index in range(30):
            account, token, _ = self.accounts.register('pilot' + str(index), PASSWORD, address='shared-school-ip')
            self.assertEqual(self.accounts.resolve('__Host-replay-account=' + token)['id'], account['id'])
        with self.store.transaction(write=False) as conn:
            self.assertEqual(conn.execute('SELECT COUNT(*) FROM accounts').fetchone()[0], 30)


if __name__ == '__main__':
    unittest.main()
