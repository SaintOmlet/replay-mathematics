"""Independent component and acos oracles, including all degenerate cases."""
from decimal import Decimal, ROUND_HALF_UP
from fractions import Fraction as Q
import json
import math
import unittest

from backend import vector_geometry_stage4 as bank
from backend.grading import AnswerError


def difference(a,b):return tuple(x-y for x,y in zip(a,b))
def plus(a,b):return tuple(x+y for x,y in zip(a,b))
def squared(u):return sum(value*value for value in u)
def product(u,v):return sum(x*y for x,y in zip(u,v))
def vector_kind(u):return 'zero' if all(value==0 for value in u) else 'unit' if squared(u)==1 else 'other'


class VectorGeometryTests(unittest.TestCase):
    def test_all_300_variants_against_public_vectors_and_independent_acos(self):
        count=0;angle_types=set();kinds=set();quadrants=set();nonaxis=0
        for family in bank.FAMILIES[bank.TOPIC_ID][:3]:
            prompts=set()
            for i in range(10):
                for j in range(10):
                    task=family(i,j);count+=1;prompts.add(task['ru']);spec=task['response'];answer=json.loads(task['answer']);p={name:tuple(map(Q,pair)) for name,pair in spec['source'].items()};u=difference(p['B'],p['A']);v=difference(p['D'],p['C']);norm_u=squared(u);norm_v=squared(v);dot=product(u,v)
                    self.assertTrue(bank.matches(task['answer'],spec));self.assertLessEqual(len(task['answer']),512);self.assertGreaterEqual(len(task['solution']),3);self.assertLessEqual(len(spec['fields']),12)
                    mode=spec['mode']
                    if mode in ('copy','angle'):
                        self.assertEqual((Q(answer['xQ']),Q(answer['yQ'])),plus(p['O'],u));self.assertEqual((Q(answer['xR']),Q(answer['yR'])),difference(p['O'],u) if mode=='copy' else plus(p['O'],v))
                    if mode=='copy':
                        self.assertEqual(answer['kind'],vector_kind(u));self.assertEqual(Q(answer['norm2']),norm_u);self.assertEqual(answer['direction'],'yes' if norm_u else 'no');kinds.add(answer['kind'])
                    elif mode=='relations':
                        determinant=u[0]*v[1]-u[1]*v[0];both=bool(norm_u and norm_v)
                        expected={'kindU':vector_kind(u),'kindV':vector_kind(v),'equal':'yes' if u==v else 'no','opposite':'yes' if u==tuple(-x for x in v) else 'no','collinear':'yes' if determinant==0 else 'no','codirectional':'yes' if both and determinant==0 and dot>0 else 'no','right':'yes' if both and dot==0 else 'no','normU':str(norm_u),'normV':str(norm_v)}
                        self.assertEqual(answer,expected)
                    else:
                        self.assertEqual(Q(answer['dot']),dot);self.assertEqual(Q(answer['normU']),norm_u);self.assertEqual(Q(answer['normV']),norm_v)
                        if not norm_u or not norm_v:
                            self.assertEqual(answer['angle'],'∅');self.assertEqual(answer['angleKind'],'undefined');self.assertEqual(answer['arc'],'undefined');angle_types.add('undefined');continue
                        theta=math.degrees(math.acos(max(-1,min(1,float(dot)/math.sqrt(float(norm_u*norm_v))))))
                        rounded=Q(Decimal(str(theta)).quantize(Decimal('.01'),rounding=ROUND_HALF_UP));self.assertEqual(Q(answer['angle']),rounded)
                        expected='zero' if theta<1e-7 else 'straight' if theta>180-1e-7 else 'right' if abs(theta-90)<1e-7 else 'acute' if theta<90 else 'obtuse'
                        self.assertEqual(answer['angleKind'],expected);angle_types.add(expected);self.assertEqual(answer['arc'],'minor')
                        if u[0] and u[1]:quadrants.add((u[0]>0,u[1]>0));nonaxis+=1
                        # No generated value sits close enough to a .005°
                        # boundary for the specified rounding to be ambiguous.
                        self.assertGreater(abs((theta*100)%1-.5),1e-7)
            self.assertEqual(len(prompts),100)
        self.assertEqual(count,300);self.assertEqual(angle_types,{'undefined','zero','acute','right','obtuse','straight'});self.assertEqual(kinds,{'zero','unit','other'});self.assertEqual(len(quadrants),4);self.assertGreater(nonaxis,60)

    def test_every_field_and_both_constructed_vectors_are_material(self):
        for family in bank.FAMILIES[bank.TOPIC_ID]:
            task=family(0,4);target=json.loads(task['answer'])
            for field in task['response']['fields']:
                key=field['key'];wrong=dict(target)
                wrong[key]=str(Q(target[key])+Q(1,100) if key=='angle' else Q(target[key])+Q(1,10**20)) if field['kind']=='number' else next(option['value'] for option in field['options'] if option['value']!=target[key])
                self.assertFalse(bank.matches(json.dumps(wrong),task['response']),(family.__name__,key))

    def test_zero_vector_is_its_own_opposite_but_has_no_angle(self):
        task=bank.pair_relations(0,7);value=json.loads(task['answer']);self.assertEqual(value['equal'],'yes');self.assertEqual(value['opposite'],'yes');self.assertEqual(value['codirectional'],'no');self.assertEqual(value['right'],'no')
        angle=bank.common_origin_angle(0,7);value=json.loads(angle['answer']);self.assertEqual(value['angle'],'∅');wrong={**value,'angle':'0','angleKind':'zero','arc':'minor'};self.assertFalse(bank.matches(json.dumps(wrong),angle['response']))
        copy=bank.copy_vector(0,7);value=json.loads(copy['answer']);self.assertEqual((value['xQ'],value['yQ']),(value['xR'],value['yR']))

    def test_malformed_and_out_of_bounds_answers_are_rejected(self):
        task=bank.copy_vector(0,0);spec=task['response'];target=json.loads(task['answer'])
        for wrong in ({},[],{**target,'xQ':1},{**target,'extra':'1'},{**target,'xQ':''},{**target,'xQ':'100001'},{**target,'xQ':'1/0'},{**target,'kind':'unknown'}):
            with self.subTest(wrong=wrong),self.assertRaises(AnswerError):bank.matches(json.dumps(wrong),spec)
        for raw in ('broken','x'*513,'{"xQ":"0","xQ":"1"}', '['*240+'0'+']'*240):
            with self.assertRaises(AnswerError):bank.matches(raw,spec)
        self.assertEqual(bank.describe('broken',spec),'—');self.assertFalse(bank.matches(None,spec));self.assertIn('конца',bank.describe(task['answer'],spec))


if __name__=='__main__':unittest.main()
