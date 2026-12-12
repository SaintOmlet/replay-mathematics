import ast
import copy
import json
import math
import unittest
from dataclasses import FrozenInstanceError
from fractions import Fraction as Q
from pathlib import Path

from backend import compass_construction as G, compass_curriculum as C
from backend import exact_radicals as E
from backend.grading import AnswerError


# Independent multiquadratic oracle for the displayed canonical coordinates.
# Production ExactRadical and geometry helpers are not used for these residuals.
def radd(a,b):
    out=dict(a)
    for basis,value in b.items():out[basis]=out.get(basis,Q(0))+value
    return {basis:value for basis,value in out.items() if value}
def rscale(a,k):return {basis:value*k for basis,value in a.items() if value*k}
def rsub(a,b):return radd(a,rscale(b,-1))
def rmul(a,b):
    out={}
    for first,x in a.items():
        for second,y in b.items():
            common=set(first)&set(second);basis=tuple(sorted(set(first)^set(second)));out[basis]=out.get(basis,Q(0))+x*y*math.prod(common)
    return {basis:value for basis,value in out.items() if value}
def rconstant(value):return {():Q(value)} if value else {}
def rsqrt(value):
    assert value>=0
    if not value:return {}
    number=value.numerator*value.denominator;coefficient=Q(1,value.denominator);basis=[];prime=2
    while prime*prime<=number:
        power=0
        while number%prime==0:power+=1;number//=prime
        coefficient*=prime**(power//2)
        if power%2:basis.append(prime)
        prime+=1
    if number>1:basis.append(number)
    return {tuple(basis):coefficient}
def radical(raw):
    def visit(node):
        if isinstance(node,ast.Constant) and type(node.value) is int:return rconstant(node.value)
        if isinstance(node,ast.UnaryOp) and isinstance(node.op,(ast.USub,ast.UAdd)):return rscale(visit(node.operand),-1 if isinstance(node.op,ast.USub) else 1)
        if isinstance(node,ast.Call) and isinstance(node.func,ast.Name) and node.func.id=='sqrt' and len(node.args)==1 and not node.keywords:
            value=visit(node.args[0]);assert not value or set(value)=={()};return rsqrt(value.get((),Q(0)))
        if isinstance(node,ast.BinOp):
            left,right=visit(node.left),visit(node.right)
            if isinstance(node.op,ast.Add):return radd(left,right)
            if isinstance(node.op,ast.Sub):return rsub(left,right)
            if isinstance(node.op,ast.Mult):return rmul(left,right)
            if isinstance(node.op,ast.Div) and set(right)=={()} and right[()]:return rscale(left,1/right[()])
            if isinstance(node.op,ast.Pow) and set(right)=={()} and right[()].denominator==1 and 1<=right[()]<=4:
                out=rconstant(1)
                for _ in range(int(right[()])):out=rmul(out,left)
                return out
        raise AssertionError('Unexpected canonical oracle input: '+raw)
    return visit(ast.parse(raw.replace('^','**'),mode='eval').body)
def psub(a,b):return tuple(rsub(x,y) for x,y in zip(a,b))
def rdot(a,b):return radd(rmul(a[0],b[0]),rmul(a[1],b[1]))
def rcross(a,b):return rsub(rmul(a[0],b[1]),rmul(a[1],b[0]))
def rdistance(a,b):return rdot(psub(a,b),psub(a,b))
def approx(value):return sum(float(coefficient)*math.sqrt(math.prod(basis)) for basis,coefficient in value.items())
def rsign(value):
    if not value:return 0
    result=approx(value);assert abs(result)>1e-9;return 1 if result>0 else -1


def independent_graph(task):
    objects={name:('point',tuple(radical(value) for value in p)) for name,p in task['response']['source'].items()};answer=json.loads(task['answer'])
    def on(obj,p):
        if obj[0]=='line':
            a,b,c=obj[1];return not radd(radd(rmul(a,p[0]),rmul(b,p[1])),c)
        return rdistance(p,obj[1][0])==obj[1][1]
    for index,step in enumerate(answer['steps'],1):
        assert step['id']=='s'+str(index);assert all(ref in objects for ref in step['refs']);parents=[objects[ref] for ref in step['refs']]
        if step['op']=='line':
            assert len(parents)==2 and all(obj[0]=='point' for obj in parents);p,q=(obj[1] for obj in parents);assert p!=q;a=rsub(p[1],q[1]);b=rsub(q[0],p[0]);c=rscale(radd(rmul(a,p[0]),rmul(b,p[1])),-1);obj=('line',(a,b,c))
        elif step['op']=='circle':
            assert len(parents)==3 and all(obj[0]=='point' for obj in parents);center,p,q=(obj[1] for obj in parents);r2=rdistance(p,q);assert r2;obj=('circle',(center,r2))
        else:
            assert len(parents)==2 and all(obj[0] in ('circle','line') for obj in parents);p=tuple(radical(value) for value in step['point']);assert all(on(curve,p) for curve in parents)
            if parents[0][0]==parents[1][0]=='circle':assert parents[0][1][0]!=parents[1][1][0]
            if parents[0][0]==parents[1][0]=='line':assert rcross(parents[0][1][:2],parents[1][1][:2])
            obj=('point',p)
        objects[step['id']]=obj
    return objects,on,answer['final']


def reflected_answer(task,exclude=()):
    answer=json.loads(task['answer']);p={name:tuple(E.parse(value) for value in row) for name,row in task['response']['source'].items()};origin=p['T'];u=G.minus(p['U'],origin);den=G.dot(u,u)
    for step in answer['steps']:
        if step['op']!='intersection' or step['id'] in exclude:continue
        q=tuple(E.parse(value) for value in step['point']);v=G.minus(q,origin);projection=G.dot(v,u)/den;reflected=tuple(o+2*projection*d-x for o,d,x in zip(origin,u,v));step['point']=list(map(str,reflected))
    return json.dumps(answer)


class CompassConstructionTests(unittest.TestCase):
    def test_nine_hundred_full_chains_by_independent_exact_circle_line_oracle(self):
        prompts=set();modes=set();largest=0;max_steps=0
        for families in C.FAMILIES.values():
            for family in families:
                for i in range(10):
                    for j in range(10):
                        task=family(i,j);r=task['response'];mode=r['given']['mode'];objects,on,final=independent_graph(task)
                        self.assertTrue(G.matches(task['answer'],r),(mode,i,j));self.assertEqual(task,family(i,j));self.assertNotIn(task['ru'],prompts);prompts.add(task['ru']);modes.add(mode);largest=max(largest,len(task['answer']));max_steps=max(max_steps,len(json.loads(task['answer'])['steps']))
                        self.assertNotIn('answer',r);p={name:objects[name][1] for name in r['source']}
                        if mode=='midpoint':
                            q=objects[final['point']][1]
                            for value,a,b in zip(q,p['A'],p['B']):self.assertEqual(rscale(value,2),radd(a,b))
                        elif mode=='perp_bisector':
                            line=objects[final['line']];mid=tuple(rscale(radd(a,b),Q(1,2)) for a,b in zip(p['A'],p['B']));self.assertTrue(on(line,mid));self.assertFalse(rcross(line[1][:2],psub(p['B'],p['A'])))
                        elif mode in ('perp_on','perp_off'):
                            line=objects[final['line']];h=objects[final['foot']][1];self.assertTrue(on(line,p['P']));self.assertTrue(on(line,h));self.assertFalse(rcross(psub(h,p['A']),psub(p['B'],p['A'])));self.assertFalse(rdot(psub(h,p['P']),psub(p['B'],p['A'])))
                        elif mode in ('copy_angle','angle_bisector'):
                            q=objects[final['point']][1];origin=p['T'] if mode=='copy_angle' else p['O'];w=psub(q,origin);u,v=psub(p['A'],p['O']),psub(p['B'],p['O']);self.assertTrue(on(objects[final['line']],origin));self.assertTrue(on(objects[final['line']],q))
                            if mode=='copy_angle':
                                t=psub(p['U'],origin);source_dot=rdot(u,v);target_dot=rdot(t,w);self.assertEqual(rsign(source_dot),rsign(target_dot));self.assertEqual(rmul(rmul(source_dot,source_dot),rmul(rdot(t,t),rdot(w,w))),rmul(rmul(target_dot,target_dot),rmul(rdot(u,u),rdot(v,v))));self.assertEqual(rsign(rcross(t,w)),r['given']['side'])
                            else:self.assertEqual(rsign(rcross(u,w)),rsign(rcross(u,v)));self.assertEqual(rsign(rcross(w,v)),rsign(rcross(u,v)));self.assertGreater(approx(rdot(w,u)),0);self.assertGreater(approx(rdot(w,v)),0);self.assertEqual(rmul(rmul(rdot(w,u),rdot(w,u)),rdot(v,v)),rmul(rmul(rdot(w,v),rdot(w,v)),rdot(u,u)))
                        else:
                            a,b,c=(objects[name][1] for name in final['vertices']);self.assertTrue(rcross(psub(b,a),psub(c,a)));self.assertFalse(rcross(psub(b,a),psub(p['U'],p['T'])));self.assertGreater(approx(rdot(psub(b,a),psub(p['U'],p['T']))),0)
                            for name,start,end in zip(final['sides'],(a,b,c),(b,c,a)):self.assertTrue(on(objects[name],start));self.assertTrue(on(objects[name],end))
                            if mode=='triangle_sss':self.assertEqual(rdistance(a,b),rdistance(p['M'],p['N']));self.assertEqual(rdistance(a,c),rdistance(p['R'],p['S']));self.assertEqual(rdistance(b,c),rdistance(p['K'],p['L']))
                            elif mode=='triangle_sas':self.assertEqual(rdistance(a,b),rdistance(p['M'],p['N']));self.assertEqual(rdistance(a,c),rdistance(p['R'],p['S']))
                            else:self.assertEqual(rdistance(a,b),rdistance(p['D'],p['E']))
        self.assertEqual(len(prompts),900);self.assertEqual(modes,{'midpoint','perp_bisector','perp_on','perp_off','copy_angle','angle_bisector','triangle_sss','triangle_sas','triangle_asa'});self.assertLess(largest,8192);self.assertEqual(max_steps,22)

    def test_valid_alternative_radius_and_full_independent_construction(self):
        task=C.midpoint(0,0)
        steps=[{'id':'s1','op':'line','refs':['A','B']},{'id':'s2','op':'circle','refs':['A','A','B']},{'id':'s3','op':'intersection','refs':['s1','s2'],'point':['-7','-5']},{'id':'s4','op':'circle','refs':['A','s3','B']},{'id':'s5','op':'circle','refs':['B','s3','B']},{'id':'s6','op':'intersection','refs':['s4','s5'],'point':['-4','-5+sqrt(15)']},{'id':'s7','op':'intersection','refs':['s4','s5'],'point':['-4','-5-sqrt(15)']},{'id':'s8','op':'line','refs':['s6','s7']},{'id':'s9','op':'intersection','refs':['s1','s8'],'point':['-4','-5']}]
        raw=json.dumps({'steps':steps,'final':{'point':'s9'}});self.assertTrue(G.matches(raw,task['response']));independent_graph(dict(task,answer=raw))

    def test_both_mirrored_triangle_branches_and_copied_angle_side(self):
        for family,excluded in ((C.triangle_sss,()),(C.triangle_sas,('s3',)),(C.triangle_asa,('s6','s15'))):
            for i,j in ((0,0),(2,5),(4,6),(9,9)):
                task=family(i,j);raw=reflected_answer(task,excluded);self.assertTrue(G.matches(raw,task['response']));independent_graph(dict(task,answer=raw))
        for i,j in ((0,0),(1,2),(4,5),(9,9)):
            task=C.copy_angle(i,j);opposite=reflected_answer(task,('s3',));self.assertFalse(G.matches(opposite,task['response']));unrestricted=copy.deepcopy(task['response']);unrestricted['given']['side']=0;self.assertTrue(G.matches(opposite,unrestricted));self.assertTrue(G.matches(task['answer'],unrestricted))

    def test_no_free_points_guesses_forward_redefinitions_or_wrong_types(self):
        task=C.midpoint(0,0);r=task['response'];answer=json.loads(task['answer'])
        wrong=copy.deepcopy(answer);wrong['steps'][0]={'id':'s1','op':'point','refs':[],'point':['-4','-5']}
        with self.assertRaises(AnswerError):G.matches(json.dumps(wrong),r)
        wrong=copy.deepcopy(answer);wrong['final']['point']='A'
        with self.assertRaises(AnswerError):G.matches(json.dumps(wrong),r)
        for refs in (['s1','A'],['s9','A'],['missing','A']):
            wrong=copy.deepcopy(answer);wrong['steps'][0]['refs']=refs
            with self.assertRaises(AnswerError):G.matches(json.dumps(wrong),r)
        wrong=copy.deepcopy(answer);wrong['steps'][1]['id']='s1'
        with self.assertRaises(AnswerError):G.matches(json.dumps(wrong),r)
        wrong=copy.deepcopy(answer);wrong['steps'][1]['refs']=['A','s1','B']
        with self.assertRaises(AnswerError):G.matches(json.dumps(wrong),r)
        wrong=copy.deepcopy(answer);wrong['steps'][1]['refs']=['A','A','A']
        with self.assertRaises(AnswerError):G.matches(json.dumps(wrong),r)
        wrong=copy.deepcopy(answer);wrong['steps'][0]={'id':'s1','op':'line','refs':['A','A']}
        with self.assertRaises(AnswerError):G.matches(json.dumps(wrong),r)

    def test_nonfinite_intersections_and_wrong_own_coordinates_rejected(self):
        task=C.midpoint(0,0);r=task['response']
        for operation,refs,p in (('circle',['A','A','B'],r['source']['B']),('line',['A','B'],r['source']['A'])):
            raw=json.dumps({'steps':[{'id':'s1','op':operation,'refs':refs},{'id':'s2','op':operation,'refs':refs},{'id':'s3','op':'intersection','refs':['s1','s2'],'point':p}],'final':{'point':'s3'}})
            with self.assertRaises(AnswerError):G.matches(raw,r)
        answer=json.loads(task['answer']);wrong=copy.deepcopy(answer);wrong['steps'][2]['point'][0]='123'
        with self.assertRaises(AnswerError):G.matches(json.dumps(wrong),r)
        # These two source length-bars are distinct parallel lines, not a selectable point.
        task=C.triangle_sas(0,0);r=task['response'];raw=json.dumps({'steps':[{'id':'s1','op':'line','refs':['M','N']},{'id':'s2','op':'line','refs':['R','S']},{'id':'s3','op':'intersection','refs':['s1','s2'],'point':['0','0']}],'final':{'vertices':['T','s3','s3'],'sides':['s1','s2','s1']}})
        with self.assertRaises(AnswerError):G.matches(raw,r)

    def test_internal_bisector_not_external_opposite_or_vertex(self):
        task=C.angle_bisector(0,3);r=task['response'];answer=json.loads(task['answer']);p={name:tuple(E.parse(value) for value in row) for name,row in r['source'].items()};d=tuple(E.parse(value) for value in answer['steps'][2]['point']);x=tuple(E.parse(value) for value in answer['steps'][5]['point']);other=tuple(a+b-c for a,b,c in zip(p['A'],d,x));answer['steps'][5]['point']=list(map(str,other));self.assertFalse(G.matches(json.dumps(answer),r))
        task=C.angle_bisector(0,2);answer=json.loads(task['answer']);self.assertEqual(task['response']['given']['mode'],'angle_bisector');answer['final']['point']='O'
        with self.assertRaises(AnswerError):G.matches(json.dumps(answer),task['response'])

    def test_objects_are_immutable_and_source_change_invalidates_old_coordinates(self):
        task=C.midpoint(1,2);_,_,_,answer,objects=G.graph(task['answer'],task['response']);before=objects['s1'].parents;answer['steps'][0]['refs'][0]='B';self.assertEqual(objects['s1'].parents,before)
        with self.assertRaises(FrozenInstanceError):objects['s1'].parents=('A','A')
        self.assertIsInstance(objects['s1'].data,tuple)
        for family in (C.midpoint,C.perp_off,C.copy_angle,C.triangle_sss,C.triangle_sas,C.triangle_asa):
            first=family(1,2);second=family(4,7)
            try:self.assertFalse(G.matches(first['answer'],second['response']))
            except AnswerError:pass

    def test_bounds_schema_nested_radicals_and_no_float_verdict(self):
        task=C.midpoint(0,0);r=task['response'];answer=json.loads(task['answer'])
        for raw in ('{}','[]','null','x'*8193,json.dumps(dict(answer,extra='1')),'{"steps":[],"steps":[],"final":{}}'):
            with self.assertRaises(AnswerError):G.matches(raw,r)
        wrong=copy.deepcopy(answer);wrong['steps']=wrong['steps']*5
        with self.assertRaises(AnswerError):G.matches(json.dumps(wrong),r)
        for value in ('sqrt(2+sqrt(2))','1.4142135623730951','2'*121,True,None):
            wrong=copy.deepcopy(answer);wrong['steps'][2]['point'][0]=value
            with self.assertRaises(AnswerError):G.matches(json.dumps(wrong),r)
        broken=copy.deepcopy(r);broken['source']['B']=broken['source']['A'][:]
        with self.assertRaises(AnswerError):G.matches(task['answer'],broken)
        self.assertFalse(G.matches(None,r));self.assertEqual(G.describe('bad',r),'—');self.assertIn('intersection',G.describe(task['answer'],r))
        tree=ast.parse(Path(G.__file__).read_text(encoding='utf-8'))
        self.assertFalse(any(isinstance(node,ast.Call) and isinstance(node.func,ast.Name) and node.func.id in ('eval','exec','float') for node in ast.walk(tree)))


if __name__=='__main__':unittest.main()
