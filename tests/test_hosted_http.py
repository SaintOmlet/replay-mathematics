"""Hosted WSGI contract and cross-browser boundaries using disposable data."""

import http.client
import io
import json
import tempfile
import threading
import unittest
from unittest.mock import patch
from urllib.parse import urlsplit
from wsgiref.util import setup_testing_defaults
from wsgiref.validate import validator
from wsgiref.simple_server import make_server, WSGIRequestHandler

from backend.curriculum import generate
from backend.storage import StudyStore
from backend.wsgi import ReplayApplication


class HostedHTTPTests(unittest.TestCase):
    origin = 'https://replay.example'

    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        environment = patch.dict('os.environ', {'REPLAY_DESMOS_API_KEY': '', 'GROQ_API_KEY': ''})
        environment.start()
        self.addCleanup(environment.stop)
        self.now = 1000.0
        self.store = StudyStore(self.folder.name, clock=lambda: self.now)
        self.app = ReplayApplication(self.store, public_origin=self.origin)

    def call(self, path, payload=None, *, cookie=None, method=None,
             origin=True, host=None, headers=None, app=None, raw=None,
             content_type='application/json', content_length=None, validate=True):
        target = app or self.app
        method = method or ('POST' if payload is not None or raw is not None else 'GET')
        public = urlsplit(self.origin)
        environ = {}
        setup_testing_defaults(environ)
        body = raw if raw is not None else (json.dumps(payload).encode() if payload is not None else b'')
        environ.update({
            'REQUEST_METHOD': method, 'PATH_INFO': path, 'QUERY_STRING': '',
            'HTTP_HOST': host or public.netloc, 'SERVER_NAME': public.hostname,
            'SERVER_PORT': str(public.port or (443 if public.scheme == 'https' else 80)),
            'wsgi.url_scheme': public.scheme, 'wsgi.input': io.BytesIO(body),
            'wsgi.errors': io.StringIO(), 'REMOTE_ADDR': '127.0.0.1',
        })
        if method == 'POST':
            environ['CONTENT_TYPE'] = content_type
            environ['CONTENT_LENGTH'] = str(len(body)) if content_length is None else content_length
            if origin is True:
                environ['HTTP_ORIGIN'] = self.origin
        if isinstance(origin, str):
            environ['HTTP_ORIGIN'] = origin
        if cookie is not None:
            environ['HTTP_COOKIE'] = cookie
        for name, value in (headers or {}).items():
            environ['HTTP_' + name.upper().replace('-', '_')] = value
        response = {}

        def start_response(status, output_headers, exc_info=None):
            response['status'] = int(status.split()[0])
            response['headers'] = dict(output_headers)

        result = (validator(target) if validate else target)(environ, start_response)
        try:
            response['body'] = b''.join(result)
        finally:
            close = getattr(result, 'close', None)
            if close:
                close()
        if response['headers'].get('Content-Type', '').startswith('application/json') and response['body']:
            response['data'] = json.loads(response['body'])
        return response

    def identity(self):
        response = self.call('/api/identity')
        self.assertEqual(response['status'], 200)
        header = response['headers'].get('Set-Cookie')
        self.assertIsNotNone(header)
        return header.split(';', 1)[0], response

    def start(self, cookie):
        result = self.call('/api/sessions', {'mode': 'practice', 'topics': ['linear'], 'count': 1}, cookie=cookie)
        self.assertEqual(result['status'], 200)
        return result['data']

    def test_public_resources_never_create_identity_or_expose_local_history(self):
        self.store.complete_lesson('linear')
        self.store.start({'mode': 'practice', 'topics': ['linear'], 'count': 1})
        for path in ('/', '/app.js', '/api/health', '/api/catalog', '/api/integrations/desmos'):
            with self.subTest(path=path):
                response = self.call(path)
                self.assertEqual(response['status'], 200)
                self.assertNotIn('Set-Cookie', response['headers'])
                self.assertEqual(response['headers']['Cache-Control'], 'no-store')
        self.assertEqual(self.call('/api/progress')['status'], 401)
        self.assertEqual(self.call('/api/lessons/linear')['status'], 401)
        with self.store.transaction(write=False) as conn:
            self.assertEqual(conn.execute('SELECT COUNT(*) FROM browser_identities').fetchone()[0], 0)

    def test_production_identity_cookie_is_secure_and_never_returned_in_json(self):
        cookie, response = self.identity()
        header = response['headers']['Set-Cookie']
        self.assertTrue(cookie.startswith('__Host-replay='))
        for attribute in ('HttpOnly', 'Secure', 'SameSite=Lax', 'Path=/'):
            self.assertIn(attribute, header)
        self.assertNotIn('Domain=', header)
        token = cookie.split('=', 1)[1]
        self.assertNotIn(token, json.dumps(response.get('data')))
        reused = self.call('/api/identity', cookie=cookie)
        self.assertEqual(reused['status'], 200)
        self.assertNotIn('Set-Cookie', reused['headers'])
        with self.store.transaction(write=False) as conn:
            rows = list(conn.execute('SELECT token_hash, owner_id FROM browser_identities'))
        self.assertEqual(len(rows), 1)
        self.assertNotEqual(rows[0][0], token)
        self.assertNotEqual(rows[0][1], 'local')

    def test_two_cookies_cannot_read_or_modify_each_others_sessions(self):
        a, _ = self.identity()
        b, _ = self.identity()
        self.assertNotEqual(a, b)
        state = self.start(a)
        path = '/api/sessions/' + state['id']
        own = self.call(path, cookie=a)
        self.assertEqual(own['status'], 200)
        for method in ('GET', 'HEAD'):
            self.assertEqual(self.call(path, cookie=b, method=method)['status'], 404)
        for action in ('answer', 'hint', 'next', 'finish', 'expire'):
            with self.subTest(action=action):
                response = self.call(path + '/' + action, {'index': 0, 'answer': '0'}, cookie=b)
                self.assertEqual(response['status'], 404)
                self.assertEqual(self.call(path, cookie=a)['data'], own['data'])
        self.assertEqual(self.call('/api/progress', cookie=b)['data']['activeSessions'], [])
        self.assertEqual(self.call('/api/lessons/linear/complete', {}, cookie=a)['status'], 200)
        self.assertTrue(self.call('/api/lessons/linear', cookie=a)['data']['completed'])
        self.assertFalse(self.call('/api/lessons/linear', cookie=b)['data']['completed'])

    def test_missing_forged_duplicate_and_expired_credentials_fail_closed(self):
        cookie, _ = self.identity()
        state = self.start(cookie)
        path = '/api/sessions/' + state['id']
        name = cookie.split('=', 1)[0]
        for value in (None, name + '=' + 'A' * 43, name + '=local', cookie + '; ' + cookie, name + '='):
            with self.subTest(cookie_type='missing' if value is None else 'invalid'):
                self.assertEqual(self.call(path, cookie=value)['status'], 401)
                self.assertEqual(self.call('/api/progress', cookie=value)['status'], 401)
        self.now += 366 * 86400
        self.assertEqual(self.call(path, cookie=cookie)['status'], 401)

    def test_post_requires_exact_origin_and_host_is_never_taken_from_forwarding_headers(self):
        cookie, _ = self.identity()
        payload = {'mode': 'practice', 'topics': ['linear'], 'count': 1}
        for origin in (False, 'null', 'https://attacker.example', 'http://replay.example', 'https://replay.example:443'):
            with self.subTest(origin=origin):
                self.assertEqual(self.call('/api/sessions', payload, cookie=cookie, origin=origin)['status'], 403)
        self.assertEqual(self.call('/api/catalog', host='attacker.example', headers={'X-Forwarded-Host': 'replay.example'})['status'], 403)
        self.assertEqual(self.call('/api/catalog', origin='https://attacker.example')['status'], 403)
        self.assertEqual(self.call('/api/sessions', payload, cookie=cookie)['status'], 200)
        self.assertEqual(self.call('/api/identity', headers={'Sec-Fetch-Site': 'cross-site'})['status'], 403)

    def test_hosted_default_optional_integrations_are_disabled_and_core_works(self):
        with patch('backend.server.coach.available', return_value=True):
            catalog = self.call('/api/catalog')
            self.assertFalse(catalog['data']['coachAvailable'])
        desmos = self.call('/api/integrations/desmos')['data']
        self.assertFalse(desmos['available'])
        cookie, _ = self.identity()
        state = self.start(cookie)
        path = '/api/sessions/' + state['id']
        with patch('backend.server.coach.available', return_value=True), patch('backend.server.coach.reply') as reply:
            self.assertEqual(self.call(path + '/coach', {'index': 0, 'message': 'help'}, cookie=cookie)['status'], 503)
            reply.assert_not_called()
        question = state['question']
        target = generate(question['topic'], question['seed'], state['lang'])['answer']
        answer = self.call(path + '/answer', {'index': 0, 'answer': str(target)}, cookie=cookie)
        self.assertEqual(answer['status'], 200)
        self.assertTrue(answer['data']['feedback']['correct'])

    def test_isolation_persists_after_application_and_store_restart(self):
        a, _ = self.identity()
        b, _ = self.identity()
        state = self.start(a)
        self.call('/api/lessons/linear/complete', {}, cookie=a)
        restarted = ReplayApplication(StudyStore(self.folder.name, clock=lambda: self.now), public_origin=self.origin)
        path = '/api/sessions/' + state['id']
        self.assertEqual(self.call(path, cookie=a, app=restarted)['status'], 200)
        self.assertEqual(self.call(path, cookie=b, app=restarted)['status'], 404)
        self.assertTrue(self.call('/api/lessons/linear', cookie=a, app=restarted)['data']['completed'])
        self.assertFalse(self.call('/api/lessons/linear', cookie=b, app=restarted)['data']['completed'])

    def test_local_preview_uses_distinct_non_secure_cookie_only_on_loopback(self):
        self.origin = 'http://127.0.0.1:8889'
        preview = ReplayApplication(self.store, public_origin=self.origin, allow_http_loopback=True)
        response = self.call('/api/identity', app=preview)
        self.assertEqual(response['status'], 200)
        header = response['headers']['Set-Cookie']
        self.assertTrue(header.startswith('replay_preview='))
        self.assertIn('HttpOnly', header)
        self.assertIn('SameSite=Lax', header)
        self.assertNotIn('; Secure', header)
        with self.assertRaises((ValueError, RuntimeError)):
            ReplayApplication(self.store, public_origin='http://replay.example', allow_http_loopback=True)

    def test_private_responses_keep_csp_and_never_expose_files_or_database(self):
        cookie, _ = self.identity()
        for path in ('/api/progress', '/api/lessons/linear'):
            response = self.call(path, cookie=cookie)
            self.assertEqual(response['status'], 200)
            self.assertIn("frame-ancestors 'none'", response['headers']['Content-Security-Policy'])
            self.assertEqual(response['headers']['X-Content-Type-Options'], 'nosniff')
            self.assertEqual(response['headers']['Cache-Control'], 'no-store')
        for path in ('/data/study.sqlite3', '/../backend/storage.py', '/%2e%2e/backend/storage.py'):
            self.assertEqual(self.call(path, cookie=cookie)['status'], 404)

    def test_head_and_invalid_requests_cannot_create_profiles_or_mutate_data(self):
        response = self.call('/api/identity', method='HEAD')
        self.assertEqual(response['status'], 401)
        self.assertEqual(response['body'], b'')
        self.assertNotIn('Set-Cookie', response['headers'])
        cookie, _ = self.identity()
        for method in ('PUT', 'DELETE', 'OPTIONS', 'PATCH'):
            self.assertEqual(self.call('/api/progress', cookie=cookie, method=method)['status'], 405)
        for raw, content_type, length, expected in (
            (b'{bad', 'application/json', None, 400),
            (b'[]', 'application/json', None, 400),
            (b'{}', 'text/plain', None, 415),
            (b'{}', 'application/json', '-1', 413),
            (b'{}', 'application/json', '16385', 413),
            (b'{}', 'application/json', 'bad', 400),
        ):
            with self.subTest(expected=expected, content_type=content_type, length=length):
                self.assertEqual(self.call('/api/sessions', cookie=cookie, raw=raw,
                                           content_type=content_type, content_length=length,
                                           validate=length not in ('-1', 'bad'))['status'], expected)
        self.assertEqual(self.call('/api/progress', cookie=cookie)['data']['activeSessions'], [])

    def test_errors_never_return_exception_details_or_credentials(self):
        cookie, _ = self.identity()
        token = cookie.split('=', 1)[1]
        with patch.object(self.store, 'catalog', side_effect=RuntimeError('secret-' + token)), patch('builtins.print') as output:
            response = self.call('/api/catalog', cookie=cookie)
        self.assertEqual(response['status'], 500)
        self.assertNotIn(token, response['body'].decode())
        self.assertNotIn('RuntimeError', response['body'].decode())
        self.assertNotIn(token, str(output.call_args_list))
        self.assertIn("frame-ancestors 'none'", response['headers']['Content-Security-Policy'])

    def test_actual_loopback_http_keeps_two_independent_cookie_jars_isolated(self):
        class QuietHandler(WSGIRequestHandler):
            def log_message(self, *args):
                pass

        holder = {}

        def route(environ, start_response):
            return validator(holder['app'])(environ, start_response)

        with make_server('127.0.0.1', 0, route, handler_class=QuietHandler) as server:
            origin = 'http://127.0.0.1:' + str(server.server_address[1])
            holder['app'] = ReplayApplication(self.store, public_origin=origin, allow_http_loopback=True)
            worker = threading.Thread(target=server.serve_forever, daemon=True)
            worker.start()

            def call(path, *, cookie=None, payload=None):
                connection = http.client.HTTPConnection(*server.server_address, timeout=5)
                try:
                    headers = {}
                    if cookie:
                        headers['Cookie'] = cookie
                    body = None
                    if payload is not None:
                        body = json.dumps(payload)
                        headers.update({'Content-Type': 'application/json', 'Origin': origin})
                    connection.request('POST' if payload is not None else 'GET', path, body=body, headers=headers)
                    response = connection.getresponse()
                    return response.status, dict(response.getheaders()), json.loads(response.read())
                finally:
                    connection.close()

            try:
                status, headers_a, _ = call('/api/identity')
                self.assertEqual(status, 200)
                status, headers_b, _ = call('/api/identity')
                self.assertEqual(status, 200)
                a, b = headers_a['Set-Cookie'].split(';')[0], headers_b['Set-Cookie'].split(';')[0]
                self.assertNotEqual(a, b)
                status, _, state = call('/api/sessions', cookie=a,
                                        payload={'mode': 'practice', 'topics': ['linear'], 'count': 1})
                self.assertEqual(status, 200)
                path = '/api/sessions/' + state['id']
                self.assertEqual(call(path, cookie=a)[0], 200)
                self.assertEqual(call(path, cookie=b)[0], 404)
                self.assertEqual(call(path)[0], 401)
                self.assertEqual(call(path + '/finish', cookie=b, payload={})[0], 404)
                self.assertFalse(call(path, cookie=a)[2]['finished'])
            finally:
                server.shutdown()
                worker.join(timeout=5)
                self.assertFalse(worker.is_alive())


if __name__ == '__main__':
    unittest.main()
