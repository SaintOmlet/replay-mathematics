"""Public-angle and coordinate oracles, independent of the task's derivation."""
from decimal import Decimal,ROUND_HALF_UP
from fractions import Fraction as Q
import json
import math
import unittest
from backend import unit_circle_stage4 as bank,exact_radicals as E
from backend.grading import AnswerError,structured_matches

def approx(value):
    left,right=E.bounds(value,80);return float((left+right)/2)

class UnitCircleTests(unittest.TestCase):
    def test_all_400_points_functions_full_rotations_and_inverse_conditions(self):
        prompts=set();axes=set();quarters=set();undefined=set();directions=set()
        for family in bank.FAMILIES[bank.TOPIC_ID]:
            for i in range(10):
                for j in range(10):
                    task=family(i,j);a=json.loads(task['answer']);r=task['response'];g=r['given']
                    with self.subTest(family=family.__name__,i=i,j=j):
                        self.assertNotIn(task['ru'],prompts);prompts.add(task['ru'])
                        self.assertTrue(structured_matches(task['answer'],r,'target is not needed'))
                        self.assertLessEqual(len(task['answer']),512);self.assertLessEqual(len(r['fields']),12)
                        x,y=E.parse(a['xP']),E.parse(a['yP']);self.assertEqual(x*x+y*y,1)
                        expected={'sin':y,'cos':x,'tan':y/x if x else None,'cot':x/y if y else None}
                        for key,value in expected.items():
                            if value is None:self.assertEqual(a[key],'∅');undefined.add(key)
                            else:self.assertEqual(E.parse(a[key]),value)
                        if r['mode']=='angle':
                            q=Q(g['angle'])/(180 if g['unit']=='degrees' else 1);angle=math.pi*float(q)
                            self.assertAlmostEqual(approx(x),math.cos(angle),places=12);self.assertAlmostEqual(approx(y),math.sin(angle),places=12)
                            turns=Q(a['turns']);rem=Q(a['remainder']);self.assertEqual(turns.denominator,1);self.assertEqual(q,2*turns+rem)
                            self.assertTrue(-2<rem<2);self.assertTrue(rem==0 or (rem>0)==(q>0));directions.add(a['direction'])
                            self.assertEqual(a['direction'],'ccw' if q>0 else 'cw' if q<0 else 'zero')
                            if not y:loc='px' if x>0 else 'nx';axes.add(loc)
                            elif not x:loc='py' if y>0 else 'ny';axes.add(loc)
                            else:loc='Q'+str(1 if x>0 and y>0 else 2 if x<0 and y>0 else 3 if x<0 else 4);quarters.add(loc)
                            self.assertEqual(a['location'],loc)
                        else:
                            # Independent principal angle via acos, rather
                            # than production atan2. Axes handled exactly.
                            angle=math.degrees(math.acos(max(-1,min(1,approx(x)))))
                            if y<0:angle=360-angle
                            if not y:angle=0 if x>0 else 180
                            rounded=Q(Decimal(str(angle)).quantize(Decimal('.01'),rounding=ROUND_HALF_UP))
                            self.assertEqual(Q(a['principal']),rounded)
                            if angle%90:self.assertGreater(abs((angle*100)%1-.5),1e-7,'No ambiguous floating midpoint in generated angles')
                            for key,value in {'defSin':'y','defCos':'x','defTan':'y/x','defCot':'x/y'}.items():self.assertEqual(a[key],value)
                            if r['mode']=='point':self.assertEqual((x,y),tuple(map(E.parse,g['point'])))
                            else:
                                v=expected[g['function']]
                                if v is None:self.assertEqual(g['value'],'∅')
                                else:self.assertEqual(v*Q(g['factor']),E.parse(g['value']))
                        # Every graded field matters, including a single
                        # coordinate, an undefined function or a full turn.
                        for field in r['fields']:
                            key=field['key'];changed=dict(a)
                            if field['kind']=='choice':changed[key]=next(o['value'] for o in field['options'] if o['value']!=a[key])
                            else:changed[key]='0' if a[key]=='∅' else '('+a[key]+')+1'
                            self.assertFalse(bank.matches(json.dumps(changed),r),key)
        self.assertEqual(len(prompts),400);self.assertEqual(len(axes),4);self.assertEqual(len(quarters),4);self.assertEqual(undefined,{'tan','cot'});self.assertEqual(directions,{'cw','ccw','zero'})

    def test_equivalent_exact_inputs_and_zero_denominators(self):
        task=bank.directed_radians(5,0);a=json.loads(task['answer']);r=task['response']
        for key in ('xP','yP','sin','cos'):
            a[key]='('+a[key]+')*2/2'
        self.assertTrue(bank.matches(json.dumps(a),r))
        task=bank.task('point',{'point':['0','1']},'Источник');a=json.loads(task['answer']);self.assertEqual(a['tan'],'∅');self.assertEqual(a['cot'],'0')
        self.assertFalse(bank.matches(json.dumps({**a,'tan':'0'}),task['response']))

    def test_malformed_raw_duplicate_fields_code_and_extra_keys(self):
        task=bank.directed_degrees(1,2);a=json.loads(task['answer']);r=task['response']
        for raw in ('{}','[]',task['answer'][:-1],task['answer']+' '*513,'{"xP":"1","xP":"1"}',json.dumps({**a,'xP':'__import__(1)'}),json.dumps({**a,'extra':'1'})):
            with self.subTest(raw=raw[:40]),self.assertRaises(AnswerError):bank.matches(raw,r)

    def test_rounded_principal_stays_in_half_open_turn_at_positive_axis(self):
        # Rational parametrization with t=-1/100000; its angle is negative
        # with magnitude below .005 degrees, so the rounded direction is 0.
        denominator=10000000001
        for sign,expected in ((-1,0),(1,0)):
            x=Q(9999999999,denominator);y=Q(sign*200000,denominator)
            self.assertEqual(x*x+y*y,1)
            self.assertEqual(bank.degrees(E.rational(x),E.rational(y)),expected)
        for point,expected in (((1,0),0),((0,1),90),((-1,0),180),((0,-1),270)):
            self.assertEqual(bank.degrees(*map(E.rational,point)),expected)

if __name__=='__main__':unittest.main()
