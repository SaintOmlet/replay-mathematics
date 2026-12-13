"""Independent full-component, basis-pair and public HTTP acceptance checks."""
import http.client
import json
import tempfile
import threading
import unittest
from fractions import Fraction as Q
from unittest.mock import patch

from backend import vector_geometry_stage4 as M
from backend.curriculum import generate, TOPIC_BY_ID
from backend.server import AppServer
from backend.storage import StudyStore


def minus(a,b):return tuple(x-y for x,y in zip(a,b))


class VectorActions(unittest.TestCase):
    def test_all_two_hundred_new_tasks_from_public_source(self):
        prompts=set();scalars=set();coefficient_signs=set();zero_basis=False
        self.assertEqual(M.FAMILIES[M.TOPIC_ID][:3],(M.copy_vector,M.pair_relations,M.common_origin_angle))
        self.assertEqual(M.FAMILIES[M.TOPIC_ID][3:],(M.vector_operations,M.basis_coefficients))
        for family in M.FAMILIES[M.TOPIC_ID][3:]:
            for i in range(10):
                for j in range(10):
                    task=family(i,j);r=task['response'];p={key:tuple(map(Q,row)) for key,row in r['source'].items()};u=minus(p['B'],p['A']);v=minus(p['D'],p['C']);answer=json.loads(task['answer']);actual={key:Q(value) for key,value in answer.items()}
                    self.assertEqual(task,family(i,j));self.assertNotIn(task['ru'],prompts);prompts.add(task['ru']);self.assertTrue(M.matches(task['answer'],r));self.assertLess(len(task['answer']),512);self.assertLessEqual(len(r['fields']),12)
                    if r['mode']=='operations':
                        k=Q(r['scalar']);scalars.add('zero' if not k else 'negative' if k<0 else 'positive')
                        results={'Sum':tuple(x+y for x,y in zip(u,v)),'Scaled':tuple(k*x for x in u),'Difference':tuple(x-y for x,y in zip(u,v))}
                        for label,name in (('Sum','S'),('Scaled','T'),('Difference','W')):
                            for axis,index in (('x',0),('y',1)):
                                self.assertEqual(actual[axis+label],results[label][index]);self.assertEqual(actual[axis+name],p['O'][index]+results[label][index])
                    else:
                        w=minus(p['F'],p['E']);det=u[0]*v[1]-u[1]*v[0];self.assertNotEqual(det,0)
                        # Solve by elimination; never read generator's hidden lambda/mu.
                        first=(w[0]*v[1]-w[1]*v[0])/det;second=(u[0]*w[1]-u[1]*w[0])/det
                        self.assertEqual(actual,{'lambda':first,'mu':second});self.assertEqual(tuple(first*x+second*y for x,y in zip(u,v)),w)
                        coefficient_signs.update('zero' if not value else 'negative' if value<0 else 'positive' for value in (first,second));zero_basis|=w==(0,0)
                        # Identical sum of coefficients is no longer enough.
                        wrong={'lambda':str(first+1),'mu':str(second-1)};self.assertFalse(M.matches(json.dumps(wrong),r))
                    for key,value in actual.items():
                        wrong=dict(answer);wrong[key]=str(value+Q(1,10**12));self.assertFalse(M.matches(json.dumps(wrong),r),(family.__name__,i,j,key))
        self.assertEqual(len(prompts),200);self.assertEqual(scalars,{'zero','negative','positive'});self.assertEqual(coefficient_signs,{'zero','negative','positive'});self.assertTrue(zero_basis)

    def test_all_three_hundred_legacy_seeds_keep_original_family_dispatch(self):
        for family_index,family in enumerate((M.copy_vector,M.pair_relations,M.common_origin_angle)):
            for i in range(10):
                for j in range(10):
                    seed=family_index*100+i*10+j;question=generate(M.TOPIC_ID,seed);old=family(i,j)
                    for key in ('answer','response','hints','solution'):self.assertEqual(question[key],old[key])
        self.assertEqual(TOPIC_BY_ID[M.TOPIC_ID]['families'],5)

    def test_http_new_seed_actions_no_answers_until_grading_and_persistence(self):
        with tempfile.TemporaryDirectory() as directory:
            store=StudyStore(directory);server=AppServer(('127.0.0.1',0),store);worker=threading.Thread(target=server.serve_forever,daemon=True);worker.start()
            def call(path,data=None):
                connection=http.client.HTTPConnection(*server.server_address,timeout=10)
                try:
                    connection.request('POST' if data is not None else 'GET',path,json.dumps(data) if data is not None else None,{'Content-Type':'application/json'})
                    response=connection.getresponse();raw=response.read();self.assertEqual(response.status,200,raw);return json.loads(raw)
                finally:connection.close()
            try:
                for seed in (356,456):
                    expected=generate(M.TOPIC_ID,seed)
                    with patch.object(store,'select_questions',return_value=[[M.TOPIC_ID,seed]]):test=call('/api/sessions',{'mode':'test','topics':[M.TOPIC_ID],'count':1,'secondsPerQuestion':None})
                    question=test['question'];self.assertNotIn('answer',question);self.assertNotIn('solution',question);self.assertEqual(question['response'],expected['response']);self.assertNotIn(expected['answer'],json.dumps(question))
                    done=call('/api/sessions/'+test['id']+'/answer',{'index':0,'answer':expected['answer']});self.assertTrue(done['finished']);self.assertEqual(done['correct'],1);self.assertTrue(done['results'][0]['solution'])
                    self.assertEqual(StudyStore(directory).access(test['id'])['results'],done['results'])
            finally:server.shutdown();worker.join(timeout=5);server.server_close()


if __name__=='__main__':unittest.main()
