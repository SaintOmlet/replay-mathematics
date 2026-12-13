import copy
import json
import math
import unittest
from fractions import Fraction as Q

from backend import exact_radicals as E
from backend import triangle_circle_stage4 as M
from backend.grading import AnswerError


def approximate(number):
    lo,hi=E.bounds(number,bits=80)
    return float((lo+hi)/2)


class TriangleCircleTests(unittest.TestCase):
    def test_all_six_hundred_from_public_geometry(self):
        prompts=set();types=set();invalid=0;irrational=0
        for family in M.FAMILIES[M.TOPIC_ID]:
            for i in range(10):
                for j in range(10):
                    task=family(i,j);response=task['response'];g=response['given'];mode=g['mode']
                    self.assertEqual(task,family(i,j));self.assertNotIn(task['ru'],prompts);prompts.add(task['ru'])
                    self.assertTrue(M.matches(task['answer'],response));self.assertLessEqual(len(task['answer']),512)
                    self.assertGreaterEqual(len(task['solution']),3)
                    self.assertNotIn('answer',json.dumps(response));values=json.loads(task['answer'])
                    def n(key):return E.parse(values[key])
                    if mode.startswith('tangential'):
                        P=E.parse(g['P']);S=E.parse(g['S']) if 'S' in g else P*E.parse(g['r'])/2
                        self.assertEqual(n('P'),P);self.assertEqual(n('S'),S);self.assertEqual(n('r')*P,2*S)
                        self.assertGreater(approximate(P)/(2*approximate(n('r'))),int(g['n'])*math.tan(math.pi/int(g['n'])))
                    elif mode=='inscribed':
                        R=Q(g['R']);angles=[int(g[k]) for k in ('A','B','C')]
                        sides=[2*float(R)*math.sin(math.radians(a)) for a in angles]
                        p=sum(sides)/2;S=sides[0]*sides[1]*math.sin(math.radians(angles[2]))/2
                        for key,expected in {'p':p,'S':S,'R':float(R),'r':S/p}.items():self.assertAlmostEqual(approximate(n(key)),expected,places=8)
                        self.assertEqual(n('R'),E.rational(R));self.assertEqual(n('r')*n('p'),n('S'))
                    else:
                        a,b,c=[Q(g[k]) for k in ('a','b','c')]
                        valid=min(a,b,c)>0 and a+b>c and b+c>a and c+a>b
                        if valid:
                            # Coordinates A=(0,0), B=(c,0), C=(x,y), from two distances.
                            x=(b*b+c*c-a*a)/(2*c);height_squared=b*b-x*x;area_squared=c*c*height_squared/4
                            if mode=='area':valid=E.parse(g['S'])>0 and E.parse(g['S'])**2==E.rational(area_squared)
                            if mode=='inradius':valid=E.parse(g['r'])>0 and (E.parse(g['r'])*E.rational((a+b+c)/2))**2==E.rational(area_squared)
                        self.assertEqual(values['possible'],'yes' if valid else 'no')
                        if not valid:
                            invalid+=1;self.assertTrue(all(values[k]=='∅' for k in ('p','S','R','r')));continue
                        self.assertEqual(n('S')**2,E.rational(area_squared));self.assertGreater(n('S'),0)
                        self.assertEqual(n('p'),E.rational((a+b+c)/2));self.assertEqual(n('S')*n('R')*4,E.rational(a*b*c));self.assertEqual(n('r')*n('p'),n('S'))
                        sides=sorted((a,b,c));delta=sides[2]**2-sides[0]**2-sides[1]**2;types.add('obtuse' if delta>0 else 'acute' if delta<0 else 'right')
                        irrational+=not n('S').is_rational
        self.assertEqual(len(prompts),600);self.assertTrue({'acute','obtuse'}<=types);self.assertGreater(invalid,10);self.assertGreater(irrational,150)

    def test_wrong_component_and_decimal_surrogate(self):
        for family in M.FAMILIES[M.TOPIC_ID]:
            task=family(3,4);r=task['response'];answer=json.loads(task['answer'])
            for key,value in answer.items():
                wrong=dict(answer)
                wrong[key]=('no' if value=='yes' else 'yes') if key=='possible' else '0' if value=='∅' else E.format(E.parse(value)+1)
                self.assertFalse(M.matches(json.dumps(wrong),r))
        task=M.sides(2,3);answer=json.loads(task['answer']);answer['S']=str(round(approximate(E.parse(answer['S'])),6))
        self.assertFalse(M.matches(json.dumps(answer),task['response']))

    def test_bounded_strict_schema(self):
        task=M.sides(1,2);r=task['response'];answer=json.loads(task['answer'])
        for bad in ('{}','[]','null','{"p":"1","p":"2"}',json.dumps(dict(answer,extra='1')),'x'*513):
            with self.assertRaises(AnswerError):M.matches(bad,r)
        for source in ({'mode':'SSS','a':'4','b':'5','c':'7','target':'2'},{'mode':'SSS','a':'1e999','b':'5','c':'7'},{'mode':'unknown'}):
            broken=copy.deepcopy(r);broken['given']=source
            with self.assertRaises(AnswerError):M.matches(task['answer'],broken)
        self.assertFalse(M.matches(None,r));self.assertEqual(M.describe('bad',r),'—')


if __name__=='__main__':unittest.main()
