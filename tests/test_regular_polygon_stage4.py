"""Source-derived geometry and exact identities for all regular-polygon tasks."""
from collections import Counter
from decimal import Decimal,ROUND_HALF_UP
from fractions import Fraction as Q
import json
import math
import re
import unittest

from backend import exact_radicals as E
from backend import octagon_exact as O
from backend import regular_polygon_stage4 as bank
from backend.grading import AnswerError


def approximate(value):
    if isinstance(value,O.Value):return approximate(value.a)+approximate(value.b)*math.sqrt(2+math.sqrt(2))
    return sum(float(coefficient)*math.sqrt(math.prod(basis)) for basis,coefficient in value.terms)


def round_half_up(number,places):
    return Q(Decimal(str(number)).quantize(Decimal(1).scaleb(-places),rounding=ROUND_HALF_UP))


def numeric_geometry(sides,kind,value):
    """Recover scale using unit-circle chord/triangle geometry, not bank helpers."""
    theta=2*math.pi/sides
    unit_a=math.hypot(math.cos(theta)-1,math.sin(theta))
    unit_r=math.hypot((1+math.cos(theta))/2,math.sin(theta)/2)
    unit_area=sides*math.sin(theta)/2
    if kind=='a':radius=value/unit_a
    elif kind=='P':radius=value/(sides*unit_a)
    elif kind=='R':radius=value
    elif kind=='r':radius=value/unit_r
    else:radius=math.sqrt(value/unit_area)
    vertices=[(radius*math.cos(k*theta),radius*math.sin(k*theta)) for k in range(sides)]
    edges=[math.dist(vertices[k],vertices[(k+1)%sides]) for k in range(sides)]
    area=abs(sum(vertices[k][0]*vertices[(k+1)%sides][1]-vertices[k][1]*vertices[(k+1)%sides][0] for k in range(sides)))/2
    r=math.hypot((vertices[0][0]+vertices[1][0])/2,(vertices[0][1]+vertices[1][1])/2)
    return dict(a=edges[0],P=sum(edges),S=area,R=radius,r=r,central=360/sides,interior=180-360/sides)


def custom(sides,mode,kind,value):
    return {'kind':'regular_polygon','n':sides,'mode':mode,'given':{'element':kind,'value':value},
            'precision':{'metrics':3,'angles':2},'fields':bank.fields(mode)}


class RegularPolygonStage4Tests(unittest.TestCase):
    def test_all_500_tasks_are_unique_gradable_and_have_no_target_in_public_spec(self):
        prompts=set();counts=Counter();maximum=0
        for family in bank.FAMILIES[bank.TOPIC_ID]:
            for i in range(10):
                for j in range(10):
                    task=family(i,j);self.assertEqual(task,family(i,j));maximum=max(maximum,len(task['answer']))
                    self.assertNotIn('Вариант №',task['ru'])
                    self.assertNotIn(' '.join(task['ru'].split()),prompts);prompts.add(' '.join(task['ru'].split()))
                    json.dumps(task,allow_nan=False)
                    self.assertTrue(bank.matches(task['answer'],task['response']))
                    self.assertEqual(len(task['hints']),2);self.assertGreaterEqual(len(task['solution']),3)
                    self.assertEqual(set(task['response']['given']),{'element','value'})
                    for secret in ('answer','target','solution','correct'):
                        self.assertNotIn(secret,task['response'])
                    if json.loads(task['answer'])['possible']=='yes':counts[(task['response']['n'],task['response']['mode'])]+=1
        self.assertEqual(len(prompts),500);self.assertLessEqual(maximum,512)
        for sides in (3,4,6,8):self.assertGreater(counts[(sides,'exact')],0)
        self.assertGreater(sum(v for (sides,mode),v in counts.items() if mode=='approx'),0)
        self.assertEqual(len(bank.TOPICS[0]['lesson']['examples']),4)

    def test_source_conditions_determine_every_metric_independently(self):
        for family in bank.FAMILIES[bank.TOPIC_ID]:
            for i in range(10):
                for j in range(10):
                    task=family(i,j);spec=task['response'];values=bank.parse(task['answer'],spec)
                    given=E.parse(spec['given']['value']);sides=spec['n']
                    valid=type(sides)is int and 3<=sides<=360 and given>0
                    if not valid:
                        self.assertEqual(values['possible'],'no')
                        self.assertTrue(all(values[key] is None for key in bank.NUMBERS))
                        self.assertEqual(values['areaFormula'],values['radiusFormula']);self.assertEqual(values['areaFormula'],'none')
                        continue
                    self.assertEqual(values['possible'],'yes')
                    self.assertEqual(values['areaFormula'],'Pr/2');self.assertEqual(values['radiusFormula'],'r/cos')
                    expected=numeric_geometry(sides,spec['given']['element'],approximate(given))
                    if spec['mode']=='approx':
                        for key,value in expected.items():
                            places=2 if key in ('central','interior') else 3
                            self.assertEqual(values[key],E.rational(round_half_up(value,places)),(family.__name__,i,j,key))
                    else:
                        for key,value in expected.items():self.assertAlmostEqual(approximate(values[key]),value,delta=max(1,abs(value))*1e-10)
                        a,P,S,R,r=(values[key] for key in ('a','P','S','R','r'))
                        self.assertEqual(values[spec['given']['element']],given)
                        self.assertEqual(P,sides*a);self.assertEqual(S,P*r/2)
                        self.assertEqual(values['central'],E.rational(Q(360,sides)))
                        self.assertEqual(values['central']+values['interior'],180)
                        if sides==3:self.assertEqual(R,2*r);self.assertEqual(a*a,12*r*r)
                        elif sides==4:self.assertEqual(R*R,2*r*r);self.assertEqual(a,2*r)
                        elif sides==6:self.assertEqual(R,a);self.assertEqual(3*R*R,4*r*r)
                        else:self.assertEqual(a,2*r*E.parse('sqrt(2)-1'));self.assertEqual(R*R,r*r*E.parse('4-2sqrt(2)'))

    def test_exact_octagon_accepts_standard_nested_forms_and_rejects_rounded_substitutes(self):
        spec=custom(8,'exact','R','2')
        answer={'possible':'yes','a':'2sqrt(2-sqrt(2))','P':'16sqrt(2-sqrt(2))','S':'8sqrt(2)',
                'R':'2','r':'sqrt(2+sqrt(2))','central':'45','interior':'135','areaFormula':'Pr/2','radiusFormula':'r/cos'}
        self.assertTrue(bank.matches(json.dumps(answer),spec))
        self.assertFalse(bank.matches(json.dumps(dict(answer,r='1.8477590650225735')),spec))
        self.assertFalse(bank.matches(json.dumps(dict(answer,r='2')),spec))
        for key in ('a','P','S','R','r','central','interior'):
            wrong=dict(answer);wrong[key]='('+wrong[key]+')+1/1000'
            self.assertFalse(bank.matches(json.dumps(wrong),spec),key)
        self.assertFalse(bank.matches(json.dumps(dict(answer,areaFormula='PR/2')),spec))

    def test_general_mode_is_explicitly_rounded_and_not_checked_from_rounded_intermediates(self):
        spec=custom(5,'approx','r','3');values=bank.calculate(spec)
        self.assertEqual(values['a'],E.rational(Q(4359,1000)))
        self.assertEqual(values['P'],E.rational(Q(21796,1000)))
        self.assertEqual(values['S'],E.rational(Q(32694,1000)))
        self.assertEqual(values['R'],E.rational(Q(3708,1000)))
        self.assertEqual(values['central'],72);self.assertEqual(values['interior'],108)
        # The common textbook identity uses true P, not the already rounded P.
        spec=custom(7,'approx','a','1/3');true=bank.calculate(spec)
        values={k:'∅' if v is None else v if isinstance(v,str) else bank.format_value(v) for k,v in true.items()}
        self.assertTrue(bank.matches(json.dumps(values),spec))
        self.assertEqual(values['a'],'333/1000')

    def test_impossible_and_malformed_cases_fail_without_partial_credit(self):
        for sides,value in ((2,'1'),(2.5,'1'),(361,'1'),(3,'0'),(8,'-1')):
            spec=custom(sides,'approx','a',value);expected=bank.calculate(spec)
            self.assertEqual(expected['possible'],'no')
            answer={key:'∅' if v is None else v for key,v in expected.items()}
            self.assertTrue(bank.matches(json.dumps(answer),spec))
            self.assertFalse(bank.matches(json.dumps(dict(answer,a='0')),spec))
        spec=custom(4,'exact','a','2')
        for raw in ('{}','[]','null','{"possible":"yes","possible":"no"}','x'*513):
            with self.subTest(raw=raw[:30]),self.assertRaises(AnswerError):bank.matches(raw,spec)
        self.assertFalse(bank.matches(None,spec));self.assertEqual(bank.describe(None,spec),'—')
        with self.assertRaises(AnswerError):bank.calculate(custom(5,'exact','a','1'))
        malformed=custom(4,'exact','a','1');malformed['precision']['metrics']=1
        with self.assertRaises(AnswerError):bank.calculate(malformed)


if __name__=='__main__':unittest.main()
