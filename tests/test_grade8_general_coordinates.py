"""Independent public-coordinate oracles, legacy dispatch and HTTP acceptance."""
import http.client
import json
import re
import tempfile
import threading
import unittest
from fractions import Fraction as Q
from unittest.mock import patch

from backend import complete_grade8 as C, exact_radicals as E, implicit_line as L
from backend.curriculum import generate, TOPIC_BY_ID
from backend.grading import AnswerError, structured_matches
from backend.server import AppServer
from backend.storage import StudyStore


TOPIC='g8-course-coordinates'


def points(prompt):
    return [tuple(Q(value) for value in pair) for pair in re.findall(r'[AB]\((-?[\d/]+);(-?[\d/]+)\)',prompt)]


class GeneralCoordinates(unittest.TestCase):
    def test_all_400_variants_from_public_points(self):
        prompts=set();distance_cases=set();line_cases=set();fractional_midpoints=0;fractional_sections=0
        for family in C.FAMILIES[TOPIC][3:]:
            for i in range(10):
                for j in range(10):
                    q=family(i,j);r=q['response'];self.assertEqual(q,family(i,j));self.assertNotIn(q['ru'],prompts);prompts.add(q['ru'])
                    if family==C.implicit_line_general:
                        a,b,c=(Q(json.loads(q['answer'])[name]) for name in ('a','b','c'))
                        p,s=(tuple(map(Q,r['source'][name])) for name in ('P','Q'))
                        self.assertTrue(L.matches(q['answer'],r));self.assertNotEqual((a,b),(0,0));self.assertNotEqual(p,s)
                        # The zero oriented-area determinant independently
                        # characterizes every point on the authored line.
                        for test in (p,s,((p[0]+s[0])/2,(p[1]+s[1])/2)):
                            self.assertEqual(a*test[0]+b*test[1]+c,0)
                            self.assertEqual((s[0]-p[0])*(test[1]-p[1])-(s[1]-p[1])*(test[0]-p[0]),0)
                        for k in (Q(-7,3),Q(5,11)):
                            self.assertTrue(L.matches(json.dumps(dict(zip(('a','b','c'),map(str,(a*k,b*k,c*k))))),r))
                        bad=json.loads(q['answer']);bad['c']=str(c+Q(1,10**12));self.assertFalse(L.matches(json.dumps(bad),r))
                        self.assertFalse(L.matches('{"a":"0","b":"0","c":"0"}',r))
                        line_cases.add('vertical' if p[0]==s[0] else 'horizontal' if p[1]==s[1] else 'oblique')
                        continue
                    p,s=points(q['ru']);self.assertEqual(len(points(q['ru'])),2)
                    if family==C.distance_exact:
                        value=E.parse(q['answer']);square=sum((b-a)**2 for a,b in zip(p,s));self.assertEqual(value*value,E.rational(square));self.assertGreaterEqual(value,0)
                        self.assertTrue(structured_matches('sqrt('+str(square)+')',r,q['answer']))
                        self.assertFalse(structured_matches('('+q['answer']+')+1',r,q['answer']))
                        if value:self.assertFalse(structured_matches('-('+q['answer']+')',r,q['answer']))
                        distance_cases.add('zero' if not value else 'irrational' if value.terms and any(basis for basis,_ in value.terms) else 'rational')
                    else:
                        x,y=map(Q,q['answer'].split(';'));self.assertTrue(structured_matches(q['answer'],r,q['answer']))
                        self.assertFalse(structured_matches(str(x+1)+';'+str(y),r,q['answer']))
                        if family==C.midpoint_fractional:
                            self.assertEqual((2*x,2*y),(p[0]+s[0],p[1]+s[1]));fractional_midpoints+=int(x.denominator!=1 or y.denominator!=1)
                        else:
                            m,n=map(int,re.search(r'AX:XB=(\d+):(\d+)',q['ru']).groups())
                            self.assertEqual((n*(x-p[0]),n*(y-p[1])),(m*(s[0]-x),m*(s[1]-y)))
                            fractional_sections+=int(x.denominator!=1 or y.denominator!=1)
        self.assertEqual(len(prompts),400);self.assertEqual(distance_cases,{'zero','rational','irrational'});self.assertEqual(line_cases,{'vertical','horizontal','oblique'})
        self.assertGreater(fractional_midpoints,80);self.assertGreater(fractional_sections,80)

    def test_old_300_seed_contracts_and_new_registry(self):
        old=(C.section_point,C.general_line,C.vertical_line)
        self.assertEqual(C.FAMILIES[TOPIC][:3],old)
        for index,family in enumerate(old):
            for i in range(10):
                for j in range(10):
                    before=family(i,j);after=generate(TOPIC,index*100+i*10+j)
                    for key in ('answer','response','hints','solution'):self.assertEqual(before[key],after[key])
        self.assertEqual(TOPIC_BY_ID[TOPIC]['families'],7)
        self.assertEqual(C.LEVELS_BY_TOPIC[TOPIC][:3],('easy','medium','medium'))

    def test_line_format_is_bounded_and_semantic(self):
        q=C.implicit_line_general(1,2);r=q['response']
        for raw in ('{}','null','[]','{"a":"1","a":"2","b":"0","c":"0"}','{"a":"1/0","b":"0","c":"0"}','x'*513):
            with self.assertRaises(AnswerError):L.matches(raw,r)
        self.assertFalse(L.matches('{"a":"0","b":"0","c":"1"}',r))
        self.assertEqual(L.describe('broken',r),'—')
        self.assertIn('·x',L.describe(q['answer'],r))

    def test_http_new_tasks_hide_key_and_preserve_saved_result(self):
        with tempfile.TemporaryDirectory() as directory:
            store=StudyStore(directory);server=AppServer(('127.0.0.1',0),store);thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
            def call(path,data):
                c=http.client.HTTPConnection(*server.server_address,timeout=10)
                try:
                    c.request('POST',path,json.dumps(data),{'Content-Type':'application/json'});response=c.getresponse();raw=response.read();self.assertEqual(response.status,200,raw);return json.loads(raw)
                finally:c.close()
            try:
                for seed in (356,456,556,656):
                    q=generate(TOPIC,seed)
                    with patch.object(store,'select_questions',return_value=[[TOPIC,seed]]):s=call('/api/sessions',{'mode':'test','topics':[TOPIC],'count':1,'secondsPerQuestion':None})
                    self.assertNotIn('answer',s['question']);self.assertNotIn('solution',s['question']);self.assertEqual(s['question']['response'],q['response'])
                    done=call('/api/sessions/'+s['id']+'/answer',{'index':0,'answer':q['answer']});self.assertTrue(done['finished']);self.assertEqual(done['correct'],1)
                    self.assertEqual(StudyStore(directory).access(s['id'])['results'],done['results'])
            finally:server.shutdown();thread.join(timeout=5);server.server_close()


if __name__=='__main__':unittest.main()
