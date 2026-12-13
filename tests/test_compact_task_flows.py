"""Short learner wording must preserve HTTP grading and every mathematical given."""
import http.client
import json
import tempfile
import threading
import unittest

from backend.curriculum import FAMILIES,generate
from backend.server import AppServer
from backend.storage import StudyStore
from backend.task_presentation import present


class CompactTaskFlows(unittest.TestCase):
    def test_public_short_graph_and_formal_conditions_grade_original_seed(self):
        topic,index=next((topic,index) for topic,families in FAMILIES.items() for index,f in enumerate(families) if f.__name__=='recover_line')
        cases=[(topic,index*100+5),('g9-exact-trig-identities',1912),('g8-authored-area-dissections',556),('g9-complete-nonlinear-systems',226),('g8-universal-triangle-center-concurrency',56),('g9-symbolic-vector-certificates',656)]
        with tempfile.TemporaryDirectory() as directory:
            store=StudyStore(directory)
            with AppServer(('127.0.0.1',0),store) as server:
                worker=threading.Thread(target=server.serve_forever,daemon=True);worker.start()
                def call(path,data=None):
                    c=http.client.HTTPConnection(*server.server_address,timeout=10)
                    try:
                        c.request('POST' if data is not None else 'GET',path,json.dumps(data) if data is not None else None,{'Content-Type':'application/json'})
                        r=c.getresponse();body=r.read();self.assertEqual(r.status,200,body);return json.loads(body)
                    finally:c.close()
                try:
                    for topic,seed in cases:
                        original=generate(topic,seed)
                        session=call('/api/sessions',{'mode':'practice','topics':[topic],'count':1,'problemId':topic+':'+str(seed)})
                        question=session['question'];view=present(original)
                        self.assertEqual(question['prompt'],view['prompt']);self.assertEqual(question.get('inputHelp'),view.get('inputHelp'))
                        self.assertEqual(question.get('givens'),view.get('givens'))
                        self.assertEqual(question.get('system'),view.get('system'))
                        self.assertEqual(question.get('fullPrompt'),view.get('fullPrompt'))
                        self.assertEqual(question['response'],original['response']);self.assertEqual(question['seed'],seed)
                        self.assertNotIn('answer',question);self.assertNotIn('solution',question)
                        if original['family']=='recover_line':
                            self.assertLess(len(question['prompt']),len(original['prompt']))
                            self.assertIn('A(-5;13.5)',question['prompt'])
                        result=call('/api/sessions/'+session['id']+'/answer',{'index':0,'answer':original['answer']})
                        self.assertTrue(result['feedback']['correct'])
                        self.assertTrue(StudyStore(directory).access(session['id'])['feedback']['correct'])
                finally:server.shutdown();worker.join(timeout=5)


if __name__=='__main__':unittest.main()
