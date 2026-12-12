import copy
import json
import unittest
from fractions import Fraction as Q

from backend import triangle_centers_stage4 as M
from backend import exact_radicals as E
from backend.grading import AnswerError


def vector(a,b):return (b[0]-a[0],b[1]-a[1])
def scalar(a,b):return a[0]*b[0]+a[1]*b[1]
def determinant(a,b):return a[0]*b[1]-a[1]*b[0]
def squared(a,b):
    v=vector(a,b);return scalar(v,v)


class TriangleCenterTests(unittest.TestCase):
    def test_all_three_hundred_by_distances_and_angle_classification(self):
        prompts=set();positions=set();degenerate=0;isosceles=equilateral=0
        for family in M.FAMILIES[M.TOPIC_ID]:
            for i in range(10):
                for j in range(10):
                    task=family(i,j);r=task['response'];p={name:tuple(E.parse(value) for value in row) for name,row in r['source'].items()};a,b,c=(p[name] for name in 'ABC');answer=json.loads(task['answer'])
                    self.assertEqual(task,family(i,j));self.assertNotIn(task['ru'],prompts);prompts.add(task['ru']);self.assertTrue(M.matches(task['answer'],r));self.assertLess(len(task['answer']),512)
                    self.assertNotIn('answer',json.dumps(r));self.assertGreaterEqual(len(task['solution']),4)
                    det=determinant(vector(a,b),vector(a,c))
                    if det==0:
                        degenerate+=1;self.assertEqual(answer['possible'],'no');self.assertTrue(all(value=='∅' if key in M.LABELS else value=='none' for key,value in answer.items() if key!='possible'));continue
                    self.assertEqual(answer['possible'],'yes');squares=sorted((squared(a,b),squared(b,c),squared(c,a)));delta=squares[2]-squares[0]-squares[1];expected_position='inside' if delta<0 else 'on_side' if delta==0 else 'outside'
                    isosceles+=len(set(squares))==2;equilateral+=len(set(squares))==1
                    if 'R' in answer:
                        o=tuple(E.parse(answer[k]) for k in ('xO','yO'));R=E.parse(answer['R']);self.assertGreater(R,0)
                        for point in (a,b,c):self.assertEqual(squared(o,point),R*R)
                        self.assertEqual(answer['locationO'],expected_position);positions.add(expected_position)
                    if 'r' in answer:
                        center=tuple(E.parse(answer[k]) for k in ('xI','yI'));radius=E.parse(answer['r']);self.assertGreater(radius,0);self.assertEqual(answer['locationI'],'inside')
                        for start,end in ((a,b),(b,c),(c,a)):
                            edge=vector(start,end);offset=vector(start,center);denominator=scalar(edge,edge);t=scalar(edge,offset)/denominator
                            foot=tuple(start[k]+t*edge[k] for k in (0,1));self.assertGreater(t,0);self.assertLess(t,1);self.assertEqual(squared(center,foot),radius*radius)
                            orientation=determinant(edge,offset);self.assertGreater(orientation*det,0)
        self.assertEqual(len(prompts),300);self.assertEqual(positions,{'inside','on_side','outside'});self.assertEqual(degenerate,12);self.assertGreater(isosceles,20);self.assertGreater(equilateral,20)

    def test_excircle_not_accepted_even_with_equal_line_distances(self):
        response={'kind':'triangle_centers','mode':'incircle','source':{'A':['0','0'],'B':['4','0'],'C':['0','3']},'fields':M.fields('incircle')}
        # Excenter opposite A = (6,6), radius 6. All three line distances equal.
        answer={'possible':'yes','xI':'6','yI':'6','r':'6','locationI':'outside'}
        self.assertFalse(M.matches(json.dumps(answer),response));answer['locationI']='inside';self.assertFalse(M.matches(json.dumps(answer),response))
        answer.update(xI='1',yI='1',r='1');self.assertTrue(M.matches(json.dumps(answer),response))
        answer['r']='-1';self.assertFalse(M.matches(json.dumps(answer),response))

    def test_each_authored_parameter_matters(self):
        task=M.both(3,4);r=task['response'];answer=json.loads(task['answer'])
        for key,value in answer.items():
            wrong=dict(answer)
            if key=='possible':wrong[key]='no'
            elif key.startswith('location'):wrong[key]='outside' if value!='outside' else 'inside'
            else:wrong[key]=E.format(E.parse(value)+Q(1,1000000))
            self.assertFalse(M.matches(json.dumps(wrong),r))
        # Two centers alone do not define the two circles.
        wrong=dict(answer);wrong.pop('R')
        with self.assertRaises(AnswerError):M.matches(json.dumps(wrong),r)

    def test_invalid_shapes_bounds_and_safe_describe(self):
        task=M.both(2,3);r=task['response'];answer=json.loads(task['answer'])
        bad=['{}','null','[]','x'*1025,'{"R":"1","R":"2"}',json.dumps(dict(answer,extra='1'))]
        for value in (True,None,{},[],'nan'):
            wrong=dict(answer);wrong['xO']=value;bad.append(json.dumps(wrong))
        for raw in bad:
            with self.assertRaises(AnswerError):M.matches(raw,r)
        for points in ({'A':['0','0'],'B':['1','1']},{'A':['0','0'],'B':['1000','0'],'C':['0','1']},{'A':[0,0],'B':['1','0'],'C':['0','1']}):
            broken=copy.deepcopy(r);broken['source']=points
            with self.assertRaises(AnswerError):M.matches(task['answer'],broken)
        self.assertFalse(M.matches(None,r));self.assertEqual(M.describe('bad',r),'—');self.assertIn('Положение',M.describe(task['answer'],r));self.assertNotIn('possible=',M.describe(task['answer'],r))


if __name__=='__main__':unittest.main()
