"""Exercise the new circle answers through the real HTTP and persistence layers."""
import http.client
import json
import tempfile
import threading
import unittest

from backend.curriculum import generate, TOPIC_BY_ID
from backend.server import AppServer
from backend.storage import StudyStore


TOPIC = 'g8-circle-equations-construction'


class CircleFlows(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.store = StudyStore(self.folder.name)
        self.server = AppServer(('127.0.0.1', 0), self.store)
        self.worker = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.worker.start()

    def tearDown(self):
        self.server.shutdown()
        self.worker.join(timeout=5)
        self.server.server_close()
        self.folder.cleanup()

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

    def test_each_family_start_correct_submit_result_and_restore(self):
        topic = TOPIC_BY_ID[TOPIC]
        formats = set()
        for seed in range(56, topic['variants'], 100):
            with self.subTest(seed=seed):
                expected = generate(TOPIC, seed)
                state = self.start(seed)
                self.assert_private(state['question'])
                self.assertEqual(state['question']['response']['kind'],expected['response']['kind'])
                formats.add(expected['response']['kind'])
                result = self.call(f"/api/sessions/{state['id']}/answer", {'index':0, 'answer':expected['answer']})
                self.assertTrue(result['feedback']['correct'])
                if expected['response']['kind']=='graph':
                    self.assertIn('²',result['feedback']['answerDisplay'])
                    self.assertNotIn('r2',result['feedback']['answerDisplay'])
                restored = StudyStore(self.folder.name).access(state['id'])
                self.assertEqual(restored['feedback'],result['feedback'])
                done = self.call(f"/api/sessions/{state['id']}/next", {'index':0})
                self.assertTrue(done['finished'])
                self.assertEqual(done['correct'],1)
                self.assertTrue(done['results'][0]['solution'])
        self.assertEqual(formats,{'circle_equation','graph'})

    def test_equation_format_error_does_not_spend_an_attempt(self):
        state=self.start(56)
        endpoint=f"/api/sessions/{state['id']}/answer"
        for answer in ('x=', 'x^2+y^2==9', '__import__("os")=0'):
            with self.subTest(answer=answer):
                self.call(endpoint,{'index':0,'answer':answer},status=400)
                unchanged=self.call(f"/api/sessions/{state['id']}")
                self.assertEqual(unchanged['answered'],0)
                self.assertIsNone(unchanged['feedback'])
        result=self.call(endpoint,{'index':0,'answer':'x^2+y^2=99'})
        self.assertFalse(result['feedback']['correct'])
        self.assertEqual(result['answered'],1)

    def test_graph_bounds_missing_duplicates_and_zero_are_not_attempts(self):
        state=self.start(356)
        endpoint=f"/api/sessions/{state['id']}/answer"
        for answer in ('{}', '{"h":0,"k":0,"r2":0}', '{"h":0,"k":0,"r2":true}',
                       '{"h":0,"k":0,"r2":-1}', '{"h":0,"k":0,"r2":1.1}',
                       '{"h":0,"k":0,"r2":1,"r2":2}', '{"h":20,"k":0,"r2":1}'):
            with self.subTest(answer=answer):
                self.call(endpoint,{'index':0,'answer':answer},status=400)
                self.assertEqual(self.call(f"/api/sessions/{state['id']}")['answered'],0)
        expected=json.loads(generate(TOPIC,356)['answer'])
        expected['h']+=.5
        result=self.call(endpoint,{'index':0,'answer':json.dumps(expected)})
        self.assertFalse(result['feedback']['correct'])
        self.assertIn('центра',result['feedback']['diagnostic'])

    def test_catalog_and_lesson_register_teaching_material(self):
        self.assertIn(TOPIC,{topic['id'] for topic in self.call('/api/catalog')['topics']})
        lesson=self.call('/api/lessons/'+TOPIC)
        self.assertGreaterEqual(len(lesson['theory']),4)
        self.assertGreaterEqual(len(lesson['examples']),2)


if __name__=='__main__':
    unittest.main()
