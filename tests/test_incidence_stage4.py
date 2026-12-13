from fractions import Fraction as Q
import json
import unittest

from backend import incidence_stage4 as M
from backend.grading import AnswerError


def determinant(p,q,r):return (q[0]-p[0])*(r[1]-p[1])-(q[1]-p[1])*(r[0]-p[0])


class IncidenceTests(unittest.TestCase):
    def test_all_500_independent_incidence_order_and_intersections(self):
        seen=set();vertical=0
        for family in M.FAMILIES[M.TOPIC_ID]:
            for i in range(10):
                for j in range(10):
                    q=family(i,j);s=q['response'];v=json.loads(q['answer']);p={n:tuple(map(Q,xy)) for n,xy in s['source'].items()}
                    fingerprint=json.dumps(s,sort_keys=True);self.assertNotIn(fingerprint,seen);seen.add(fingerprint)
                    self.assertTrue(M.matches(q['answer'],s));self.assertLessEqual(len(q['answer']),512)
                    a,b=p['A'],p['B'];vertical+=a[0]==b[0]
                    def own(n):return tuple(None if v[axis+n]=='∅' else Q(v[axis+n]) for axis in ('x','y'))
                    if s['mode'] in ('line','intersection'):
                        co=[Q(v[k]) for k in ('a','b','c')]
                        for t in (a,b):self.assertEqual(co[0]*t[0]+co[1]*t[1]+co[2],0)
                    if s['mode']=='line':
                        self.assertEqual(determinant(a,b,own('P')),0);self.assertNotEqual(determinant(a,b,own('Q')),0)
                        self.assertEqual(v['belongs'],'on' if determinant(a,b,p['C'])==0 else 'off')
                    elif s['mode']=='intersection':
                        c,d=p['C'],p['D'];u=(b[0]-a[0],b[1]-a[1]);w=(d[0]-c[0],d[1]-c[1]);parallel=u[0]*w[1]==u[1]*w[0]
                        relation='coincident' if parallel and determinant(a,b,c)==0 else 'parallel' if parallel else 'intersect'
                        self.assertEqual(v['relation'],relation)
                        if relation=='intersect':self.assertEqual(determinant(a,b,own('X')),0);self.assertEqual(determinant(c,d,own('X')),0)
                        else:self.assertEqual(own('X'),(None,None))
                    elif s['mode']=='parallel':
                        co=[Q(v[k]) for k in ('a','b','c')];c=p['C'];d=own('D')
                        self.assertEqual(co[0]*c[0]+co[1]*c[1]+co[2],0);self.assertEqual(co[0]*d[0]+co[1]*d[1]+co[2],0)
                        self.assertEqual(determinant((0,0),(b[0]-a[0],b[1]-a[1]),(d[0]-c[0],d[1]-c[1])),0)
                        self.assertNotEqual(determinant(a,b,c),0)
                    elif s['mode']=='order':
                        axis=0 if a[0]!=b[0] else 1
                        ordered=sorted(('A','B','C'),key=lambda n:p[n][axis]);self.assertEqual(v['middle'],ordered[1])
                        self.assertEqual(determinant(a,b,own('M')),0);self.assertEqual(determinant(a,b,own('N')),0)
                        self.assertTrue(min(a[axis],b[axis])<own('M')[axis]<max(a[axis],b[axis]))
                        self.assertGreater((own('N')[axis]-a[axis])/(b[axis]-a[axis]),1)
                    else:
                        dp,dq=determinant(a,b,p['P']),determinant(a,b,p['Q'])
                        self.assertEqual(v['meets'],'yes' if dp*dq<0 else 'no')
                        self.assertGreater(determinant(a,b,own('R'))*dp,0);self.assertLess(determinant(a,b,own('S'))*dp,0)
                        if dp*dq<0:self.assertEqual(determinant(a,b,own('T')),0);self.assertEqual(determinant(p['P'],p['Q'],own('T')),0)
                        else:self.assertEqual(own('T'),(None,None))
        self.assertGreater(vertical,50)

    def test_other_valid_constructions_are_accepted_and_boundaries_rejected(self):
        for family in (M.construct_line,M.parallel):
            q=family(3,7);s=q['response'];v=json.loads(q['answer']);v.update({k:str(-7*Q(v[k])) for k in ('a','b','c')})
            a,b=map(lambda n:tuple(map(Q,s['source'][n])),('A','B'));delta=(b[0]-a[0],b[1]-a[1])
            name='P' if family==M.construct_line else 'D';origin=a if name=='P' else tuple(map(Q,s['source']['C']))
            v.update({'x'+name:str(origin[0]+Q(7,3)*delta[0]),'y'+name:str(origin[1]+Q(7,3)*delta[1])})
            self.assertTrue(M.matches(json.dumps(v),s))
            wrong={**v,'a':'0','b':'0','c':'0'};self.assertFalse(M.matches(json.dumps(wrong),s))
        q=M.order(2,3);v=json.loads(q['answer']);s=q['response']
        v.update(xM=s['source']['A'][0],yM=s['source']['A'][1]);self.assertFalse(M.matches(json.dumps(v),s))
        q=M.parallel(2,3);v=json.loads(q['answer']);s=q['response']
        v.update(xD=s['source']['C'][0],yD=s['source']['C'][1]);self.assertFalse(M.matches(json.dumps(v),s))

    def test_malformed_and_wrong_membership(self):
        q=M.construct_line(2,3);s=q['response'];v=json.loads(q['answer'])
        v['belongs']='off' if v['belongs']=='on' else 'on';self.assertFalse(M.matches(json.dumps(v),s))
        for raw in ('{}','[]','{"a":"1","a":"2"}','__import__("os")','x'*513):
            with self.assertRaises(AnswerError):M.matches(raw,s)
        self.assertEqual(M.describe('broken',s),'—')


if __name__=='__main__':unittest.main()
