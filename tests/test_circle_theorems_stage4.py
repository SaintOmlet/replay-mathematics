import ast
import copy
import json
import unittest
from fractions import Fraction as Q

from backend import circle_theorems_stage4 as M
from backend.grading import AnswerError


def coefficients(raw):
    """Independent exact AST polynomial ring; no numerical proof probes."""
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
            value=visit(n.operand)
            return {k:-v for k,v in value.items()} if isinstance(n.op,ast.USub) else value
        if isinstance(n,ast.BinOp):
            a,b=visit(n.left),visit(n.right)
            if isinstance(n.op,ast.Add):return add(a,b)
            if isinstance(n.op,ast.Sub):return add(a,{k:-v for k,v in b.items()})
            if isinstance(n.op,ast.Mult):return mul(a,b)
            if isinstance(n.op,ast.Div):
                assert set(b)=={()};return {k:v/b[()] for k,v in a.items()}
            if isinstance(n.op,ast.Pow):
                assert set(b)<= {()} and b.get((),0).denominator==1
                value={():Q(1)}
                for _ in range(int(b.get((),0))):value=mul(value,a)
                return value
        raise AssertionError(ast.dump(n))
    return visit(ast.parse(raw.replace('^','**'),mode='eval').body)


class CircleTheorems(unittest.TestCase):
    def assertIdentity(self,left,right='0'):
        self.assertEqual(coefficients(left),coefficients(right))

    def test_all_1100_certificates_and_independent_universal_identities(self):
        prompts=set()
        for family in M.FAMILIES[M.TOPIC_ID]:
            for i in range(10):
                for j in range(10):
                    task=family(i,j);r=task['response'];v=json.loads(task['answer']);p,q=i+1,j+1;mode=r['given']['mode']
                    self.assertTrue(M.matches(task['answer'],r),(mode,p,q))
                    self.assertNotIn(task['ru'],prompts);prompts.add(task['ru'])
                    self.assertLessEqual(len(task['answer']),8192);self.assertLessEqual(max(map(len,v.values())),160)
                    self.assertEqual(set(v),{f['key'] for f in r['fields']})
                    if mode.startswith('angle'):
                        alpha=f'{p}*u+{q}*v' if mode=='angle_diameter' else f'{p}*u';beta=f'{q}*v'
                        self.assertIdentity(v['triangleA'],f'2*({alpha})+w-180');self.assertIdentity(v['supplementA'],'w+x-180')
                        first=f"({v['triangleWeight']})*({v['triangleA']})+({v['supplementWeight']})*({v['supplementA']})"
                        self.assertIdentity(first,f'x-2*({alpha})')
                        if mode=='angle_diameter':combined=first
                        else:
                            self.assertIdentity(v['triangleC'],f'2*({beta})+z-180');self.assertIdentity(v['supplementC'],'z+y-180')
                            second=f"({v['triangleWeight']})*({v['triangleC']})+({v['supplementWeight']})*({v['supplementC']})"
                            self.assertIdentity(second,f'y-2*({beta})')
                            combined=f'({first})+({second})' if mode=='angle_inside' else f'({first})-({second})' if mode=='angle_outside_a' else f'({second})-({first})'
                        self.assertIdentity(v['conclusion'],combined);self.assertIdentity(v['conclusion'],f"({v['arc']})-2*({v['inscribed']})")
                        self.assertEqual(v['selectedArc'],'no_B');self.assertEqual(v['basis'],'radii_triangle_linear')
                    elif mode in ('chords','secants'):
                        self.assertIdentity(v['circle'],f'({p}*d+c*k)^2+(s*k)^2-({q}*r)^2')
                        self.assertIdentity(f"({v['circle']})-({v['normalized']})",f"({v['unitWitness']})*(c^2+s^2-1)")
                        factor=coefficients(v['factor']);self.assertEqual(factor.get(('k','k')),1);self.assertEqual(factor.get(('a','b')),1)
                        K=f'{p*p}*d^2-{q*q}*r^2'
                        self.assertIdentity(v['firstProduct'],f'a*b-({K})');self.assertIdentity(v['secondProduct'],f'e*f-({K})')
                        self.assertIdentity(v['signedConclusion'],f"({v['firstWeight']})*({v['firstProduct']})+({v['secondWeight']})*({v['secondProduct']})")
                        self.assertIdentity(v['lengthConclusion'],f"({v['lengthProduct1']})-({v['lengthProduct2']})")
                        self.assertEqual(v['order'],'inside' if mode=='chords' else 'outside');self.assertEqual(v['full'],'inside_parts' if mode=='chords' else 'outside_full')
                        self.assertIdentity(v['lengthProduct1'],'-a*b' if mode=='chords' else 'a*b')
                    elif mode=='cyclic_necessary':
                        self.assertIdentity(v['angleA'],f'2*x-{q}*v-w');self.assertIdentity(v['angleC'],f'2*y-z-{p}*u')
                        self.assertIdentity(v['arcs'],f'{p}*u+{q}*v+w+z-360')
                        self.assertIdentity(v['conclusion'],'+'.join(f"({v[w]})*({v[e]})" for w,e in [('weightA','angleA'),('weightC','angleC'),('weightArcs','arcs')]))
                        self.assertIdentity(v['conclusion'],'x+y-180')
                    elif mode=='cyclic_sufficient':
                        self.assertIdentity(v['dotB'],f'(-{q}*u)*({p}*a-{q}*u)+v^2');self.assertIdentity(v['crossB'],f'{p}*a*v')
                        self.assertIdentity(v['dotD'],f'(-x)*({p}*a-x)+y^2');self.assertIdentity(v['crossD'],f'{p}*a*y')
                        self.assertIdentity(f"({v['circleNumerator']})+({v['dotB']})")
                        self.assertIdentity(v['circleDenominator'],'v')
                        self.assertIdentity(v['angleBalance'],f"y*({v['dotB']})+v*({v['dotD']})")
                        self.assertIdentity(v['circleBalance'],f"v*(x^2+y^2-{p}*a*x)-y*({v['circleNumerator']})")
                        self.assertIdentity(v['circleBalance'],f"({v['witness']})*({v['angleBalance']})")
                        self.assertIdentity(v['radiusNumerator'],f"({p}*a*v)^2+({v['circleNumerator']})^2");self.assertIdentity(v['radiusDenominator'],'4*v^2')
                    elif mode=='tangent_necessary':
                        self.assertIdentity(v['firstSquare'],f'({p}*d)^2-({q}*r)^2');self.assertIdentity(v['secondSquare'],v['firstSquare'])
                        self.assertIdentity(v['difference'],f"({v['witness']})*(t-u)")
                        self.assertIdentity(v['conclusion'],f"({v['AB']})+({v['CD']})-({v['BC']})-({v['DA']})")
                    elif mode=='tangent_sufficient':
                        self.assertIdentity(v['footX'],f'{p}*x+r*a');self.assertIdentity(v['footY'],f'{q}*y+r*b')
                        self.assertIdentity(v['incidence'],f"a*({v['footX']})+b*({v['footY']})-c")
                        self.assertIdentity(v['incidence'],f"({v['unitWeight']})*({v['unit']})+({v['distanceWeight']})*({v['distance']})")
                        self.assertIdentity(v['radiusDifference'],f"(({v['footX']})-{p}*x)^2+(({v['footY']})-{q}*y)^2-r^2")
                        self.assertIdentity(v['radiusDifference'],f"({v['radiusWeight']})*({v['unit']})")
                        self.assertIdentity(v['perpendicular']);self.assertEqual(v['allSides'],'all_four')
                    else:self.check_contacts(r,v)
        self.assertEqual(len(prompts),1100)

    def check_contacts(self,r,v):
        """Independently use the four supplied vertices, not generator normals."""
        O=tuple(Q(v[k]) for k in ('ox','oy'));R=Q(v['radius']);self.assertGreater(R,0)
        vertices=[tuple(map(Q,P)) for P in r['diagram']['vertices']]
        for i,side in enumerate(('AB','BC','CD','DA')):
            A,B=vertices[i],vertices[(i+1)%4];H=tuple(Q(v[k+side]) for k in ('x','y'));edge=tuple(B[k]-A[k] for k in range(2));OH=tuple(H[k]-O[k] for k in range(2))
            self.assertEqual(sum(OH[k]*edge[k] for k in range(2)),0)
            self.assertEqual(sum(t*t for t in OH),R*R)
            self.assertEqual((H[0]-A[0])*edge[1]-(H[1]-A[1])*edge[0],0)
            t=sum((H[k]-A[k])*edge[k] for k in range(2))/sum(t*t for t in edge)
            self.assertTrue(0<t<1)
            self.assertGreater(edge[0]*(O[1]-A[1])-edge[1]*(O[0]-A[0]),0)

    def test_every_field_is_required_and_individually_validated(self):
        for family in M.FAMILIES[M.TOPIC_ID]:
            task=family(3,7);r=task['response'];sample=json.loads(task['answer'])
            for f in r['fields']:
                value=dict(sample);key=f['key']
                value[key]=next(o['value'] for o in f['options'] if o['value']!=value[key]) if f['kind']=='choice' else str(Q(value[key])+1) if f['kind']=='number' else '('+value[key]+')+1'
                self.assertFalse(M.matches(json.dumps(value),r),(family.__name__,key))
                del value[key]
                with self.assertRaises(AnswerError):M.matches(json.dumps(value),r)

    def test_equivalent_polynomials_and_exact_numeric_contacts(self):
        for family in M.FAMILIES[M.TOPIC_ID]:
            task=family(1,2);r=task['response'];v=json.loads(task['answer'])
            for f in r['fields']:
                key=f['key']
                if f['kind']=='expression':v[key]='(('+v[key]+')*2)/2'
                elif f['kind']=='number':v[key]=str(Q(v[key]).numerator*2)+'/'+str(Q(v[key]).denominator*2)
            self.assertTrue(M.matches(json.dumps(v),r))

    def test_arc_branch_sign_order_and_full_secant_cannot_be_substituted(self):
        for mode in ('angle_diameter','angle_inside','angle_outside_a','angle_outside_c'):
            task=M.task(1,2,mode);v=json.loads(task['answer'])
            for branch in ('contains_B','minor_always'):
                v['selectedArc']=branch;self.assertFalse(M.matches(json.dumps(v),task['response']))
        for mode in ('chords','secants'):
            task=M.task(1,2,mode)
            for key,value in [('lengthProduct1','a*(b-a)'),('lengthProduct2','e*(f-e)'),('order','outside' if mode=='chords' else 'inside'),('factorReason','power_target')]:
                v=json.loads(task['answer']);v[key]=value;self.assertFalse(M.matches(json.dumps(v),task['response']))

    def test_all_four_contacts_are_actual_segments_and_no_tolerance(self):
        task=M.contacts(2,7);r=task['response'];original=json.loads(task['answer'])
        for side in ('AB','BC','CD','DA'):
            v=dict(original);v['x'+side]=str(Q(v['x'+side])+Q(1,100000));self.assertFalse(M.matches(json.dumps(v),r))
            for vertex in r['diagram']['vertices']:
                v=dict(original);v['x'+side],v['y'+side]=vertex;self.assertFalse(M.matches(json.dumps(v),r))
        for key,value in [('radius','0'),('radius','-1'),('contacts','extensions'),('contacts','three')]:
            v=dict(original);v[key]=value;self.assertFalse(M.matches(json.dumps(v),r))

    def test_structural_errors_hidden_division_and_numeric_only_proofs_rejected(self):
        for family in M.FAMILIES[M.TOPIC_ID][:-1]:
            task=family(2,3);r=task['response'];v=json.loads(task['answer']);f=next(f for f in r['fields'] if f['kind']=='expression');key=f['key'];letter=f['variables'][0]
            for expression in (letter+'/'+letter,letter+'^0',letter+'^(-1)','1/(1+'+letter+')',letter+'^5','2^200'):
                bad=dict(v);bad[key]=expression
                with self.assertRaises(AnswerError):M.matches(json.dumps(bad),r)
            for f in r['fields']:
                if f['kind']=='expression':v[f['key']]='0'
            self.assertFalse(M.matches(json.dumps(v),r))
        task=M.angle_inside(2,3);r=task['response']
        for raw in ('[]','{}','null','bad json',task['answer'][:-1]+',"triangleA":"0"}', ' '*8193):
            with self.assertRaises(AnswerError):M.matches(raw,r)
        for change in ('mode','p','q','fields','kind'):
            bad=copy.deepcopy(r)
            if change=='fields':bad['fields'].pop()
            elif change=='kind':bad['kind']='other'
            else:bad['given'][change]=True
            with self.assertRaises(AnswerError):M.matches(task['answer'],bad)
        self.assertFalse(M.matches(None,r));self.assertEqual(M.describe('bad json',r),'—')


if __name__=='__main__':unittest.main()
