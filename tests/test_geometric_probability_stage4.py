"""Independent lengths/areas derived from the public problem, including bounds."""
import json
import re
import unittest
from fractions import Fraction as Q
from backend import geometric_probability_stage4 as bank
from backend.function_answers import matches


class GeometricProbabilityTests(unittest.TestCase):
    def test_all_400_geometric_measures_from_public_text(self):
        prompts=set()
        for family in bank.FAMILIES[bank.TOPIC_ID]:
            for i in range(10):
                for j in range(10):
                    task=family(i,j);a=json.loads(task['answer']);p=task['ru'];prompts.add(p)
                    with self.subTest(family=family.__name__,i=i,j=j):
                        if family==bank.interval_union:
                            ranges=[tuple(map(Q,pair)) for pair in re.findall(r'\[([-\d]+);([-\d]+)\]',p)]
                            (left,right),(start,end),(start2,end2)=ranges
                            self.assertTrue(left<=start<=end<=right);self.assertTrue(left<=start2<=end2<=right)
                            total=right-left;favorable=end-start+end2-start2-max(Q(0),min(end,end2)-max(start,start2));measure='length'
                        elif family==bank.disk_annulus:
                            radius=Q(re.search(r'диске радиуса (\d+)',p)[1]);inner,outer=map(Q,re.search(r'радиусами ([\d/]+) и ([\d/]+)',p).groups())
                            self.assertTrue(0<=inner<outer<=radius)
                            total=radius**2;favorable=outer**2-inner**2;measure='area_pi'
                        elif family==bank.disk_sector:
                            radius=Q(re.search(r'диске радиуса (\d+)',p)[1]);angle=Q(re.search(r'угла (\d+)°',p)[1]);self.assertTrue(0<=angle<=360)
                            total=radius**2;favorable=radius**2*angle/360;measure='area_pi'
                        else:
                            base,height=map(Q,re.search(r'основанием (\d+) м и высотой (\d+)',p).groups());ratio=Q(re.search(r'равно ([\d/]+)',p)[1]);self.assertTrue(0<ratio<1)
                            total=base*height/2;small_base=base*ratio;small_height=height*ratio;favorable=total-small_base*small_height/2;measure='area'
                        self.assertEqual(Q(a['total']),total);self.assertEqual(Q(a['favorable']),favorable);self.assertEqual(Q(a['probability']),favorable/total)
                        self.assertTrue(0<=favorable<=total);self.assertEqual(a['measure'],measure);self.assertEqual(a['assumption'],'uniform')
                        self.assertTrue(matches(task['answer'],task['response'],task['answer']))
                        for key in ('total','favorable','probability'):
                            self.assertFalse(matches(json.dumps({**a,key:str(Q(a[key])+1)}),task['response'],task['answer']))
                        self.assertFalse(matches(json.dumps({**a,'assumption':'any'}),task['response'],task['answer']))
        self.assertEqual(len(prompts),400)


if __name__=='__main__':unittest.main()
