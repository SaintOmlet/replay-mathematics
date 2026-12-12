import copy
import json
import math
import unittest

from backend import right_triangle_properties as M,geometry_proof as K
from backend.grading import AnswerError
from tests.test_geometry_metric_proof import geometric_claim


def interpret(test,question,points=None):
    r=question['response'];steps=json.loads(question['answer'])['steps'];points=copy.deepcopy(points or r['geometryDiagram']['points'])
    for step in steps:
        if step['rule']=='construct_right_double':
            a,b,c,d=step['claim'][13:-1].split(',');points[d]=[2*points[c][k]-points[b][k] for k in range(2)]
        if step['rule']=='construct_median_double':
            a,b,c,m,d=step['claim'][14:-1].split(',');points[m]=[(points[a][k]+points[b][k])/2 for k in range(2)];points[d]=[2*points[m][k]-points[c][k] for k in range(2)]
    for claim in [given['fact'] for given in r['givens']]+[step['claim'] for step in steps]:
        if claim.startswith('congruent('):
            names=claim[10:-1].split(',')
            for i,j in ((0,1),(0,2),(1,2)):test.assertAlmostEqual(math.dist(points[names[i]],points[names[j]]),math.dist(points[names[i+3]],points[names[j+3]]),places=7)
        elif claim.startswith('right_double('):
            a,b,c,d=claim[13:-1].split(',')
            for k in range(2):test.assertAlmostEqual(points[d][k]+points[b][k],2*points[c][k],places=7)
        elif claim.startswith(('median_double(','median(')):
            names=claim[claim.index('(')+1:-1].split(',');a,b,c,m=names[:4]
            for k in range(2):test.assertAlmostEqual(points[m][k],(points[a][k]+points[b][k])/2,places=7)
            if len(names)==5:
                d=names[4]
                for k in range(2):test.assertAlmostEqual(points[d][k]+points[c][k],2*points[m][k],places=7)
        else:geometric_claim(test,claim,points)


class RightProperties(unittest.TestCase):
    def test_all_500_general_synthetic_proofs_and_independent_geometry(self):
        seen=set()
        for family in M.FAMILIES[M.TOPIC_ID]:
            for i in range(10):
                for j in range(10):
                    q=family(i,j);r=q['response'];v=json.loads(q['answer'])
                    self.assertTrue(K.matches(q['answer'],r),family.__name__);self.assertNotIn(q['ru'],seen);seen.add(q['ru'])
                    self.assertLessEqual(len(v['steps']),32);self.assertLessEqual(len(q['answer']),8192)
                    for forbidden in ('pythagoras','similar_AA','acute_complement','rectangle_diagonals','metric_projection'):self.assertNotIn(forbidden,r['allowedRules'])
                    interpret(self,q)
        self.assertEqual(len(seen),500)

    def test_every_dependency_missing_or_forward_reference_is_rejected(self):
        for family in M.FAMILIES[M.TOPIC_ID]:
            q=family(3,4);r=q['response'];v=json.loads(q['answer'])
            for index,step in enumerate(v['steps']):
                if not step['refs']:continue
                bad=copy.deepcopy(v);bad['steps'][index]['refs']=step['refs'][:-1]
                try:accepted=K.matches(json.dumps(bad),r)
                except AnswerError:accepted=False
                self.assertFalse(accepted,(family.__name__,index))
            bad=copy.deepcopy(v);bad['steps'][0]['refs']=['s2']
            with self.assertRaises(AnswerError):K.matches(json.dumps(bad),r)

    def test_converses_do_not_assume_their_targets_and_all_median_shapes(self):
        q=M.thirty_converse(1,2);r=q['response']
        self.assertFalse(any(g['fact'].endswith('=30') for g in r['givens']))
        q=M.median_converse(1,2);r=q['response'];self.assertFalse(any('right_triangle' in g['fact'] or g['fact'].endswith('=90') for g in r['givens']))
        for family in (M.acute_sum,M.median,M.median_converse):
            q=family(1,2);names=list(q['response']['geometryDiagram']['points']);a,b,c=names[:3]
            for theta in (0.17,0.7,1.2,2.4):
                # Complete semicircle, including both sides of the midpoint.
                points={a:[-7,2],b:[7,2],c:[7*math.cos(theta),2+7*math.sin(theta)]}
                if family==M.median_converse:points[names[3]]=[0,2]
                interpret(self,q,points)

    def test_construction_cannot_overwrite_source_or_reuse_fresh_point(self):
        q=M.thirty(1,2);r=q['response'];v=json.loads(q['answer']);names=v['steps'][0]['claim'][13:-1].split(',');names[-1]=names[0];v['steps'][0]['claim']='right_double('+','.join(names)+')'
        with self.assertRaises(AnswerError):K.matches(json.dumps(v),r)
        q=M.median(1,2);r=q['response'];v=json.loads(q['answer']);names=v['steps'][0]['claim'][14:-1].split(',');names[-1]=names[-2];v['steps'][0]['claim']='median_double('+','.join(names)+')'
        with self.assertRaises(AnswerError):K.matches(json.dumps(v),r)


if __name__=='__main__':unittest.main()
