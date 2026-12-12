"""General area formula actions and independent directed-seam coverage."""
import copy
import http.client
import json
import tempfile
import threading
import unittest
from fractions import Fraction as Q
from unittest.mock import patch

from backend import area_dissection_stage4 as M
from backend.curriculum import generate
from backend.expressions import Expression
from backend.server import AppServer
from backend.storage import StudyStore
from tests.test_area_dissection_stage4 import same_coverage,vertex_list,image,area


def polynomial(raw,names):
    value=Expression(raw,names);a,b=value.value;zero=(0,)*len(names)
    return {powers:coefficient/b[zero] for powers,coefficient in a.items() if coefficient}


class QuadrilateralAreaActions(unittest.TestCase):
    def test_new_two_hundred_exact_dissections_and_general_formulas(self):
        prompts=set()
        self.assertEqual(M.FAMILIES[M.TOPIC_ID][:5],(M.parallelogram,M.rectangle_rearrange,M.concave_l,M.triangle,M.trapezoid))
        for family in M.FAMILIES[M.TOPIC_ID][5:]:
            for i in range(10):
                for j in range(10):
                    task=family(i,j);r=task['response'];data=json.loads(task['answer']);original=[tuple(map(Q,p)) for p in r['source']];target=[tuple(map(Q,p)) for p in r['target']];parts=[vertex_list(p['vertices']) for p in data['pieces']];images=[image(points,piece) for points,piece in zip(parts,data['pieces'])]
                    self.assertEqual(task,family(i,j));self.assertNotIn(task['ru'],prompts);prompts.add(task['ru']);self.assertTrue(M.matches(task['answer'],r));self.assertNotIn('answer',json.dumps(r))
                    self.assertTrue(same_coverage(parts,original));self.assertTrue(same_coverage(images,target));self.assertEqual(sum(map(area,parts)),area(original));self.assertEqual(sum(map(area,images)),area(target))
                    proof=data['proof']
                    if family==M.rhombus:
                        self.assertEqual(len(data['pieces']),4);a=original[2][0]-original[0][0];b=original[3][1]-original[1][1];self.assertEqual(area(original),a*b/2)
                        self.assertEqual({sum((original[(k+1)%4][axis]-original[k][axis])**2 for axis in (0,1)) for k in range(4)},{(a*a+b*b)/4})
                        expected={'halfA':'a/2','halfB':'b/2','pieceArea':'a*b/8','rectangleWidth':'a','rectangleHeight':'b/2','wholeArea':'a*b/2','area':'a*b/2'};names=('a','b')
                        self.assertEqual(proof['pieceCount'],'4');self.assertEqual(proof['reason'],'diagonals')
                    else:
                        width=original[1][0]-original[0][0];height=original[3][1]-original[0][1];self.assertEqual(area(original),width*height)
                        expected={'base':'a','height':'h','footX':'t','footY':'0','perpDot':'0','wrapPeriod':'a','wholeArea':'a*h','area':'a*h'};names=('a','h','t');self.assertEqual(proof['reason'],'finite_wrap')
                    for key,value in expected.items():self.assertEqual(polynomial(proof[key],names),polynomial(value,names))
                    self.assertEqual(proof['units'],'square')
        self.assertEqual(len(prompts),200)

    def test_all_five_hundred_old_seeds_keep_family_contract(self):
        for index,family in enumerate(M.FAMILIES[M.TOPIC_ID][:5]):
            for i in range(10):
                for j in range(10):
                    question=generate(M.TOPIC_ID,index*100+i*10+j);old=family(i,j)
                    for key in ('answer','response','hints','solution'):self.assertEqual(question[key],old[key])

    def test_wrong_formula_and_false_coverage_cannot_pass(self):
        for family in M.FAMILIES[M.TOPIC_ID][5:]:
            task=family(3,4);r=task['response'];answer=json.loads(task['answer'])
            wrong=copy.deepcopy(answer);wrong['proof']['area']='a*b' if family==M.rhombus else 'a*h/2';self.assertFalse(M.matches(json.dumps(wrong),r))
            wrong=copy.deepcopy(answer);wrong['pieces'][0]['tx']=str(Q(wrong['pieces'][0]['tx'])+Q(1,100));self.assertFalse(M.matches(json.dumps(wrong),r))
        task=M.rhombus(2,3);answer=json.loads(task['answer']);first=answer['pieces'][0];points=vertex_list(first['vertices']);mid=tuple((points[0][axis]+points[1][axis])/2 for axis in (0,1))
        a=copy.deepcopy(first);b=copy.deepcopy(first);a['vertices']=' | '.join(';'.join(map(str,p)) for p in (points[0],mid,points[2]));b['vertices']=' | '.join(';'.join(map(str,p)) for p in (mid,points[1],points[2]));answer['pieces']=[a,b]+answer['pieces'][1:]
        self.assertTrue(M.matches(json.dumps(answer),task['response']),'A different real dissection is accepted; general proof still refers to the four diagonal triangles')

    def test_http_no_answer_before_grading_new_families(self):
        with tempfile.TemporaryDirectory() as directory:
            store=StudyStore(directory);server=AppServer(('127.0.0.1',0),store);worker=threading.Thread(target=server.serve_forever,daemon=True);worker.start()
            def call(path,data):
                connection=http.client.HTTPConnection(*server.server_address,timeout=10)
                try:
                    connection.request('POST',path,json.dumps(data),{'Content-Type':'application/json'});result=connection.getresponse();raw=result.read();self.assertEqual(result.status,200,raw);return json.loads(raw)
                finally:connection.close()
            try:
                for seed in (556,656):
                    expected=generate(M.TOPIC_ID,seed)
                    with patch.object(store,'select_questions',return_value=[[M.TOPIC_ID,seed]]):test=call('/api/sessions',{'mode':'test','topics':[M.TOPIC_ID],'count':1,'secondsPerQuestion':None})
                    self.assertNotIn('answer',test['question']);self.assertNotIn('solution',test['question']);self.assertEqual(test['question']['response'],expected['response'])
                    result=call('/api/sessions/'+test['id']+'/answer',{'index':0,'answer':expected['answer']});self.assertTrue(result['finished']);self.assertEqual(result['correct'],1)
                    self.assertEqual(StudyStore(directory).access(test['id'])['results'],result['results'])
            finally:server.shutdown();worker.join(timeout=5);server.server_close()


if __name__=='__main__':unittest.main()
