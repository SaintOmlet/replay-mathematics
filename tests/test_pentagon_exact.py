"""Independent quartic polynomial oracle; no production field arithmetic."""
import ast
import copy
import json
import math
import unittest
from dataclasses import FrozenInstanceError
from decimal import Decimal, localcontext
from fractions import Fraction as Q

from backend import pentagon_exact as P, exact_radicals as E
from backend import compass_polygons as bank, compass_construction as kernel
from backend.grading import AnswerError
from tests.test_compass_construction import rsqrt


# Canonical Q[z]/(z^4-20z^2+80), independently tensored with rational
# prime square roots other than sqrt(5), which equals (z^2-10)/2.
def const(x):return {(0, ()): Q(x)} if x else {}
def plus(a,b):
    out=dict(a)
    for key,c in b.items():out[key]=out.get(key,Q(0))+c
    return {key:c for key,c in out.items() if c}
def times_scalar(a,k):return {key:c*k for key,c in a.items() if c*k}
def minus(a,b):return plus(a,times_scalar(b,-1))
def reduce_degree(k):
    if k<4:return {k:Q(1)}
    out={}
    for exponent,coefficient in reduce_degree(k-2).items():out[exponent]=out.get(exponent,Q(0))+20*coefficient
    for exponent,coefficient in reduce_degree(k-4).items():out[exponent]=out.get(exponent,Q(0))-80*coefficient
    return {key:c for key,c in out.items() if c}
def product(a,b):
    out={}
    for (i,first),x in a.items():
        for (j,second),y in b.items():
            common=set(first)&set(second);basis=tuple(sorted(set(first)^set(second)))
            for exponent,c in reduce_degree(i+j).items():
                key=(exponent,basis);out[key]=out.get(key,Q(0))+x*y*c*math.prod(common)
    return {key:c for key,c in out.items() if c}
Z={(1,()):Q(1)}
W={(3,()):Q(1,4),(1,()):Q(-3)}
ROOT5={(2,()):Q(1,2),(0,()):Q(-5)}
def root(value):
    if not value or set(value)=={(0,())}:
        out={}
        for basis,c in rsqrt(value.get((0,()),Q(0))).items():
            if 5 in basis:
                out=plus(out,product({(0,tuple(p for p in basis if p!=5)):c},ROOT5))
            else:out=plus(out,{(0,basis):c})
        return out
    for base,special in (({(2,()):Q(1)},Z),({(0,()):Q(20),(2,()):Q(-1)},W)):
        pivot=next(iter(base));q=value.get(pivot,Q(0))/base[pivot]
        if q>=0 and value==times_scalar(base,q):return product(root(const(q)),special)
    raise AssertionError('Unsupported independent oracle root')
def exact(raw):
    def visit(node):
        if isinstance(node,ast.Constant) and type(node.value) in (int,float):return const(Q(ast.get_source_segment(source,node)))
        if isinstance(node,ast.UnaryOp) and isinstance(node.op,(ast.USub,ast.UAdd)):return times_scalar(visit(node.operand),-1 if isinstance(node.op,ast.USub) else 1)
        if isinstance(node,ast.Call) and isinstance(node.func,ast.Name) and node.func.id=='sqrt' and len(node.args)==1:return root(visit(node.args[0]))
        if isinstance(node,ast.BinOp):
            a,b=visit(node.left),visit(node.right)
            if isinstance(node.op,ast.Add):return plus(a,b)
            if isinstance(node.op,ast.Sub):return minus(a,b)
            if isinstance(node.op,ast.Mult):return product(a,b)
            if isinstance(node.op,ast.Div):
                assert set(b)=={(0,())};return times_scalar(a,1/b[(0,())])
            if isinstance(node.op,ast.Pow):
                assert set(b)=={(0,())} and b[(0,())].denominator==1 and b[(0,())]>=0
                out=const(1)
                for _ in range(int(b[(0,())])):out=product(out,a)
                return out
        raise AssertionError(ast.dump(node))
    source=raw.replace('^','**');return visit(ast.parse(source,mode='eval').body)
def decimal(value):
    with localcontext() as context:
        context.prec=90;z=(Decimal(10)+2*Decimal(5).sqrt()).sqrt()
        return sum((Decimal(c.numerator)/Decimal(c.denominator)*z**k*Decimal(math.prod(basis)).sqrt() for (k,basis),c in value.items()),Decimal(0))
def pminus(a,b):return tuple(minus(x,y) for x,y in zip(a,b))
def dot(a,b):return plus(product(a[0],b[0]),product(a[1],b[1]))
def cross(a,b):return minus(product(a[0],b[1]),product(a[1],b[0]))
def distance(a,b):return dot(pminus(a,b),pminus(a,b))


def independent_pentagon_graph(task):
    objects={name:('point',tuple(exact(x) for x in row)) for name,row in task['response']['source'].items()}
    def on(curve,p):
        if curve[0]=='line':
            a,b,c=curve[1];return not plus(plus(product(a,p[0]),product(b,p[1])),c)
        return distance(p,curve[1][0])==curve[1][1]
    answer=json.loads(task['answer'])
    for index,step in enumerate(answer['steps'],1):
        assert step['id']=='s'+str(index)
        assert all(ref in objects for ref in step['refs'])
        parents=[objects[ref] for ref in step['refs']]
        if step['op']=='line':
            assert len(parents)==2 and all(obj[0]=='point' for obj in parents)
            a,b=(obj[1] for obj in parents);assert a!=b
            x,y=minus(a[1],b[1]),minus(b[0],a[0]);c=times_scalar(plus(product(x,a[0]),product(y,a[1])),-1)
            obj=('line',(x,y,c))
        elif step['op']=='circle':
            assert len(parents)==3 and all(obj[0]=='point' for obj in parents)
            center,a,b=(obj[1] for obj in parents);r2=distance(a,b);assert r2
            obj=('circle',(center,r2))
        else:
            assert len(parents)==2 and all(obj[0] in ('line','circle') for obj in parents)
            if parents[0][0]==parents[1][0]=='line':assert cross(parents[0][1][:2],parents[1][1][:2])
            if parents[0][0]==parents[1][0]=='circle':assert parents[0][1][0]!=parents[1][1][0]
            point=tuple(exact(x) for x in step['point']);assert all(on(obj,point) for obj in parents)
            obj=('point',point)
        objects[step['id']]=obj
    return objects,on,answer['final']


class PentagonExactTests(unittest.TestCase):
    def test_quartic_conjugate_roots_and_independent_arithmetic_inverses(self):
        z=P.Z;w=P.parse('sqrt(10-2*sqrt(5))')
        self.assertEqual(z**4-20*z*z+80,0)
        self.assertEqual(z*w,P.parse('4*sqrt(5)'))
        self.assertEqual(z*z+w*w,20)
        self.assertEqual(w,(z**3-12*z)/4)
        self.assertEqual(exact(str(z)),Z)
        self.assertEqual(exact(str(w)),W)
        self.assertEqual(P.parse('sqrt((5+sqrt(5))/2)'),z/2)
        self.assertEqual(P.parse('sqrt((5-sqrt(5))/2)'),w/2)
        values=[P.coerce(0),P.coerce(Q(3,7)),z,w,1-z,2+w,P.parse('sqrt(3)')+z,P.parse('sqrt(2)')*z-P.parse('sqrt(5)')]
        for a in values:
            self.assertEqual(P.parse(P.format(a)),a)
            self.assertEqual(P.sign(a),0 if not exact(str(a)) else 1 if decimal(exact(str(a)))>0 else -1)
            if a:
                inverse=1/a
                self.assertEqual(product(exact(str(a)),exact(str(inverse))),const(1))
                self.assertEqual(a*inverse,1)
            for b in values:
                self.assertEqual(exact(str(a+b)),plus(exact(str(a)),exact(str(b))))
                self.assertEqual(exact(str(a*b)),product(exact(str(a)),exact(str(b))))

    def test_signs_canonical_hash_core_equality_false_zero_and_close_comparisons(self):
        for source in ('0','3/7','sqrt(2)','2+sqrt(5)'):
            base=E.parse(source);value=P.parse(source)
            self.assertEqual(base,value);self.assertEqual(value,base)
            self.assertEqual(hash(base),hash(value));self.assertEqual(len({base,value}),1)
        self.assertEqual(len({P.Z,P.parse('sqrt(40+8*sqrt(5))/2')}),1)
        self.assertNotEqual(P.Z,P.parse('3.804226065180614'))
        self.assertTrue(P.Z-P.parse('3.804226065180614'))
        self.assertFalse(P.Z*P.Z-P.parse('10+2*sqrt(5)'))
        with localcontext() as context:
            context.prec=90;z=(Decimal(10)+2*Decimal(5).sqrt()).sqrt();lower=Q(int(z*(1<<100)),1<<100)
        self.assertGreater(P.Z,lower);self.assertLess(P.Z,lower+Q(1,1<<100))
        self.assertLess(-P.Z,-lower);self.assertEqual(P.sign(P.Z-P.Z),0)
        with self.assertRaises(AnswerError):1/(P.Z*P.Z-P.parse('10+2*sqrt(5)'))
        with self.assertRaises(AnswerError):E.parse('sqrt(10+2*sqrt(5))')

    def test_parser_bounds_unsupported_domains_and_immutability(self):
        with self.assertRaises(FrozenInstanceError):P.Z.a=E.rational(1)
        for raw in ('','sqrt(2+sqrt(2))','sqrt(10+sqrt(5))','sqrt(sqrt(10+2*sqrt(5)))','sqrt(-1)','1/0','0^0','0^-1','2^9','2^(1/2)','9'*33,'1'*161,'('*22+'1'+')'*22,"__import__('os')",None):
            with self.subTest(raw=str(raw)[:35]),self.assertRaises(AnswerError):P.parse(raw)
        with self.assertRaises(AnswerError):P.coerce(1.5)
        for family in (bank.regular3,bank.regular4,bank.regular5,bank.regular6,bank.regular8):
            task=family(0,0)
            for domain in (None,'pentagon','octagon'):
                if family is bank.regular5 and domain=='pentagon':continue
                response=copy.deepcopy(task['response']);response['numberDomain']=domain
                with self.assertRaises(AnswerError):kernel.matches(task['answer'],response)
            if family is bank.regular5:
                response=copy.deepcopy(task['response']);del response['numberDomain']
                with self.assertRaises(AnswerError):kernel.matches(task['answer'],response)

    def test_all_100_actual_pentagon_dags_by_independent_quartic_oracle(self):
        prompts=set();max_length=0
        for i in range(10):
            for j in range(10):
                task=bank.regular5(i,j);objects,on,final=independent_pentagon_graph(task)
                self.assertEqual(task['response']['numberDomain'],'pentagon')
                answer=json.loads(task['answer']);steps={s['id']:s for s in answer['steps']}
                self.assertEqual(len(steps),28);self.assertEqual(len(final['vertices']),5);self.assertEqual(len(final['sides']),5)
                self.assertEqual(final['vertices'][0],'A')
                o,a=objects['O'][1],objects['A'][1];r2=distance(o,a);self.assertEqual(r2,const((2+i%4)**2))
                vertices=[objects[ref][1] for ref in final['vertices']];cosine=times_scalar(minus(ROOT5,const(1)),Q(1,4));edge2=times_scalar(product(r2,minus(const(1),cosine)),2)
                for k,current in enumerate(vertices):
                    previous,following=vertices[(k-1)%5],vertices[(k+1)%5]
                    u,v=pminus(current,o),pminus(following,o)
                    self.assertEqual(dot(u,u),r2);self.assertEqual(dot(u,v),product(r2,cosine));self.assertGreater(decimal(cross(u,v)),0)
                    self.assertEqual(distance(current,following),edge2)
                    self.assertEqual(dot(pminus(previous,current),pminus(following,current)),times_scalar(product(edge2,cosine),-1))
                    self.assertTrue(on(objects[final['sides'][k]],current));self.assertTrue(on(objects[final['sides'][k]],following))
                    if k:self.assertEqual(steps[final['vertices'][k]]['op'],'intersection')
                # The traditional construction's midpoint, perpendicular and
                # golden cut are checked independently, as well as all curves.
                for x,center,end in zip(objects['s13'][1],o,a):self.assertEqual(times_scalar(minus(x,center),2),minus(end,center))
                self.assertFalse(dot(pminus(objects['s8'][1],o),pminus(a,o)))
                self.assertEqual(distance(objects['s8'][1],objects['s15'][1]),edge2)
                self.assertTrue(kernel.matches(task['answer'],task['response']))
                self.assertNotIn(task['ru'],prompts);prompts.add(task['ru']);max_length=max(max_length,len(task['answer']))
        self.assertEqual(len(prompts),100);self.assertLessEqual(max_length,8192)

    def test_alternative_graph_star_orientation_finals_and_exact_residual_attacks(self):
        task=bank.regular5(2,3);original=json.loads(task['answer'])
        answer=copy.deepcopy(original)
        for step in answer['steps']:
            if step['op']=='circle':step['refs'][1:]=reversed(step['refs'][1:])
            else:step['refs'].reverse()
        raw=json.dumps(answer);independent_pentagon_graph(dict(task,answer=raw));self.assertTrue(kernel.matches(raw,task['response']))
        for multiplier,accepted in ((2,False),(4,False)):
            answer=copy.deepcopy(original);vertices=[original['final']['vertices'][(multiplier*k)%5] for k in range(5)];answer['final']['vertices']=vertices
            for k,ref in enumerate(answer['final']['sides']):answer['steps'][int(ref[1:])-1]['refs']=[vertices[k],vertices[(k+1)%5]]
            raw=json.dumps(answer);independent_pentagon_graph(dict(task,answer=raw));self.assertEqual(kernel.matches(raw,task['response']),accepted)
            if multiplier==4:
                response=copy.deepcopy(task['response']);response['given']['side']=0;self.assertTrue(kernel.matches(raw,response))
        for final in ({'vertices':original['final']['vertices'][:-1],'sides':original['final']['sides']}, {'vertices':['A']*5,'sides':original['final']['sides']}, {'vertices':['A','O',*original['final']['vertices'][2:]],'sides':original['final']['sides']}):
            answer=copy.deepcopy(original);answer['final']=final
            try:self.assertFalse(kernel.matches(json.dumps(answer),task['response']))
            except AnswerError:pass
        for number in ('3.804226065180614','sqrt(2+sqrt(2))'):
            answer=copy.deepcopy(original);answer['steps'][16]['point'][0]=number
            with self.assertRaises(AnswerError):kernel.matches(json.dumps(answer),task['response'])


if __name__=='__main__':unittest.main()
