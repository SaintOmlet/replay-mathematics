"""Exercise real hosted dispatch, cookies and cross-device account ownership."""
from http.cookies import SimpleCookie
import io
import json
import tempfile
import unittest
from unittest.mock import patch
from urllib.parse import urlsplit
from wsgiref.util import setup_testing_defaults
from wsgiref.validate import validator

from backend.storage import StudyStore
from backend.wsgi import ReplayApplication
from tests.antibot_helpers import solve


PASSWORD = 'correct horse battery staple'
NEW_PASSWORD = 'another long memorable phrase'


class Client:
    def __init__(self, case):
        self.case, self.cookies = case, {}

    def call(self, path, data=None, *, origin=None, host=None, method=None, cookie_header=None, proof=True):
        method = method or ('POST' if data is not None else 'GET')
        if (proof and method == 'POST' and path.startswith('/api/auth/') and path.rsplit('/', 1)[1]
                in {'register', 'login', 'recover', 'change-password'} and isinstance(data, dict) and 'altcha' not in data):
            # Solve the same public challenge as a real browser; never disable
            # verification or manufacture trusted server state in HTTP tests.
            challenge = self.call('/api/auth/challenge?action=' + path.rsplit('/', 1)[1], method='GET')['data']
            data = {**data, 'altcha': solve(challenge)}
        raw = json.dumps(data).encode() if data is not None else b''
        env = {};setup_testing_defaults(env)
        parsed = urlsplit(path)
        env.update(REQUEST_METHOD=method, PATH_INFO=parsed.path, QUERY_STRING=parsed.query,
                   HTTP_HOST=host or 'replay.example', SERVER_NAME='replay.example',
                   SERVER_PORT='443', REMOTE_ADDR='127.0.0.1',
                   **{'wsgi.url_scheme': 'https', 'wsgi.input': io.BytesIO(raw), 'wsgi.errors': io.StringIO()})
        if method == 'POST':
            env.update(CONTENT_TYPE='application/json', CONTENT_LENGTH=str(len(raw)),
                       HTTP_ORIGIN=origin if origin is not None else 'https://replay.example')
        env['HTTP_COOKIE'] = cookie_header if cookie_header is not None else '; '.join(k + '=' + v for k, v in self.cookies.items())
        result = {}
        def start(status, headers):
            result.update(status=int(status.split()[0]), headers=headers)
        iterator = validator(self.case.app)(env, start)
        try:
            body = b''.join(iterator)
        finally:
            if hasattr(iterator, 'close'):iterator.close()
        result['data'] = json.loads(body) if body and body.startswith(b'{') else None
        for key, value in result['headers']:
            if key.lower() == 'set-cookie':
                values = SimpleCookie();values.load(value)
                for name, item in values.items():
                    if item['max-age'] == '0':self.cookies.pop(name, None)
                    else:self.cookies[name] = item.value
        return result


class AccountHTTPTests(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory();self.addCleanup(self.folder.cleanup)
        self.now = 1000.0
        self.store = StudyStore(self.folder.name, clock=lambda: self.now)
        self.app = ReplayApplication(self.store, 'https://replay.example')
        self.a, self.b, self.c = Client(self), Client(self), Client(self)

    def register(self, client, name='alice'):
        result = client.call('/api/auth/register', {'username': name, 'password': PASSWORD})
        self.assertEqual(result['status'], 200)
        return result

    def start(self, client):
        result = client.call('/api/sessions', {'mode': 'practice', 'topics': ['linear'], 'count': 1})
        self.assertEqual(result['status'], 200)
        return result['data']

    def test_register_reclaims_only_current_guest_and_login_from_second_device(self):
        self.assertEqual(self.a.call('/api/identity')['data']['cookieLifetimeDays'], 365)
        guest_header = '; '.join(k + '=' + v for k, v in self.a.cookies.items())
        state = self.start(self.a)
        result = self.register(self.a)
        self.assertEqual(result['data']['account'], {'username': 'alice'})
        self.assertTrue(result['data']['authAvailable'])
        self.assertEqual(result['data']['cookieLifetimeDays'], 30)
        self.assertIn('recoveryCode', result['data'])
        self.assertEqual(self.a.call('/api/sessions/' + state['id'])['status'], 200)
        self.assertIn(self.c.call('/api/sessions/' + state['id'], cookie_header=guest_header)['status'], (401, 404))
        logged = self.b.call('/api/auth/login', {'username': 'ALICE', 'password': PASSWORD})
        self.assertEqual(logged['status'], 200)
        self.assertEqual(self.b.call('/api/sessions/' + state['id'])['status'], 200)
        self.assertNotIn('recoveryCode', logged['data'])
        for header in [v for k, v in result['headers'] if k == 'Set-Cookie' and '__Host-replay-account=' in v]:
            self.assertIn('HttpOnly', header);self.assertIn('Secure', header);self.assertIn('SameSite=Lax', header)
            self.assertIn('Path=/', header);self.assertNotIn('Domain=', header)
        self.app = ReplayApplication(StudyStore(self.folder.name, clock=lambda: self.now), 'https://replay.example')
        self.assertEqual(self.b.call('/api/sessions/' + state['id'])['status'], 200)

    def test_login_does_not_merge_guest_history_and_logout_rotates_guest(self):
        self.register(self.a)
        owned = self.start(self.a)
        self.b.call('/api/identity');guest_state = self.start(self.b)
        self.assertEqual(self.b.call('/api/auth/login', {'username': 'alice', 'password': PASSWORD})['status'], 200)
        self.assertEqual(self.b.call('/api/sessions/' + guest_state['id'])['status'], 404)
        old_auth = '; '.join(k + '=' + v for k, v in self.b.cookies.items())
        result = self.b.call('/api/auth/logout', {})
        self.assertEqual(result['status'], 200);self.assertIsNone(result['data']['account'])
        self.assertNotIn('__Host-replay-account', self.b.cookies)
        self.assertIn('__Host-replay', self.b.cookies)
        self.assertEqual(self.b.call('/api/sessions/' + owned['id'])['status'], 404)
        self.assertEqual(self.c.call('/api/progress', cookie_header=old_auth)['status'], 401)
        self.assertEqual(self.a.call('/api/sessions/' + owned['id'])['status'], 200)

    def test_recover_invalidates_all_devices_and_shows_new_code_only_once(self):
        code = self.register(self.a)['data']['recoveryCode']
        state = self.start(self.a)
        self.b.call('/api/auth/login', {'username': 'alice', 'password': PASSWORD})
        recovered = self.c.call('/api/auth/recover', {'username': 'alice', 'recoveryCode': code, 'newPassword': NEW_PASSWORD})
        self.assertEqual(recovered['status'], 200)
        self.assertNotEqual(recovered['data']['recoveryCode'], code)
        for client in (self.a, self.b):self.assertEqual(client.call('/api/progress')['status'], 401)
        self.assertEqual(self.c.call('/api/sessions/' + state['id'])['status'], 200)
        self.assertNotIn('recoveryCode', self.c.call('/api/auth/me')['data'])
        reused = self.a.call('/api/auth/recover', {'username': 'alice', 'recoveryCode': code, 'newPassword': PASSWORD})
        self.assertEqual(reused['status'], 401)

    def test_change_password_requires_current_password_and_new_credential(self):
        self.register(self.a)
        self.b.call('/api/auth/login', {'username': 'alice', 'password': PASSWORD})
        failed = self.a.call('/api/auth/change-password', {'currentPassword': NEW_PASSWORD, 'newPassword': NEW_PASSWORD})
        self.assertEqual(failed['status'], 401)
        changed = self.a.call('/api/auth/change-password', {'currentPassword': PASSWORD, 'newPassword': NEW_PASSWORD})
        self.assertEqual(changed['status'], 200);self.assertIn('recoveryCode', changed['data'])
        self.assertEqual(self.a.call('/api/auth/me')['data']['account'], {'username': 'alice'})
        self.assertEqual(self.b.call('/api/progress')['status'], 401)

    def test_host_origin_payload_and_read_requests_cannot_mutate_auth(self):
        payload = {'username': 'alice', 'password': PASSWORD}
        with patch('backend.accounts.hash_password', side_effect=AssertionError('No KDF before guards')):
            for kwargs in ({'origin': 'https://attacker.example'}, {'host': 'attacker.example'}, {'origin': ''}):
                self.assertEqual(self.a.call('/api/auth/register', payload, **kwargs)['status'], 403)
            self.assertEqual(self.a.call('/api/auth/register', {**payload, 'owner_id': 'local'})['status'], 400)
            self.assertEqual(self.a.call('/api/auth/register', method='GET')['status'], 405)
            self.assertEqual(self.a.call('/api/auth/me', method='HEAD')['status'], 200)
            for _ in range(3):
                self.assertEqual(self.a.call('/api/auth/logout', {})['status'], 401)
        with self.store.transaction(write=False) as conn:
            self.assertEqual(conn.execute('SELECT COUNT(*) FROM accounts').fetchone()[0], 0)
            self.assertEqual(conn.execute('SELECT COUNT(*) FROM browser_identities').fetchone()[0], 0)

    def test_readonly_auth_remains_reachable_at_guest_quota_and_login_works(self):
        self.register(self.a)
        self.app.identities.max_profiles = 0
        self.assertEqual(self.b.call('/api/identity')['status'], 503)
        me = self.b.call('/api/auth/me')
        self.assertEqual(me['status'], 200)
        self.assertTrue(me['data']['authAvailable'])
        self.assertFalse(me['data']['guestAvailable'])
        self.assertIsNone(me['data']['account'])
        self.assertEqual(self.b.call('/api/auth/login', {'username': 'alice', 'password': PASSWORD})['status'], 200)
        self.assertTrue(self.b.call('/api/auth/me')['data']['guestAvailable'])
        with self.store.transaction(write=False) as conn:
            self.assertEqual(conn.execute('SELECT COUNT(*) FROM browser_identities').fetchone()[0], 0)

    def test_logout_clears_credentials_even_when_new_guest_budget_is_exhausted(self):
        self.register(self.a)
        old_auth = '; '.join(k + '=' + v for k, v in self.a.cookies.items())
        # Thirty genuine first visits consume the shared issuance allowance.
        for _ in range(30):
            self.assertEqual(Client(self).call('/api/identity')['status'], 200)
        result = self.a.call('/api/auth/logout', {})
        self.assertEqual(result['status'], 200)
        self.assertIsNone(result['data']['account'])
        self.assertFalse(result['data']['guestAvailable'])
        self.assertEqual(self.a.cookies, {})
        self.assertEqual(self.b.call('/api/progress', cookie_header=old_auth)['status'], 401)
        self.assertEqual(self.a.call('/api/auth/logout', {})['status'], 401)
        with self.store.transaction(write=False) as conn:
            self.assertEqual(conn.execute('SELECT COUNT(*) FROM browser_identities').fetchone()[0], 30)

    def test_credential_errors_and_public_responses_never_expose_hash_or_secret(self):
        result = self.register(self.a)
        code = result['data']['recoveryCode']
        for path in ('/api/identity', '/api/auth/me', '/api/catalog', '/api/progress'):
            content = json.dumps(self.a.call(path)['data'])
            for secret in (PASSWORD, code, 'password_hash', 'recovery_hash', 'token_hash', 'scrypt$'):
                self.assertNotIn(secret, content)
        wrong = self.b.call('/api/auth/login', {'username': 'alice', 'password': NEW_PASSWORD})
        missing = self.b.call('/api/auth/login', {'username': 'missing', 'password': NEW_PASSWORD})
        self.assertEqual(wrong['status'], 401);self.assertEqual(wrong['data'], missing['data'])


if __name__ == '__main__':
    unittest.main()
