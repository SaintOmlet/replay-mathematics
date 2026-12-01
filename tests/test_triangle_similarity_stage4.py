"""Independent cosine-law completion and explicit SSA counterexamples."""
import itertools
import json
import math
import unittest

from backend import exact_radicals as E
from backend import triangle_similarity_stage4 as bank
from backend.grading import AnswerError
from backend.solution_sets import parse_roots


def approximate(raw):
    low,high=E.bounds(E.parse(raw),bits=48)
    return float((low+high)/2)


class TriangleSimilarityTests(unittest.TestCase):
    def test_all_400_conditions_with_independent_triangle_completion(self):
        count=0;rules=set();conclusions=set();multiple=False
        permutations=list(itertools.permutations(range(3)))
        for family in bank.FAMILIES[bank.TOPIC_ID]:
            prompts=set()
            for i in range(10):
                for j in range(10):
                    task=family(i,j);count+=1;prompts.add(task['ru']);spec=task['response'];answer=json.loads(task['answer']);sides=list(map(approximate,spec['firstSides']));angles=spec['firstAngles'];known_sides={int(k):approximate(value) for k,value in spec['knownSides'].items()};known_angles={int(k):value for k,value in spec['knownAngles'].items()}
                    self.assertTrue(bank.matches(task['answer'],spec));self.assertLessEqual(len(task['answer']),512);self.assertLessEqual(len(spec['fields']),12);self.assertEqual(sum(angles),180)
                    for k in range(3):
                        cosine=(sides[(k+1)%3]**2+sides[(k+2)%3]**2-sides[k]**2)/(2*sides[(k+1)%3]*sides[(k+2)%3]);self.assertAlmostEqual(cosine,math.cos(math.radians(angles[k])),places=10)
                    completed=None
                    if len(known_sides)==3:completed=[known_sides[k] for k in range(3)]
                    elif len(known_angles)>=2:
                        full_angles=dict(known_angles);missing=set(range(3))-set(full_angles)
                        if missing:full_angles[missing.pop()]=180-sum(full_angles.values())
                        reference=next(iter(known_sides));circum=known_sides[reference]/math.sin(math.radians(full_angles[reference]));completed=[circum*math.sin(math.radians(full_angles[k])) for k in range(3)]
                    elif len(known_sides)==2:
                        a,b=known_sides;included=3-a-b
                        if included in known_angles:
                            completed=[known_sides.get(k) for k in range(3)];completed[included]=math.sqrt(known_sides[a]**2+known_sides[b]**2-2*known_sides[a]*known_sides[b]*math.cos(math.radians(known_angles[included])))
                        elif 90 in known_angles.values():
                            right=next(k for k,value in known_angles.items() if value==90);other=next(k for k in known_sides if k!=right);missing=(set(range(3))-set(known_sides)).pop()
                            if right in known_sides:completed=[known_sides.get(k) for k in range(3)];completed[missing]=math.sqrt(known_sides[right]**2-known_sides[other]**2)
                    expected_maps={};
                    if completed:
                        self.assertGreater(min(completed),0);self.assertLess(max(completed),sum(completed)-max(completed))
                        for code,perm in enumerate(permutations,1):
                            ratios=[completed[perm[k]]/sides[k] for k in range(3)]
                            if max(ratios)-min(ratios)<1e-8:expected_maps[code]=ratios[0]
                    conclusion='unknown' if completed is None else 'yes' if expected_maps else 'no';self.assertEqual(answer['conclusion'],conclusion);conclusions.add(conclusion)
                    self.assertEqual({int(k) for k in parse_roots(answer['maps'])},set(expected_maps));multiple|=len(expected_maps)>1
                    if expected_maps:
                        k=next(iter(expected_maps.values()));self.assertAlmostEqual(approximate(answer['scale']),k,places=9)
                        for index,key in enumerate('def'):self.assertAlmostEqual(approximate(answer[key]),completed[index],places=9)
                        rules.add(answer['rule']);facts={int(k) for k in parse_roots(answer['facts'])};self.assertTrue(facts<=({k+1 for k in known_angles}|{k+4 for k in known_sides}))
                        angle_ids={fact-1 for fact in facts if fact<=3};side_ids={fact-4 for fact in facts if fact>=4};rule=answer['rule']
                        if rule=='AA':self.assertEqual((len(angle_ids),len(side_ids)),(2,0))
                        elif rule=='SAS':self.assertEqual((len(angle_ids),len(side_ids)),(1,2));self.assertEqual(next(iter(angle_ids)),3-sum(side_ids))
                        elif rule=='SSS':self.assertEqual((angle_ids,side_ids),(set(),{0,1,2}))
                        else:
                            right=next(index for index in angle_ids if known_angles[index]==90)
                            if rule=='right_acute':self.assertEqual((len(angle_ids),len(side_ids)),(2,0));self.assertTrue(any(0<known_angles[index]<90 for index in angle_ids))
                            elif rule=='right_legs':self.assertEqual(side_ids,set(range(3))-{right})
                            else:self.assertEqual(rule,'right_hyp_leg');self.assertEqual(len(side_ids),2);self.assertIn(right,side_ids)
                    else:
                        self.assertEqual(answer['scale'],'∅');self.assertEqual(answer['facts'],'∅');self.assertEqual(answer['rule'],'none')
                        for index,key in enumerate('def'):
                            if index in known_sides:self.assertAlmostEqual(approximate(answer[key]),known_sides[index])
                            else:self.assertEqual(answer[key],'∅')
            self.assertEqual(len(prompts),100)
        self.assertEqual(count,400);self.assertEqual(conclusions,{'yes','no','unknown'});self.assertEqual(rules,{'AA','SAS','SSS','right_acute','right_legs','right_hyp_leg'});self.assertTrue(multiple)

    def test_ssa_has_two_real_non_similar_witnesses(self):
        first=[1,math.sqrt(3),2];second=[1,math.sqrt(3),1]
        for sides in (first,second):
            cosine=(sides[1]**2+sides[2]**2-sides[0]**2)/(2*sides[1]*sides[2]);self.assertAlmostEqual(math.degrees(math.acos(cosine)),30)
        self.assertNotEqual(sorted(first),sorted(second))
        for i in range(10):
            for j in range(10):
                if (10*i+j)%2:
                    task=bank.sas(i,j);self.assertEqual(json.loads(task['answer'])['conclusion'],'unknown')

    def test_certificate_rules_and_every_restored_side_are_material(self):
        task=bank.sas(0,0);target=json.loads(task['answer'])
        for key,wrong_value in [('maps','∅'),('conclusion','unknown'),('rule','AA'),('facts','1;2'),('scale','1/100'),('d','1/100'),('e','1/100'),('f','1/100')]:
            self.assertFalse(bank.matches(json.dumps({**target,key:wrong_value}),task['response']),key)
        for i in range(10):
            task=bank.right(i,0);target=json.loads(task['answer'])
            if target['rule']=='right_acute':self.assertTrue(bank.matches(json.dumps({**target,'rule':'AA'}),task['response']))
            if target['rule']=='right_legs':self.assertTrue(bank.matches(json.dumps({**target,'rule':'SAS'}),task['response']))

    def test_malformed_certificates_and_unsupported_values_are_rejected(self):
        task=bank.aa(0,0);spec=task['response'];target=json.loads(task['answer'])
        for wrong in ({},[],{**target,'extra':'1'},{**target,'d':1},{**target,'d':''},{**target,'d':'-1'},{**target,'d':'sqrt(-1)'},{**target,'d':'10001'},{**target,'facts':'7'},{**target,'maps':'1;1'}):
            with self.subTest(wrong=wrong),self.assertRaises(AnswerError):bank.matches(json.dumps(wrong),spec)
        for raw in ('broken','x'*513,'{"facts":"1","facts":"2"}', '['*240+'0'+']'*240):
            with self.assertRaises(AnswerError):bank.matches(raw,spec)
        self.assertEqual(bank.describe('broken',spec),'—');self.assertFalse(bank.matches(None,spec));self.assertIn('стороны',bank.describe(task['answer'],spec))


if __name__=='__main__':unittest.main()
