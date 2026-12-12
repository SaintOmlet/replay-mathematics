"""Release acceptance through real local HTTP, restarts and isolated saved data."""

from contextlib import closing, contextmanager
import hashlib
import http.client
import json
import os
from pathlib import Path
import socket
import sqlite3
import tempfile
import threading
import unittest
from unittest.mock import patch
from urllib.error import URLError

from backend.curriculum import TOPIC_BY_ID, generate
from backend.progress import summarize
from backend.server import AppServer
from backend.storage import StudyStore


ROOT = Path(__file__).resolve().parents[1]


def digest(value):
    """Compare saved user state without putting its contents in failure output."""
    return hashlib.sha256(json.dumps(value, sort_keys=True).encode()).hexdigest()


class ReleaseAcceptance(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.directory = Path(self.folder.name)
        self.now = 10000.0
        # Never inspect the real optional credentials or configuration files.
        environment = patch.dict(os.environ, {
            'REPLAY_DESMOS_API_KEY': '', 'GROQ_API_KEY': '',
        })
        environment.start()
        self.addCleanup(environment.stop)
        self.external_connections = []
        original_connect = socket.socket.connect

        def local_connect(connection, address):
            if not isinstance(address, tuple) or address[0] not in ('127.0.0.1', '::1'):
                self.external_connections.append(True)
                raise OSError('Acceptance tests allow loopback connections only')
            return original_connect(connection, address)

        network = patch.object(socket.socket, 'connect', local_connect)
        network.start()
        self.addCleanup(network.stop)
        self.addCleanup(lambda: self.assertFalse(self.external_connections,
                                                'An external connection was attempted'))

    @contextmanager
    def running(self):
        store = StudyStore(self.directory, clock=lambda: self.now)
        with AppServer(('127.0.0.1', 0), store) as server:
            worker = threading.Thread(target=server.serve_forever, daemon=True)
            worker.start()
            try:
                yield server
            finally:
                server.shutdown()
                worker.join(timeout=5)
                self.assertFalse(worker.is_alive(), 'HTTP server did not stop')

    def call(self, server, path, payload=None, *, status=200, raw=None):
        connection = http.client.HTTPConnection(*server.server_address, timeout=10)
        try:
            body = raw if raw is not None else (json.dumps(payload) if payload is not None else None)
            method = 'POST' if body is not None else 'GET'
            headers = {'Content-Type': 'application/json'} if body is not None else {}
            connection.request(method, path, body, headers)
            response = connection.getresponse()
            received = response.read()
            # Avoid including user answers, session bodies or credentials on failure.
            self.assertEqual(response.status, status, 'Unexpected HTTP status')
            self.assertTrue(response.getheader('Content-Type', '').startswith('application/json'))
            result = json.loads(received)
            if status != 200:
                self.assertTrue(isinstance(result.get('error'), str))
            return result
        finally:
            connection.close()

    def assert_ungraded(self, state):
        self.assertFalse(state['finished'])
        self.assertIsNone(state['feedback'])
        self.assertEqual(state['results'], [])
        private = {'answer', 'solution', 'verify', 'diagnostics', 'apiKey'}

        def visit(value, question=False):
            if isinstance(value, dict):
                self.assertFalse(private.intersection(value), 'Private question field exposed')
                if question:
                    self.assertNotIn('hints', value, 'Unrequested question hints exposed')
                for child in value.values():
                    visit(child, question)
            elif isinstance(value, list):
                for child in value:
                    visit(child, question)

        visit(state)
        visit(state['question'], question=True)

    def test_http_practice_review_and_progress_survive_full_restart(self):
        with self.running() as server:
            self.assertEqual(self.call(server, '/api/health'), {'status': 'ok'})
            initial = self.call(server, '/api/progress')
            self.assertEqual(initial['sessions'], 0)
            state = self.call(server, '/api/sessions', {
                'mode': 'practice', 'topics': ['linear'], 'count': 3,
            })
            path = '/api/sessions/' + state['id']
            first_id = state['question']['id']
            self.assert_ungraded(state)
            hinted = self.call(server, path + '/hint', {'index': 0})
            self.assertTrue(hinted['hints'])
            wrong = self.call(server, path + '/answer', {'index': 0, 'answer': None})
            self.assertFalse(wrong['feedback']['correct'])
            self.assertEqual(wrong['feedback']['assistance'], 'assisted')
            self.assertTrue(wrong['feedback']['solution'])
            second = self.call(server, path + '/next', {'index': 0})
            self.assert_ungraded(second)
            topic, seed = second['question']['id'].rsplit(':', 1)
            answer = str(generate(topic, int(seed))['answer'])
            correct = self.call(server, path + '/answer', {'index': 1, 'answer': answer})
            self.assertTrue(correct['feedback']['correct'])
            self.assertEqual(correct['feedback']['assistance'], 'independent')
            third = self.call(server, path + '/next', {'index': 1})
            self.assert_ungraded(third)
            finished = self.call(server, path + '/finish', {})
            self.assertTrue(finished['finished'])
            self.assertEqual(finished['answered'], 2)
            self.assertEqual(finished['correct'], 1)
            self.assertTrue(finished['results'][2]['unanswered'])
            review = self.call(server, '/api/sessions', {
                'mode': 'review', 'count': 3, 'reviewStrategy': 'exact',
                'sourceSessionId': state['id'],
            })
            self.assertEqual(review['total'], 1)
            self.assertEqual(review['question']['id'], first_id)
            self.assert_ungraded(review)
            review_path = '/api/sessions/' + review['id']
            progress_before = self.call(server, '/api/progress')

        with self.running() as server:
            self.assertEqual(digest(self.call(server, path)), digest(finished))
            self.assertEqual(digest(self.call(server, review_path)), digest(review))
            self.assertEqual(digest(self.call(server, '/api/progress')), digest(progress_before))
            topic, seed = first_id.rsplit(':', 1)
            solved = self.call(server, review_path + '/answer', {
                'index': 0, 'answer': str(generate(topic, int(seed))['answer']),
            })
            self.assertTrue(solved['feedback']['correct'])
            self.assertEqual(solved['feedback']['assistance'], 'assisted')
            self.assertTrue(self.call(server, review_path + '/next', {'index': 0})['finished'])
            progress_after = self.call(server, '/api/progress')
            self.assertEqual(progress_after['sessions'], 2)
            self.assertEqual(progress_after['answered'], 3)
            linear = next(topic for topic in progress_after['topics'] if topic['id'] == 'linear')
            self.assertEqual(linear['mistakes'], 0)

    def test_sat_restrictions_and_deadline_survive_restart_without_revealing_answers(self):
        non_sat = next(topic for topic, value in TOPIC_BY_ID.items() if not value['satReady'])
        with self.running() as server:
            self.call(server, '/api/sessions', {
                'mode': 'test', 'topics': [non_sat], 'count': 1, 'lang': 'en',
            }, status=400)
            state = self.call(server, '/api/sessions', {
                'mode': 'test', 'topics': ['linear'], 'count': 2,
                'lang': 'en', 'secondsPerQuestion': 60,
            })
            path = '/api/sessions/' + state['id']
            self.assert_ungraded(state)
            self.assertNotIn('graph', state['question'])
            self.assertEqual(self.call(server, path + '/hint', {'index': 0})['hints'], [])
            with patch('backend.server.coach.available', return_value=True), \
                    patch('backend.server.coach.reply') as coach_reply:
                self.call(server, path + '/coach', {'index': 0, 'message': 'Help'}, status=403)
                coach_reply.assert_not_called()
            self.now += 59
            self.assertEqual(self.call(server, path)['remainingSeconds'], 1)

        with self.running() as server:
            self.assertEqual(self.call(server, path)['remainingSeconds'], 1)
            self.now += 1
            expired = self.call(server, path)
            self.assertTrue(expired['expired'])
            self.assertEqual(expired['answered'], 0)
            self.assert_ungraded(expired)
            late = self.call(server, path + '/answer', {'index': 0, 'answer': '1'})
            self.assertEqual(late['index'], 1)
            self.assertEqual(late['remainingSeconds'], 60)
            self.assertEqual(late['answered'], 1)
            self.assert_ungraded(late)
            duplicate = self.call(server, path + '/expire', {'index': 0})
            self.assertEqual(digest(duplicate), digest(late))
            done = self.call(server, path + '/finish', {})
            self.assertTrue(done['results'][0]['timedOut'])
            self.assertIsNone(done['results'][0]['submitted'])
            self.assertTrue(done['results'][1]['unanswered'])
            self.assertTrue(done['results'][0]['solution'])

    def test_optional_service_and_api_failures_leave_local_practice_usable(self):
        with self.running() as server:
            config = self.call(server, '/api/integrations/desmos')
            self.assertFalse(config['available'])
            self.assertNotIn('apiKey', config)
            self.assertFalse(self.call(server, '/api/catalog')['coachAvailable'])
            state = self.call(server, '/api/sessions', {
                'mode': 'practice', 'count': 1, 'problemId': 'linear:0',
            })
            path = '/api/sessions/' + state['id']
            self.call(server, path + '/coach', {'index': 0, 'message': 'Help'}, status=503)
            self.call(server, '/api/sessions', raw='{', status=400)
            self.call(server, '/api/sessions/' + '0' * 32, status=404)
            self.call(server, path + '/answer', {'index': 0, 'answer': '1/0'}, status=400)
            self.assertEqual(digest(self.call(server, path)), digest(state))
            # Exercise a provider outage using a dummy test credential and no network.
            with patch.dict(os.environ, {'GROQ_API_KEY': 'acceptance-dummy'}), \
                    patch('backend.coach.urllib.request.urlopen', side_effect=URLError('offline')) as provider:
                self.call(server, path + '/coach', {'index': 0, 'message': 'Help'}, status=502)
                self.assertEqual(provider.call_count, 1)
            self.assertTrue(self.call(server, path + '/hint', {'index': 0})['hints'])
            graded = self.call(server, path + '/answer', {
                'index': 0, 'answer': str(generate('linear', 0)['answer']),
            })
            self.assertTrue(graded['feedback']['correct'])
            self.assertTrue(self.call(server, path + '/next', {'index': 0})['finished'])

    def test_existing_database_readonly_backup_is_compatible_and_original_unchanged(self):
        original = ROOT / 'data' / 'study.sqlite3'
        if not original.is_file():
            self.skipTest('No existing progress database to copy')
        original_hash = hashlib.sha256(original.read_bytes()).hexdigest()
        try:
            # SQLite backup handles a live/WAL database consistently; source is read-only.
            with closing(sqlite3.connect(original.as_uri() + '?mode=ro', uri=True)) as source, \
                    closing(sqlite3.connect(self.directory / 'study.sqlite3')) as target:
                source.backup(target)

            with closing(sqlite3.connect(self.directory / 'study.sqlite3')) as database:
                history = StudyStore.load_all(database)
                session_count = database.execute('SELECT COUNT(*) FROM sessions').fetchone()[0]
                tables = {row[0] for row in database.execute("SELECT name FROM sqlite_master WHERE type='table'")}
                completed = ({row[0] for row in database.execute('SELECT topic_id FROM completed_lessons')}
                             if 'completed_lessons' in tables else set())
                expected = summarize(history, completed)
                original_bodies = digest(list(database.execute('SELECT id, body FROM sessions ORDER BY ordinal')))

            def summary_counts(report):
                return {key: report[key] for key in ('sessions', 'answered', 'correct', 'lessonsCompleted')}

            readable = []
            with self.running() as server:
                progress = self.call(server, '/api/progress')
                self.assertEqual(digest(summary_counts(progress)), digest(summary_counts(expected)))
                self.assertEqual(progress['sessions'], sum(bool(item['finishedAt']) for item in history))
                # GET must read every saved session without silently migrating or expiring it.
                for session in history:
                    readable.append((session['id'], digest(self.call(server, '/api/sessions/' + session['id']))))

            with self.running() as server:
                self.assertEqual(digest(self.call(server, '/api/progress')), digest(progress))
                for session_id, state_hash in readable:
                    self.assertEqual(digest(self.call(server, '/api/sessions/' + session_id)), state_hash)

            with closing(sqlite3.connect(self.directory / 'study.sqlite3')) as database:
                self.assertEqual(database.execute('SELECT COUNT(*) FROM sessions').fetchone()[0], session_count)
                self.assertEqual(digest(list(database.execute('SELECT id, body FROM sessions ORDER BY ordinal'))),
                                 original_bodies)
        finally:
            self.assertTrue(hashlib.sha256(original.read_bytes()).hexdigest() == original_hash,
                            'Original progress database changed during acceptance check')


if __name__ == '__main__':
    unittest.main()
