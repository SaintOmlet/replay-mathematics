import ast
import copy
import json
import math
import unittest
from fractions import Fraction as Q

from backend import regular_polygon_proof_stage4 as M
from backend.grading import AnswerError


def coefficients(raw):
    """Independent formal polynomial arithmetic; no production expression code."""
    def add(a,b):
        out=dict(a)
        for k,v in b.items():out[k]=out.get(k,Q(0))+v
        return {k:v for k,v in out.items() if v}
    def mul(a,b):
        out={}
        for k,v in a.items():
            for l,w in b.items():
                key=tuple(sorted(k+l));out[key]=out.get(key,Q(0))+v*w
        return {k:v for k,v in out.items() if v}
    def visit(n):
        if isinstance(n,ast.Constant) and type(n.value) is int:return {():Q(n.value)} if n.value else {}
        if isinstance(n,ast.Name):return {(n.id,):Q(1)}
        if isinstance(n,ast.UnaryOp):
            a=visit(n.operand);return {k:-v for k,v in a.items()} if isinstance(n.op,ast.USub) else a
        if isinstance(n,ast.BinOp):
            a,b=visit(n.left),visit(n.right)
            if isinstance(n.op,ast.Add):return add(a,b)
            if isinstance(n.op,ast.Sub):return add(a,{k:-v for k,v in b.items()})
            if isinstance(n.op,ast.Mult):return mul(a,b)
            if isinstance(n.op,ast.Div):
                assert set(b)=={()};return {k:v/b[()] for k,v in a.items()}
            if isinstance(n.op,ast.Pow):
                assert set(b)<={()} and b.get((),0).denominator==1
                out={():Q(1)}
                for _ in range(int(b.get((),0))):out=mul(out,a)
                return out
        raise AssertionError(ast.dump(n))
    return visit(ast.parse(raw.replace('^','**'),mode='eval').body)


def evaluate(raw,env):
    # Preserve authored factorization for floating-point supplemental diagrams;
    # expanding (1-c)^2 near c=1 would introduce catastrophic cancellation.
    def visit(n):
        if isinstance(n,ast.Constant):return n.value
        if isinstance(n,ast.Name):return env[n.id]
        if isinstance(n,ast.UnaryOp):return -visit(n.operand) if isinstance(n.op,ast.USub) else visit(n.operand)
        if isinstance(n,ast.BinOp):
            a,b=visit(n.left),visit(n.right)
            if isinstance(n.op,ast.Add):return a+b
            if isinstance(n.op,ast.Sub):return a-b
            if isinstance(n.op,ast.Mult):return a*b
            if isinstance(n.op,ast.Div):return a/b
            if isinstance(n.op,ast.Pow):return a**b
        raise AssertionError(ast.dump(n))
    return visit(ast.parse(raw.replace('^','**'),mode='eval').body)


class RegularPolygonProof(unittest.TestCase):
    def assertIdentity(self,left,right='0'):
        self.assertEqual(coefficients(left),coefficients(right))

    def test_lesson_has_complete_sections_and_two_worked_examples(self):
        for key in ('theory','examples','mistakes','checks'):self.assertGreaterEqual(len(M.BODY[key]),2,key)
        self.assertTrue(all(len(example['steps'])>=3 for example in M.BODY['examples']))

    def test_100_full_certificates_with_independent_universal_oracle(self):
        prompts=set()
        for i in range(10):
            for j in range(10):
                task=M.whole_system(i,j);r=task['response'];v=json.loads(task['answer']);p,q=i+1,j+1
                self.assertTrue(M.matches(task['answer'],r));self.assertNotIn(task['ru'],prompts);prompts.add(task['ru'])
                self.assertEqual(len(r['fields']),44);self.assertLessEqual(len(task['answer']),8192);self.assertLessEqual(max(map(len,v.values())),160)
                self.assertEqual(r['given']['domain'],'integer_n_ge3')
                self.assertIdentity(v['interiorBalance'],'n*z-180*(n-2)');self.assertIdentity(v['adjacentBalance'],'t+z-180')
                self.assertIdentity(v['turnBalance'],f"({v['interiorWeight']})*({v['interiorBalance']})+({v['adjacentWeight']})*({v['adjacentBalance']})")
                self.assertIdentity(v['turnBalance'],'n*t-360')
                D=v['denominator'];X=v['centerX'];Y=v['centerY'];tx=v['translationX'];ty=v['translationY']
                self.assertIdentity(tx,f'{q}*b*(1-c)+{p}*a');self.assertIdentity(ty,f'-{q}*b*s')
                self.assertIdentity(v['fixedX'],f'(1-c)*({X})+s*({Y})-({D})*({tx})')
                self.assertIdentity(v['fixedY'],f'-s*({X})+(1-c)*({Y})-({D})*({ty})')
                self.assertIdentity(v['fixedX'],f"({v['fixedXWeight']})*(c^2+s^2-1)");self.assertIdentity(v['fixedY'])
                self.assertIdentity('(1-c)^2+s^2-('+D+')','c^2+s^2-1')
                self.assertIdentity(v['nextEdgeX'],'c*h-s*k');self.assertIdentity(v['nextEdgeY'],'s*h+c*k')
                self.assertIdentity(f'c*(x+h)-s*(y+k)+({tx})-(c*x-s*y+({tx}))-({v["nextEdgeX"]})')
                self.assertIdentity(f's*(x+h)+c*(y+k)+({ty})-(s*x+c*y+({ty}))-({v["nextEdgeY"]})')
                self.assertIdentity('(c*h-s*k)^2+(s*h+c*k)^2-h^2-k^2',f"({v['isometryWeight']})*(c^2+s^2-1)")
                self.assertIdentity(v['leftNumerator'],f'{p}*a*({Y})')
                self.assertIdentity(X,f'({D})*({q}*b+{p}*a/2)');self.assertIdentity(v['midpointX'],f'{q}*b+{p}*a/2');self.assertIdentity(v['midpointY'])
                self.assertIdentity(v['radiusNumerator'],f'(({X})-({D})*{q}*b)^2+({Y})^2')
                self.assertIdentity(v['radiusDenominator'],f'({D})^2');self.assertIdentity(v['apothemNumerator'],Y);self.assertIdentity(v['apothemDenominator'],D)
                self.assertIdentity(v['halfSide'],f'{p}*a/2')
                self.assertIdentity(v['radiusNumerator'],f"({v['apothemNumerator']})^2+({v['halfSide']})^2*({v['radiusDenominator']})")
                self.assertIdentity(v['perimeter'],f'{p}*n*a')
                self.assertIdentity(f"2*({v['areaNumerator']})*({v['apothemDenominator']})",f"({v['perimeter']})*({v['apothemNumerator']})*({v['areaDenominator']})")
                self.assertIdentity(v['angleDenominator'],'n');self.assertIdentity(v['centralNumerator'],'360')
                self.assertIdentity(v['interiorNumerator'],'180*(n-2)');self.assertIdentity(v['baseNumerator'],'90*(n-2)');self.assertIdentity(v['halfCentralNumerator'],'180')
                self.assertIdentity(f"({v['centralNumerator']})+2*({v['baseNumerator']})-180*({v['angleDenominator']})")
                self.assertIdentity(f"({v['interiorNumerator']})-2*({v['baseNumerator']})")
                self.assertIdentity(v['reflectionX'],f'{2*q}*b+{p}*a-x');self.assertIdentity(v['reflectionY'],'y')
                self.assertIdentity(f'{2*q}*b+{p}*a-({v["reflectionX"]})-x')
                self.assertIdentity(f'({D})*({2*q}*b+{p}*a)-2*({X})')
                self.assertIdentity(v['axisCount'],'n');self.assertIdentity(v['rotationCount'],'n')
        self.assertEqual(len(prompts),100)

    def test_supplemental_vertex_contact_and_reflection_geometry_many_n(self):
        # Supplemental sanity checks only; the preceding exact polynomial and
        # induction certificates carry the universal claim for arbitrary n.
        task=M.whole_system(6,3);v=json.loads(task['answer']);p,q=7,4;a,b=.75,-2.5
        for n in (3,4,5,6,7,8,17,101,1009):
            t=2*math.pi/n;c,s=math.cos(t),math.sin(t);env=dict(n=n,a=a,b=b,c=c,s=s)
            calc=lambda key:evaluate(v[key],env)
            O=(calc('centerX')/calc('denominator'),calc('centerY')/calc('denominator'))
            A=(q*b,0);vertices=[A]
            T=lambda P:(c*P[0]-s*P[1]+calc('translationX'),s*P[0]+c*P[1]+calc('translationY'))
            for _ in range(n-1):vertices.append(T(vertices[-1]))
            for k in range(2):self.assertAlmostEqual(T(vertices[-1])[k],A[k],delta=1e-6)
            R2=calc('radiusNumerator')/calc('radiusDenominator');r=calc('apothemNumerator')/calc('apothemDenominator')
            self.assertTrue(0<r<math.sqrt(R2));self.assertAlmostEqual(R2,r*r+(p*a/2)**2,delta=1e-6)
            for i,P in enumerate(vertices):
                B=vertices[(i+1)%n];edge=(B[0]-P[0],B[1]-P[1]);H=((P[0]+B[0])/2,(P[1]+B[1])/2)
                self.assertAlmostEqual(math.dist(O,P)**2,R2,delta=1e-5)
                self.assertGreater(edge[0]*(O[1]-P[1])-edge[1]*(O[0]-P[0]),0)
                self.assertAlmostEqual(math.dist(O,H),r,delta=1e-6)
                self.assertAlmostEqual((H[0]-O[0])*edge[0]+(H[1]-O[1])*edge[1],0,delta=1e-5)
                reflected=(2*q*b+p*a-P[0],P[1]);target=vertices[(1-i)%n]
                self.assertLess(math.dist(reflected,target),1e-6)

    def test_each_of_44_fields_is_required_and_cannot_be_forged(self):
        task=M.whole_system(3,7);r=task['response'];v=json.loads(task['answer'])
        for f in r['fields']:
            key=f['key'];bad=dict(v);bad[key]=next(o['value'] for o in f['options'] if o['value']!=v[key]) if f['kind']=='choice' else '('+v[key]+')+1'
            self.assertFalse(M.matches(json.dumps(bad),r),key);del bad[key]
            with self.assertRaises(AnswerError):M.matches(json.dumps(bad),r)

    def test_equivalent_exact_authoring_and_no_circular_choices(self):
        task=M.whole_system(2,5);r=task['response'];v=json.loads(task['answer'])
        for f in r['fields']:
            key=f['key']
            if f['kind']=='expression':v[key]='(('+v[key]+')*2)/2'
        self.assertTrue(M.matches(json.dumps(v),r))
        for f in r['fields']:
            if f['kind']=='choice':
                for option in f['options']:
                    if option['value']==v[f['key']]:continue
                    bad=dict(v);bad[f['key']]=option['value'];self.assertFalse(M.matches(json.dumps(bad),r),(f['key'],option['value']))

    def test_schema_domain_complexity_and_numeric_probes_rejected(self):
        task=M.whole_system(1,2);r=task['response'];v=json.loads(task['answer'])
        for expression in ('n/n','n^0','n^(-1)','1/(1+n)','n^5','2^200'):
            bad=dict(v);bad['angleDenominator']=expression
            with self.assertRaises(AnswerError):M.matches(json.dumps(bad),r)
        for f in r['fields']:
            if f['kind']=='expression':v[f['key']]='0'
        self.assertFalse(M.matches(json.dumps(v),r))
        for key,value in [('p',True),('q',0),('domain','integer_n_ge2')]:
            bad=copy.deepcopy(r);bad['given'][key]=value
            with self.assertRaises(AnswerError):M.matches(task['answer'],bad)
        bad=copy.deepcopy(r);bad['fields'].pop()
        with self.assertRaises(AnswerError):M.matches(task['answer'],bad)
        for raw in ('[]','{}','null','broken',task['answer'][:-1]+',"definition":"convex_equal"}',' '*8193):
            with self.assertRaises(AnswerError):M.matches(raw,r)
        self.assertFalse(M.matches(None,r));self.assertEqual(M.describe('broken',r),'—')


if __name__=='__main__':unittest.main()
