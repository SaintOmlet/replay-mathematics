"""Independent identities, tangent-based completion and acute-domain checks."""
from decimal import Decimal, ROUND_HALF_UP
from fractions import Fraction as Q
import json
import math
import unittest

from backend import exact_radicals as E
from backend import right_triangle_stage4 as bank
from backend.grading import AnswerError


def approximate(value):
    low,high=E.bounds(value,bits=48);return float((low+high)/2)
def round_to(value,places):return Q(Decimal(str(value)).quantize(Decimal(1).scaleb(-places),rounding=ROUND_HALF_UP))


class RightTriangleTests(unittest.TestCase):
    def test_all_500_variants_from_givens_and_independent_identities(self):
        count=0;known_functions=set();irrational=False;invalid_modes=set()
        for family in bank.FAMILIES[bank.TOPIC_ID]:
            prompts=set()
            for i in range(10):
                for j in range(10):
                    task=family(i,j);count+=1;prompts.add(task['ru']);spec=task['response'];given=spec['given'];raw=json.loads(task['answer']);mode=spec['mode']
                    self.assertTrue(bank.matches(task['answer'],spec));self.assertLessEqual(len(task['answer']),512);self.assertLessEqual(len(spec['fields']),12);self.assertGreaterEqual(len(task['solution']),3)
                    if mode=='functions':
                        q=E.parse(given['value']);known_functions.add(given['function']);valid=q>0 and (q<1 if given['function'] in ('sin','cos') else True)
                    elif mode=='exact':valid=E.parse(given['a'])>0 and E.parse(given['b'])>0 if given['type']=='legs' else 0<E.parse(given['value'])<E.parse(given['c'])
                    else:valid=0<Q(given['alpha'])<90 and Q(given['value'])>0
                    self.assertEqual(raw['possible'],'yes' if valid else 'no')
                    if not valid:
                        self.assertTrue(all(value=='∅' for key,value in raw.items() if key!='possible'));invalid_modes.add(mode);continue
                    value={key:E.parse(item) for key,item in raw.items() if key!='possible'};irrational|=any(not item.is_rational for item in value.values())
                    if mode in ('exact','functions'):
                        sine,cosine,tangent,cotangent=(value[key] for key in ('sin','cos','tg','ctg'))
                        self.assertEqual(sine*sine+cosine*cosine,1);self.assertEqual(tangent*cosine,sine);self.assertEqual(cotangent*sine,cosine);self.assertEqual(tangent*cotangent,1);self.assertTrue(0<sine<1 and 0<cosine<1)
                        if mode=='exact':
                            a,b,c=(value[key] for key in 'abc');self.assertEqual(a*a+b*b,c*c);self.assertEqual(a/c,sine);self.assertEqual(b/c,cosine)
                            if given['type']=='legs':self.assertEqual(a,E.parse(given['a']));self.assertEqual(b,E.parse(given['b']))
                            else:self.assertEqual(c,E.parse(given['c']));self.assertEqual(value[given['leg']],E.parse(given['value']))
                        else:self.assertEqual(value[given['function']],E.parse(given['value']))
                        # Inverse sine is independent of production atan2.
                        alpha=math.degrees(math.asin(approximate(sine)));beta=math.degrees(math.acos(approximate(sine)))
                        self.assertEqual(value['alpha'].as_fraction(),round_to(alpha,2));self.assertEqual(value['beta'].as_fraction(),round_to(beta,2));self.assertEqual(value['alpha']+value['beta'],90)
                    else:
                        alpha=float(Q(given['alpha']));length=float(Q(given['value']));tangent=math.tan(math.radians(alpha));cosine=1/math.sqrt(1+tangent*tangent);sine=tangent*cosine
                        if given['type']=='angle_hyp':c=length;b=c*cosine;a=b*tangent
                        elif given['leg']=='a':a=length;b=a/tangent;c=math.hypot(a,b)
                        else:b=length;a=b*tangent;c=math.hypot(a,b)
                        for key,expected in zip('abc',(a,b,c)):self.assertEqual(value[key].as_fraction(),round_to(expected,3))
                        for key,expected in [('sin',sine),('cos',cosine),('tg',tangent),('ctg',1/tangent)]:self.assertEqual(value[key].as_fraction(),round_to(expected,4))
                        self.assertEqual(value['alpha'].as_fraction(),round_to(alpha,2));self.assertEqual(value['beta'].as_fraction(),round_to(90-alpha,2))
            self.assertEqual(len(prompts),100)
        self.assertEqual(count,500);self.assertEqual(known_functions,{'sin','cos','tg','ctg'});self.assertEqual(invalid_modes,{'exact','approx','functions'});self.assertTrue(irrational)

    def test_every_side_angle_and_function_is_checked(self):
        for family in bank.FAMILIES[bank.TOPIC_ID]:
            task=family(1,2);target=json.loads(task['answer'])
            self.assertEqual(target['possible'],'yes')
            for key,value in target.items():
                wrong={**target,key:'no' if key=='possible' else '('+value+')+1/100000000000000000000'}
                self.assertFalse(bank.matches(json.dumps(wrong),task['response']),(family.__name__,key))

    def test_exact_irrational_function_recovery_and_forbidden_boundaries(self):
        response={'mode':'functions','given':{'function':'sin','value':'1/3'}};result=bank.calculate(response)
        self.assertEqual(result['cos'],E.parse('2*sqrt(2)/3'));self.assertEqual(result['tg'],E.parse('sqrt(2)/4'));self.assertEqual(result['ctg'],E.parse('2*sqrt(2)'))
        for name in ('sin','cos'):
            for q in ('-1','0','1','2'):
                result=bank.calculate({'mode':'functions','given':{'function':name,'value':q}});self.assertEqual(result['possible'],'no')
        for name in ('tg','ctg'):
            for q in ('-1','0'):self.assertEqual(bank.calculate({'mode':'functions','given':{'function':name,'value':q}})['possible'],'no')

    def test_malformed_and_extra_fields_cannot_pass(self):
        task=bank.legs(1,2);spec=task['response'];target=json.loads(task['answer'])
        for wrong in ({},[],{**target,'a':1},{**target,'extra':'1'},{**target,'a':''},{**target,'a':'sqrt(-1)'},{**target,'a':'1/0'},{**target,'a':'100001'}):
            with self.subTest(wrong=wrong),self.assertRaises(AnswerError):bank.matches(json.dumps(wrong),spec)
        for raw in ('broken','x'*513,'{"a":"1","a":"2"}', '['*240+'0'+']'*240):
            with self.assertRaises(AnswerError):bank.matches(raw,spec)
        self.assertFalse(bank.matches(None,spec));self.assertEqual(bank.describe('broken',spec),'—');self.assertIn('Угол α: 18.43°',bank.describe(task['answer'],spec))


if __name__=='__main__':unittest.main()
