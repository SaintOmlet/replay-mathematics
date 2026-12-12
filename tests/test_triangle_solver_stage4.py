import copy
import json
import math
import unittest
from collections import Counter
from decimal import Decimal, ROUND_HALF_UP
from fractions import Fraction as Q

from backend import triangle_solver_stage4 as M
from backend.grading import AnswerError


def angle(a,b,c):return math.degrees(math.acos(max(-1,min(1,(b*b+c*c-a*a)/(2*b*c)))))
def rounded(value,places):return Q(Decimal(str(value)).quantize(Decimal(10)**-places,rounding=ROUND_HALF_UP))
def oracle(given):
    mode=given['mode'];g={key:float(Q(value)) for key,value in given.items() if key!='mode'};rows=[]
    if min(g.values())<=0 or any(g[key]>=180 for key in ('A','B') if key in g):return []
    if mode=='SSS':
        a,b,c=(g[key] for key in ('a','b','c'))
        if min(a+b-c,a+c-b,b+c-a)<=0:return []
        rows=[(a,b,c,angle(a,b,c),angle(b,a,c),angle(c,a,b))]
    elif mode=='SAS':
        b,c,A=(g[key] for key in ('b','c','A'));a=math.sqrt(b*b+c*c-2*b*c*math.cos(math.radians(A)))
        rows=[(a,b,c,A,angle(b,a,c),angle(c,a,b))]
    elif mode=='ASA':
        a,A,B=(g[key] for key in ('a','A','B'));C=180-A-B
        if C<=0:return []
        rows=[(a,a*math.sin(math.radians(B))/math.sin(math.radians(A)),a*math.sin(math.radians(C))/math.sin(math.radians(A)),A,B,C)]
    else:
        a,b,A=(g[key] for key in ('a','b','A'));sine=b*math.sin(math.radians(A))/a
        if sine>1+1e-12:return []
        B=90 if abs(sine-1)<1e-12 else math.degrees(math.asin(sine))
        candidates=[B] if abs(B-90)<1e-10 else [B,180-B]
        for B in candidates:
            C=180-A-B
            if C<=1e-10:continue
            c=a*math.sin(math.radians(C))/math.sin(math.radians(A));rows.append((a,b,c,A,B,C))
    result=[]
    for a,b,c,A,B,C in rows:
        p=(a+b+c)/2;S=math.sqrt(p*(p-a)*(p-b)*(p-c));R=a/(2*math.sin(math.radians(A)));r=S/p
        result.append(dict(zip(M.KEYS,(a,b,c,A,B,C,S,R,r))))
    return sorted(result,key=lambda row:row['B'])


class TriangleSolverTests(unittest.TestCase):
    def test_all_seven_hundred_against_independent_arcsine_and_heron(self):
        prompts=set();counts=Counter();types=set()
        for family in M.FAMILIES[M.TOPIC_ID]:
            for i in range(10):
                for j in range(10):
                    task=family(i,j);response=task['response'];g=response['given'];expected=oracle(g)
                    self.assertEqual(task,family(i,j));self.assertNotIn(task['ru'],prompts);prompts.add(task['ru'])
                    self.assertNotIn('answer',json.dumps(response));self.assertTrue(M.matches(task['answer'],response))
                    answer=json.loads(task['answer']);self.assertEqual(answer['count'],str(len(expected)));counts[len(expected)]+=1
                    self.assertEqual(answer['method'],'cosine' if g['mode'] in ('SSS','SAS') else 'sine')
                    self.assertEqual(len(answer['solutions']),len(expected));self.assertGreaterEqual(len(task['solution']),4);self.assertLess(len(task['answer']),4096)
                    for actual,row in zip(answer['solutions'],expected):
                        for key,value in row.items():self.assertEqual(Q(actual[key]),rounded(value,2 if key in ('A','B','C') else 3),(family.__name__,i,j,key,value))
                        self.assertAlmostEqual(row['A']+row['B']+row['C'],180)
                        types.add('obtuse' if max(row[k] for k in ('A','B','C'))>90.00001 else 'acute')
        self.assertEqual(len(prompts),700);self.assertTrue(all(counts[count]>20 for count in (0,1,2)));self.assertEqual(types,{'acute','obtuse'})

    def test_ssa_exact_boundaries_and_all_obtuse_rules(self):
        expected=(1,1,0,0,0,2,1,1,1,1)
        for i in range(10):
            for j,count in enumerate(expected):
                task=M.ssa_boundary(i,j);self.assertEqual(json.loads(task['answer'])['count'],str(count))
        for A in (90,120,135,150):
            for a,count in (('7',0),('8',0),('9',1)):
                response={'kind':'triangle_solver','given':{'mode':'SSA','a':a,'b':'8','A':str(A)},'precision':M.PRECISION}
                self.assertEqual(M.calculate(response)['count'],str(count))

    def test_complete_branches_not_one_numeric_surrogate(self):
        task=M.ssa_boundary(3,5);response=task['response'];answer=json.loads(task['answer']);self.assertEqual(answer['count'],'2')
        for index in (0,1):
            for key in M.KEYS:
                wrong=copy.deepcopy(answer);wrong['solutions'][index][key]=str(Q(wrong['solutions'][index][key])+Q(1,10**9))
                self.assertFalse(M.matches(json.dumps(wrong),response))
        wrong=copy.deepcopy(answer);wrong['solutions'].reverse();self.assertFalse(M.matches(json.dumps(wrong),response))
        wrong=copy.deepcopy(answer);wrong['solutions'].pop();wrong['count']='1';self.assertFalse(M.matches(json.dumps(wrong),response))
        wrong=copy.deepcopy(answer);wrong['method']='cosine';self.assertFalse(M.matches(json.dumps(wrong),response))
        # Decimal commas are accepted, without discarding the other fields.
        answer['solutions'][0]['a']=str(float(Q(answer['solutions'][0]['a']))).replace('.',',')
        self.assertTrue(M.matches(json.dumps(answer),response))

    def test_strict_size_shape_and_source_limits(self):
        task=M.sss(2,3);response=task['response'];answer=json.loads(task['answer'])
        bad=['null','[]','{}','x'*4097,'{"count":"0","count":"1","method":"cosine","solutions":[]}',json.dumps(dict(answer,extra='1'))]
        for value in ('nan',{},True,'',None):
            row=copy.deepcopy(answer);row['solutions'][0]['a']=value;bad.append(json.dumps(row))
        row=copy.deepcopy(answer);row['solutions'][0]['extra']='1';bad.append(json.dumps(row))
        row=copy.deepcopy(answer);row['solutions']*=3;bad.append(json.dumps(row))
        for raw in bad:
            with self.assertRaises(AnswerError):M.matches(raw,response)
        for g in ({'mode':'SSS','a':'10001','b':'4','c':'5'},{'mode':'SSA','a':'4','b':'5','A':'31'},{'mode':'SSS','a':'4','b':'5','c':'6','answer':'7'}):
            r=copy.deepcopy(response);r['given']=g
            with self.assertRaises(AnswerError):M.matches(task['answer'],r)
        self.assertFalse(M.matches(None,response));self.assertEqual(M.describe('bad',response),'—')


if __name__=='__main__':unittest.main()
