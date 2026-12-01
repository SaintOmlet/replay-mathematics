"""A06 through HTTP: public figures, complete submissions and persisted results."""
import http.client
import json
import tempfile
import threading
import unittest
from unittest.mock import patch

from backend.curriculum import generate, TOPIC_BY_ID
from backend.server import AppServer
from backend.storage import StudyStore


TOPIC = 'g7-function-representations'


class FunctionFlows(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.store = StudyStore(self.folder.name)
        self.server = AppServer(('127.0.0.1', 0), self.store)
        self.worker = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.worker.start()

    def tearDown(self):
        self.server.shutdown()
        self.worker.join(timeout=5)
        self.server.server_close()

    def call(self, path, payload=None, status=200):
        connection = http.client.HTTPConnection(*self.server.server_address, timeout=10)
        try:
            connection.request('POST' if payload is not None else 'GET', path,
                               json.dumps(payload) if payload is not None else None,
                               {'Content-Type':'application/json'} if payload is not None else {})
            response = connection.getresponse()
            raw = response.read()
            self.assertEqual(response.status, status, (path, raw))
            return json.loads(raw)
        finally:
            connection.close()

    def start(self, seed):
        return self.call('/api/sessions', {'mode':'practice', 'problemId':f'{TOPIC}:{seed}', 'count':1})

    def assert_private(self, value):
        if isinstance(value, dict):
            self.assertFalse({'answer','solution','verify','diagnostics','target'}.intersection(value))
            for child in value.values():
                self.assert_private(child)
        elif isinstance(value, list):
            for child in value:
                self.assert_private(child)

    def test_all_families_complete_and_restore_with_readable_feedback(self):
        for seed in range(56, TOPIC_BY_ID[TOPIC]['variants'], 100):
            with self.subTest(seed=seed):
                expected = generate(TOPIC, seed)
                state = self.start(seed)
                self.assert_private(state['question'])
                self.assertEqual(state['question']['response'], expected['response'])
                result = self.call(f"/api/sessions/{state['id']}/answer", {'index':0,'answer':expected['answer']})
                self.assertTrue(result['feedback']['correct'])
                self.assertNotEqual(result['feedback']['answerDisplay'], expected['answer'])
                for field in expected['response']['fields']:
                    self.assertIn(field['label'], result['feedback']['answerDisplay'])
                self.assertEqual(StudyStore(self.folder.name).access(state['id'])['feedback'],result['feedback'])
                done = self.call(f"/api/sessions/{state['id']}/next", {'index':0})
                self.assertTrue(done['finished'])
                self.assertEqual(done['correct'],1)
                self.assertTrue(done['results'][0]['solution'])

    def test_format_errors_preserve_attempt_then_wrong_field_gets_feedback(self):
        state = self.start(56)
        endpoint = f"/api/sessions/{state['id']}/answer"
        expected = json.loads(generate(TOPIC,56)['answer'])
        missing = dict(expected)
        missing.pop(next(iter(missing)))
        non_string = {**expected, 'domain':True}
        duplicate = json.dumps(expected)[:-1] + ',"domain":"999"}'
        for value in ('[]','{}','null',duplicate,json.dumps(missing),json.dumps(non_string)):
            with self.subTest(value=value):
                self.call(endpoint,{'index':0,'answer':value},status=400)
                self.assertEqual(self.call(f"/api/sessions/{state['id']}")['answered'],0)
        wrong = {**expected,'domain':'999'}
        result = self.call(endpoint,{'index':0,'answer':json.dumps(wrong)})
        self.assertFalse(result['feedback']['correct'])
        self.assertEqual(result['answered'],1)
        self.assertIn('D',result['feedback']['diagnostic'])

    def test_test_mode_retains_every_given_graph_without_answers_or_hints(self):
        seen = 0
        for seed in range(56,TOPIC_BY_ID[TOPIC]['variants'],100):
            original = generate(TOPIC,seed)
            if 'given' not in original['response']:
                continue
            with self.subTest(seed=seed),patch.object(self.store,'select_questions',return_value=[[TOPIC,seed]]):
                state = self.call('/api/sessions', {'mode':'test','topics':[TOPIC],'count':1,'secondsPerQuestion':None})
                self.assert_private(state['question'])
                self.assertEqual(state['question']['response']['given'],original['response']['given'])
                self.assertEqual(state['hints'],[])
                self.assertIsNone(state['feedback'])
                result = self.call(f"/api/sessions/{state['id']}/answer",{'index':0,'answer':original['answer']})
                self.assertTrue(result['finished'])
                self.assertEqual(result['correct'],1)
                seen += 1
        self.assertGreaterEqual(seen,4)

    def test_lesson_catalog_and_completed_lesson_progress(self):
        self.assertIn(TOPIC,{t['id'] for t in self.call('/api/catalog')['topics']})
        lesson = self.call('/api/lessons/'+TOPIC)
        self.assertGreaterEqual(len(lesson['theory']),5)
        self.assertGreaterEqual(len(lesson['examples']),3)
        self.call('/api/lessons/'+TOPIC+'/complete',{})
        progress = self.call('/api/progress')
        topic = next(row for row in progress['topics'] if row['id']==TOPIC)
        self.assertTrue(topic['lessonCompleted'])
        self.assertFalse(topic['mastered'])


if __name__=='__main__':
    unittest.main()
