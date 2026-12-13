"""Authored school proofs: independent numerical oracle and exact rule checks."""
import ast
import http.client
import json
import math
import tempfile
import threading
import unittest
from unittest.mock import patch

from backend import trig_identities_curriculum as C
from backend import trig_identities_proofs as P
from backend.curriculum import generate
from backend.diagnostics import explain
from backend.grading import AnswerError, structured_matches
from backend.server import AppServer
from backend.storage import StudyStore


def value(expression, x, y):
    """Bounded test-only AST evaluator, independent of the production algebra."""
    def walk(node):
        if isinstance(node, ast.Constant) and type(node.value) in (int, float):return node.value
        if isinstance(node, ast.Name):return {'x':x,'y':y,'pi':math.pi}[node.id]
        if isinstance(node, ast.UnaryOp):return -walk(node.operand) if isinstance(node.op, ast.USub) else walk(node.operand)
        if isinstance(node, ast.BinOp):
            a,b=walk(node.left),walk(node.right)
            if isinstance(node.op,ast.Add):return a+b
            if isinstance(node.op,ast.Sub):return a-b
            if isinstance(node.op,ast.Mult):return a*b
            if isinstance(node.op,ast.Div):return a/b
            if isinstance(node.op,ast.Pow):return a**b
        if isinstance(node,ast.Call) and isinstance(node.func,ast.Name) and len(node.args)==1:
            a=walk(node.args[0]);return {'sin':math.sin,'cos':math.cos,'tan':math.tan,'cot':lambda t:1/math.tan(t)}[node.func.id](a)
        raise AssertionError(ast.dump(node))
    return walk(ast.parse(expression.replace('^','**'),mode='eval').body)


class TrigDerivations(unittest.TestCase):
    def accepts(self, answer, response):
        try:return structured_matches(answer,response,None)
        except AnswerError:return False

    def test_six_hundred_keys_against_independent_school_lemmas(self):
        seen=set();kinds=set();checks=0
        for index,family in enumerate(C.FAMILIES[C.TOPIC_ID][19:],19):
            for i in range(10):
                for j in range(10):
                    task=family(i,j);r=task['response'];p=r['proof'];a=json.loads(task['answer']);kinds.add((p['mode'],p['function']))
                    self.assertNotIn(task['ru'],seen);seen.add(task['ru'])
                    self.assertEqual(generate(C.TOPIC_ID,index*100+i*10+j)['answer'],task['answer'])
                    self.assertLessEqual(len(task['answer']),4096)
                    self.assertEqual(set(a),{f['key'] for f in r['fields']})
                    # Compare every authored mathematical step with a separately
                    # evaluated circle/addition lemma at three generic points.
                    for x,y in ((.173,.419),(-.287,.613),(.731,-.193)):
                        A=value(p['a'],x,y);B=value(p.get('b','0'),x,y);mode=p['mode'];fn=p['function']
                        for f in r['fields']:
                            key=f['key']
                            if f['kind']=='equation':
                                left,right=a[key].split('=');self.assertAlmostEqual(value(left,x,y),value(right,x,y),delta=2e-7)
                            elif f['kind']=='expression':
                                actual=value(a[key],x,y)
                                if mode=='chord':expected=2-2*math.cos(A-B)
                                elif mode=='quotient' and key in ('numerator','denominator'):
                                    trig=math.sin if (key=='numerator')==(fn=='tan') else math.cos
                                    expected=trig(A+p['sign']*B)
                                elif mode=='reduction':
                                    trig=math.sin if key in ('sineShift','reducedSine') else math.cos
                                    expected=trig(p['quarter']*math.pi/2+p['sign']*A)
                                else:expected=value(r['source'],x,y)
                                self.assertAlmostEqual(actual,expected,delta=2e-7)
                            else:continue
                            checks+=1
        self.assertEqual(len(seen),600);self.assertEqual(checks,6300)
        for mode in ('chord','addition','double','half','quotient','reduction'):self.assertTrue(any(k[0]==mode for k in kinds))
        for fn in ('sin','cos','tan','cot'):self.assertIn(('reduction',fn),kinds)

    def test_exact_acceptance_mandatory_steps_rules_forms_and_domains(self):
        for family in C.FAMILIES[C.TOPIC_ID][19:]:
            for i,j in ((0,0),(1,2),(3,7),(8,9)):
                task=family(i,j);r=task['response'];answer=json.loads(task['answer'])
                with self.subTest(family=family.__name__,i=i,j=j):
                    self.assertTrue(self.accepts(task['answer'],r))
                    for f in r['fields']:
                        key=f['key'];missing=dict(answer);missing.pop(key);self.assertFalse(self.accepts(json.dumps(missing),r))
                        wrong=dict(answer)
                        wrong[key]='trials' if f['kind']=='choice' else 'sin(x)!=0' if answer[key]=='all' else 'all' if f['kind']=='restrictions' else '0=0' if f['kind']=='equation' else '('+answer[key]+')+1'
                        self.assertFalse(self.accepts(json.dumps(wrong),r),key)
                    self.assertFalse(self.accepts(json.dumps({'formula':answer['formula'],'restrictions':answer['restrictions']}),r))
                    # A new pole is disallowed even when algebraic cancellation
                    # leaves the same expression at generic numerical points.
                    expression=next(f['key'] for f in r['fields'] if f['kind']=='expression')
                    wrong=dict(answer);wrong[expression]='('+wrong[expression]+')*sin(x)/sin(x)'
                    if answer['restrictions']=='all':self.assertFalse(self.accepts(json.dumps(wrong),r))
                    # Keep expanded form where the exercise explicitly requires it.
                    equivalent=dict(answer);equivalent[expression]=equivalent[expression]+'+0'
                    self.assertTrue(self.accepts(json.dumps(equivalent),r))

    def test_bad_payloads_and_source_mismatch(self):
        task=C.derive_cos_difference(0,0);r=task['response']
        for raw in ('null','[]','{}','x'*4097,task['answer'][:-1]+',"rule1":"chord_coordinates"}'):
            self.assertFalse(self.accepts(raw,r))
        changed=dict(r,source='cos(x+y)');self.assertFalse(self.accepts(task['answer'],changed))
        changed=dict(r,assumptions='sin(x)!=0');self.assertFalse(self.accepts(task['answer'],changed))

    def test_sine_difference_explicitly_grants_previously_derived_sum_lemma(self):
        for i in range(10):
            for j in range(10):
                task=C.derive_addition(i,j);p=task['response']['proof']
                if p['function']=='sin' and p['sign']==-1:
                    self.assertIn('Формула sin(U+V)=sin(U)cos(V)+cos(U)sin(V) уже также выведена.',task['ru'])
                    self.assertEqual(json.loads(task['answer'])['rule1'],'sine_addition_substitution')

    def test_feedback_names_only_incorrect_authored_steps_after_submission(self):
        task=C.derive_cos_difference(1,2);answer=json.loads(task['answer'])
        answer['rule2']='trials';answer['rotatedChord']='0'
        feedback=explain(task,{'correct':False,'submitted':json.dumps(answer)})
        self.assertIn('Основание перехода 2',feedback)
        self.assertIn('Та же хорда',feedback)
        self.assertNotIn('Полное выведенное равенство',feedback)
        self.assertNotIn(json.loads(task['answer'])['rotatedChord'],feedback)
        self.assertIsNone(explain(task,{'correct':True,'submitted':task['answer']}))
        self.assertIsNone(explain(task,{'correct':False,'timedOut':True,'submitted':json.dumps(answer)}))

    def test_public_http_and_restart_all_six_derivations(self):
        with tempfile.TemporaryDirectory() as directory:
            store=StudyStore(directory);server=AppServer(('127.0.0.1',0),store)
            worker=threading.Thread(target=server.serve_forever,daemon=True);worker.start()
            def call(path,data):
                c=http.client.HTTPConnection(*server.server_address,timeout=10)
                try:
                    c.request('POST',path,json.dumps(data),{'Content-Type':'application/json'})
                    r=c.getresponse();raw=r.read();self.assertEqual(r.status,200,raw);return json.loads(raw)
                finally:c.close()
            try:
                for seed in (1912,2012,2112,2212,2312,2412):
                    task=generate(C.TOPIC_ID,seed)
                    with patch.object(store,'select_questions',return_value=[[C.TOPIC_ID,seed]]):s=call('/api/sessions',{'mode':'test','topics':[C.TOPIC_ID],'count':1,'secondsPerQuestion':None})
                    self.assertNotIn('answer',s['question']);self.assertNotIn('solution',s['question'])
                    self.assertEqual(s['question']['response'],task['response'])
                    done=call('/api/sessions/'+s['id']+'/answer',{'index':0,'answer':task['answer']})
                    self.assertEqual(done['correct'],1);self.assertTrue(done['finished'])
                    result=done['results'][0];self.assertIn('Основание перехода',result['answerDisplay'])
                    self.assertEqual(StudyStore(directory).access(s['id'])['results'],done['results'])
            finally:server.shutdown();worker.join(timeout=5);server.server_close()


if __name__=='__main__':unittest.main()
