"""Independent exact polynomial oracle; no production parsing or derivation."""
import ast
from fractions import Fraction as Q
import json
import unittest

from backend import vector_proof as P,vector_proof_curriculum as C


def add(a,b):
    out=dict(a)
    for monomial,c in b.items():out[monomial]=out.get(monomial,Q(0))+c
    return {m:c for m,c in out.items() if c}
def scale(a,k):return {m:c*k for m,c in a.items() if c*k}
def mul(a,b):
    out={}
    for m,c in a.items():
        for n,d in b.items():
            key=tuple(sorted(m+n));out[key]=out.get(key,Q(0))+c*d
    return {m:c for m,c in out.items() if c}
def const(n):return {():Q(n)} if n else {}
def var(s):return {(s,):Q(1)}
def vscale(v,k):return tuple(scale(x,k) for x in v)
def vadd(a,b):return tuple(add(x,y) for x,y in zip(a,b))
def vsub(a,b):return vadd(a,vscale(b,-1))
def dot(a,b):return add(mul(a[0],b[0]),mul(a[1],b[1]))


def environment(mode):
    env={s:var(s) for s in 'pqrstz'};env['k']=var('k')
    env.update(u=(env['p'],env['q']),v=(env['r'],env['s']),w=(env['t'],env['z']))
    if mode=='rectangle':env['v']=(scale(mul(env['k'],env['q']),-1),mul(env['k'],env['p']))
    return env


def oracle(source,env):
    def value(node):
        if isinstance(node,ast.Constant):return const(Q(str(node.value)))
        if isinstance(node,ast.Name):return env[node.id]
        if isinstance(node,ast.UnaryOp):
            a=value(node.operand);sign=-1 if isinstance(node.op,ast.USub) else 1
            return vscale(a,sign) if isinstance(a,tuple) else scale(a,sign)
        if isinstance(node,ast.Call):
            assert isinstance(node.func,ast.Name) and node.func.id=='dot' and len(node.args)==2
            return dot(value(node.args[0]),value(node.args[1]))
        assert isinstance(node,ast.BinOp)
        a,b=value(node.left),value(node.right)
        if isinstance(node.op,(ast.Add,ast.Sub)):
            sign=-1 if isinstance(node.op,ast.Sub) else 1
            return vadd(a,vscale(b,sign)) if isinstance(a,tuple) else add(a,scale(b,sign))
        if isinstance(node.op,ast.Mult):
            if isinstance(a,tuple):return tuple(mul(x,b) for x in a)
            if isinstance(b,tuple):return tuple(mul(a,x) for x in b)
            return mul(a,b)
        if isinstance(node.op,ast.Div):
            assert set(b)=={()};return vscale(a,1/b[()]) if isinstance(a,tuple) else scale(a,1/b[()])
        assert isinstance(node.op,ast.Pow) and set(b)=={()} and b[()].denominator==1 and b[()]>=0
        out=const(1)
        for _ in range(int(b[()])):out=mul(out,a)
        return out
    return value(ast.parse(source.replace('^','**'),mode='eval').body)


def independent_answers(mode,a,b):
    env=environment(mode);u,v,w=env['u'],env['v'],env['w'];A,B=vscale(u,a),vscale(v,b)
    zero={};zv=({},{});sumv=vadd(A,B);diff=vsub(A,B)
    if mode=='commutative':out={'left':dot(A,B),'right':dot(B,A),'difference':zero}
    elif mode=='distributive':out={'left':dot(sumv,w),'right':add(dot(A,w),dot(B,w)),'difference':zero}
    elif mode=='homogeneity':
        left=dot(tuple(mul(env['k'],x) for x in A),B)
        out={'left':left,'right':mul(env['k'],dot(A,B)),'difference':zero}
    elif mode=='positive':out={'square':dot(sumv,sumv)}
    elif mode=='midline':out={'first':vscale(A,Q(1,2)),'second':vscale(B,Q(1,2)),'edge':vscale(vsub(B,A),Q(1,2)),'base':vsub(B,A),'difference':zv}
    elif mode=='parallelogram':out={'first':sumv,'second':vsub(B,A),'midpointFirst':vscale(sumv,Q(1,2)),'midpointSecond':vadd(A,vscale(vsub(B,A),Q(1,2))),'difference':zv}
    elif mode=='rectangle':out={'orthogonality':dot(u,v),'first':sumv,'second':diff,'residual':add(dot(sumv,sumv),scale(dot(diff,diff),-1))}
    elif mode in ('rhombus','isosceles','thales'):
        first,second,factor=(sumv,diff,Q(1)) if mode=='rhombus' else (vscale(sumv,Q(1,2)),vsub(B,A),Q(-1,2)) if mode=='isosceles' else (diff,vscale(sumv,-1),Q(-1))
        premise=add(dot(A,A),scale(dot(B,B),-1));residual=dot(first,second)
        assert residual==scale(premise,factor)
        out={'first':first,'second':second,'residual':residual,'premise':premise,'witness':const(factor)}
    else:
        midpointA=vscale(sumv,Q(1,2));midpointB=vscale(B,Q(1,2));midpointC=vscale(A,Q(1,2))
        out={'midpointA':midpointA,'midpointB':midpointB,'midpointC':midpointC,'centroid':vscale(sumv,Q(1,3)),
             'onA':vscale(midpointA,Q(2,3)),'onB':vadd(A,vscale(vsub(midpointB,A),Q(2,3))),'onC':vadd(B,vscale(vsub(midpointC,B),Q(2,3)))}
        assert out['onA']==out['onB']==out['onC']==out['centroid']
    return env,out


class VectorCurriculum(unittest.TestCase):
    def test_all_1100_conditions_and_keys_with_independent_polynomial_coordinates(self):
        prompts=set();count=0
        for family in C.FAMILIES[C.TOPIC_ID]:
            for i in range(10):
                for j in range(10):
                    task=family(i,j);response=task['response'];g=response['given'];data=json.loads(task['answer'])
                    self.assertEqual((g['a'],g['b']),(i+1,j+1));self.assertEqual(g['mode'],family.__name__)
                    self.assertNotIn(task['ru'],prompts);prompts.add(task['ru'])
                    env,wanted=independent_answers(g['mode'],g['a'],g['b'])
                    for field in response['fields']:
                        if field['kind']=='expression':
                            actual=oracle(data[field['key']],env)
                            self.assertEqual(actual,wanted[field['key']],(family.__name__,i,j,field['key']))
                        else:self.assertIn(data[field['key']],{o['value'] for o in field['options']})
                    self.assertTrue(P.matches(task['answer'],response))
                    self.assertLessEqual(len(task['answer']),4096);self.assertLessEqual(len(response['fields']),12)
                    count+=1
        self.assertEqual(count,1100);self.assertEqual(len(prompts),1100)

    def test_every_certificate_step_is_necessary(self):
        for family in C.FAMILIES[C.TOPIC_ID]:
            task=family(6,3);data=json.loads(task['answer']);response=task['response']
            for field in response['fields']:
                key=field['key'];changed=dict(data)
                changed[key]=next(o['value'] for o in field['options'] if o['value']!=data[key]) if field['kind']=='choice' else '('+data[key]+')+'+('u' if field['valueType']=='vector' else '1')
                self.assertFalse(P.matches(json.dumps(changed),response),(family.__name__,key))

    def test_methodological_scope_and_full_property_types(self):
        statuses={r['code']:r['status'] for r in C.GOAL_EVIDENCE}
        self.assertEqual(statuses,{'9.1.3.4':'F','9.1.4.7':'P'})
        for family in (C.commutative,C.distributive,C.homogeneity,C.positive):
            task=family(0,0)
            self.assertTrue(all(f.get('coordinatesOnly') for f in task['response']['fields'] if f['kind']=='expression'))
        self.assertIn('p²+q²>0',C.rectangle(0,0)['ru'])
        for family in (C.rhombus,C.isosceles,C.thales):
            self.assertIn('неколлинеарны',family(0,0)['ru'])


if __name__=='__main__':unittest.main()
