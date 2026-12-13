import ast
import copy
import json
import unittest
from fractions import Fraction as Q

from backend import triangle_congruence_foundations_stage4 as M
from backend.grading import AnswerError


def coefficients(raw):
    """Independent formal arithmetic, with no production parser or evaluation."""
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


class CongruenceFoundations(unittest.TestCase):
    def assertIdentity(self,left,right='0'):
        self.assertEqual(coefficients(left),coefficients(right))

    def test_all_800_general_certificates_and_independent_sources(self):
        prompts=set()
        for mode in M.MODES:
            for i in range(10):
                for j in range(10):
                    p,q=i+1,j+1;task=M.make(i,j,mode);r=task['response'];v=json.loads(task['answer'])
                    self.assertTrue(M.matches(task['answer'],r),(mode,p,q));self.assertNotIn(task['ru'],prompts);prompts.add(task['ru'])
                    self.assertLessEqual(len(task['answer']),8192);self.assertLessEqual(max(map(len,v.values())),160)
                    if mode=='ssa_counterexample':
                        self.assertIdentity(v['reflectionX'],f'{2*p}*u-x');self.assertIdentity(v['reflectionY'],'y')
                        # Reflection fixes A=(pu,qv), swaps C=(0,0),D=(2pu,0).
                        self.assertIdentity(f'{2*p}*u-({p}*u)',f'{p}*u')
                        self.assertIdentity(v['firstBase'],'w');self.assertIdentity(v['secondBase'],f'w+{2*p}*u')
                        self.assertIdentity(v['baseDifference'],f"({v['secondBase']})-({v['firstBase']})")
                        self.assertIdentity(v['firstCross'],f'w*{q}*v');self.assertIdentity(v['secondCross'],f'(w+{2*p}*u)*{q}*v')
                        self.assertEqual(v['equalSides'],'reflection');self.assertEqual(v['equalAngles'],'same_ray');continue
                    a,b,c,d,e,f=[name+str(10*i+j) for name in 'ABCDEF']
                    self.assertEqual(v['correspondence'],f'{a}:{d},{b}:{e},{c}:{f}')
                    self.assertEqual(v['imageA'],f'T({d})={a}');self.assertEqual(v['imageB'],f'T({e})={b}');self.assertEqual(v['imageC'],f'T({f})={c}')
                    self.assertEqual(v['domain'],'noncollinear');self.assertEqual(v['alignment'],'ordered_same_halfplane');self.assertEqual(v['conclusion'],'isometry_definition')
                    if mode=='sas':
                        self.assertIdentity(v['base'],f'{p}*x');self.assertIdentity(v['radialDistance'],f'{q}*y');self.assertIdentity(v['includedAngle'],f'{p}*u')
                        self.assertEqual(v['rayA'],f'ray({a},T({f}))=ray({a},{c})');self.assertEqual(v['uniqueness'],'ray_distance')
                    elif mode=='asa':
                        self.assertIdentity(v['base'],f'{p}*x');self.assertIdentity(v['angleA'],f'{p}*u');self.assertIdentity(v['angleB'],f'{q}*v')
                        self.assertEqual(v['rayA'],f'ray({a},T({f}))=ray({a},{c})');self.assertEqual(v['rayB'],f'ray({b},T({f}))=ray({b},{c})');self.assertEqual(v['uniqueness'],'two_rays')
                    elif mode=='sss':
                        self.assertIdentity(v['base'],f'{p}*x');self.assertIdentity(v['sideA'],f'{q}*y');self.assertIdentity(v['sideB'],'w')
                        self.assertIdentity('2*('+v['halfAngle']+')','t');self.assertIdentity(v['bisectorSide'],'d');self.assertIdentity(v['equalRadii'],'l')
                        self.assertIdentity(v['midpointBalance'],'2*h-k');self.assertIdentity(v['adjacentBalance'],'2*z-180')
                        self.assertIdentity(v['perpendicularBalance'],f"({v['adjacentWeight']})*({v['adjacentBalance']})")
                        self.assertEqual(v['lemma'],'bisector_sas');self.assertEqual(v['uniqueness'],'bisector_separation')
                    elif mode=='hl':
                        self.assertIdentity(v['rightAngle'],'90');self.assertIdentity(v['leg'],f'{p}*x');self.assertIdentity(v['hypotenuse'],f'{q}*y')
                        self.assertIdentity(v['nearInterior'],f'90-{p}*u');self.assertIdentity(f"({v['nearInterior']})+({v['nearExterior']})",'180')
                        self.assertIdentity(v['nearExterior'],v['farAngle'])
                        self.assertIdentity(v['triangleResidual'],f"({v['nearExterior']})+({v['farAngle']})+{q}*v-180")
                        self.assertIdentity(v['triangleResidual'],f'{2*p}*u+{q}*v')
                        # Both coefficients are strictly positive for every p,q;
                        # u,v>0 is contradictory to this residual being zero.
                        self.assertTrue(all(coefficient>0 for coefficient in coefficients(v['triangleResidual']).values()))
                        self.assertEqual(v['isoscelesLemma'],'sas_swap');self.assertEqual(v['uniqueness'],'positive_angle_contradiction')
                    else:
                        self.assertIdentity(v['rightAngle'],'90');self.assertIdentity(v['givenAcute'],f'{p}*u');self.assertEqual(v['reduction'],'proved_asa')
                        self.assertIdentity(v['hypotenuse'] if mode=='ha' else v['leg'],f'{q}*y' if mode=='ha' else f'{p}*x')
                        if mode!='la_adjacent':
                            self.assertIdentity(v['otherAcute'],f'90-{p}*u');self.assertIdentity(v['derivedBalance'],f"({v['complementWeight']})*({v['complementBalance']})")
                            self.assertIdentity(v['derivedBalance'],f"w-({v['otherAcute']})")
        self.assertEqual(len(prompts),800)

    def test_each_of_112_fields_required_and_individually_validated(self):
        count=0
        for mode in M.MODES:
            task=M.make(3,7,mode);r=task['response'];v=json.loads(task['answer'])
            for f in r['fields']:
                count+=1;key=f['key'];bad=dict(v)
                if f['kind']=='choice':bad[key]=next(o['value'] for o in f['options'] if o['value']!=v[key])
                elif f['kind']=='expression':bad[key]='('+v[key]+')+1'
                elif f['kind']=='correspondence':bad[key]='A37:E37,B37:D37,C37:F37'
                else:bad[key]='congruent(A37,B37,C37,D37,E37,F37)'
                self.assertFalse(M.matches(json.dumps(bad),r),(mode,key));del bad[key]
                with self.assertRaises(AnswerError):M.matches(json.dumps(bad),r)
        self.assertEqual(count,112)

    def test_equivalent_polynomials_correspondence_orders_and_fact_whitespace(self):
        for mode in M.MODES:
            task=M.make(2,5,mode);r=task['response'];v=json.loads(task['answer'])
            for f in r['fields']:
                key=f['key']
                if f['kind']=='expression':v[key]='(('+v[key]+')*2)/2'
                elif f['kind']=='fact':v[key]=' '+v[key].replace('=',' = ')+' '
                elif f['kind']=='correspondence':v[key]=','.join(reversed(v[key].split(',')))
            self.assertTrue(M.matches(json.dumps(v),r),mode)
            if 'correspondence' in v:
                v['correspondence']=','.join(':'.join(reversed(pair.split(':'))) for pair in v['correspondence'].split(','))
                self.assertTrue(M.matches(json.dumps(v),r),mode)

    def test_every_wrong_geometric_primitive_or_target_shortcut_is_rejected(self):
        for mode in M.MODES:
            task=M.make(2,4,mode);r=task['response'];v=json.loads(task['answer'])
            for f in r['fields']:
                if f['kind']!='choice':continue
                for option in f['options']:
                    if option['value']==v[f['key']]:continue
                    bad=dict(v);bad[f['key']]=option['value'];self.assertFalse(M.matches(json.dumps(bad),r),(mode,f['key'],option['value']))
            with self.assertRaises(AnswerError):M.matches(json.dumps({'steps':[{'rule':'congruence_'+mode.upper(),'claim':'congruent(A,B,C,D,E,F)'}]}),r)
        # Changing only one side of the correspondence is never a free relabel.
        task=M.sas(2,4);v=json.loads(task['answer']);v['correspondence']='A24:E24,B24:D24,C24:F24';self.assertFalse(M.matches(json.dumps(v),task['response']))

    def test_domain_schema_complexity_and_numeric_probes_rejected(self):
        for mode in M.MODES:
            task=M.make(2,3,mode);r=task['response'];v=json.loads(task['answer']);f=next(f for f in r['fields'] if f['kind']=='expression');key=f['key'];letter=f['variables'][0]
            for expression in (letter+'/'+letter,letter+'^0',letter+'^(-1)','1/(1+'+letter+')',letter+'^5','2^200'):
                bad=dict(v);bad[key]=expression
                with self.assertRaises(AnswerError):M.matches(json.dumps(bad),r)
            for f in r['fields']:
                if f['kind']=='expression':v[f['key']]='0'
            self.assertFalse(M.matches(json.dumps(v),r))
            for key,value in [('p',True),('q',0),('mode','invalid'),('primitives',[])]:
                bad=copy.deepcopy(r);bad['given'][key]=value
                with self.assertRaises(AnswerError):M.matches(task['answer'],bad)
            bad=copy.deepcopy(r);bad['fields'].pop()
            with self.assertRaises(AnswerError):M.matches(task['answer'],bad)
        task=M.sas(2,3);r=task['response']
        for raw in ('[]','{}','null','broken',task['answer'][:-1]+',"domain":"noncollinear"}',' '*8193):
            with self.assertRaises(AnswerError):M.matches(raw,r)
        self.assertFalse(M.matches(None,r));self.assertEqual(M.describe('broken',r),'—')

    def test_complete_lesson_sections_and_no_pythagoras_primitive(self):
        for key in ('theory','examples','mistakes','checks'):self.assertGreaterEqual(len(M.BODY[key]),2,key)
        self.assertTrue(all(len(example['steps'])>=3 for example in M.BODY['examples']))
        self.assertNotIn('pythagoras',M.PRIMITIVES);self.assertFalse(any('congruence' in key or key in ('SAS','ASA','SSS','HL','HA','LA') for key in M.PRIMITIVES))


if __name__=='__main__':unittest.main()
