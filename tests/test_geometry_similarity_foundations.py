import copy
import json
import math
import unittest

from backend import geometry_similarity_foundations as M,geometry_proof as K
from backend.grading import AnswerError
from tests.test_geometry_metric_proof import geometric_claim


def verify_geometry(test,question):
    r=question['response'];proof=json.loads(question['answer']);points=copy.deepcopy(r['geometryDiagram']['points'])
    for step in proof['steps']:
        if step['rule']=='construct_scaled':
            d,e,f,a,b,g,h=step['claim'][12:-1].split(',')
            scale=math.dist(points[a],points[b])/math.dist(points[d],points[e])
            points[g]=[points[d][k]+scale*(points[e][k]-points[d][k]) for k in range(2)]
            points[h]=[points[d][k]+scale*(points[f][k]-points[d][k]) for k in range(2)]
    for claim in [g['fact'] for g in r['givens']]+[s['claim'] for s in proof['steps']]:
        if claim.startswith('scaled_copy('):
            d,e,f,a,b,g,h=claim[12:-1].split(',')
            test.assertAlmostEqual(math.dist(points[d],points[g]),math.dist(points[a],points[b]),places=7)
            edge=[points[f][k]-points[e][k] for k in range(2)];image=[points[h][k]-points[g][k] for k in range(2)]
            test.assertAlmostEqual(edge[0]*image[1]-edge[1]*image[0],0,places=7)
        elif claim.startswith('congruent('):
            names=claim[10:-1].split(',')
            for i,j in ((0,1),(0,2),(1,2)):test.assertAlmostEqual(math.dist(points[names[i]],points[names[j]]),math.dist(points[names[i+3]],points[names[j+3]]),places=7)
        else:geometric_claim(test,claim,points)


class SimilarityFoundations(unittest.TestCase):
    def test_600_general_proofs_and_independent_geometric_interpretation(self):
        prompts=set()
        for family in M.FAMILIES[M.TOPIC_ID]:
            for i in range(10):
                for j in range(10):
                    q=family(i,j);r=q['response'];proof=json.loads(q['answer'])
                    self.assertTrue(K.matches(q['answer'],r),family.__name__);self.assertLessEqual(len(proof['steps']),32);self.assertLessEqual(len(q['answer']),8192)
                    self.assertNotIn(q['ru'],prompts);prompts.add(q['ru'])
                    for forbidden in ('similar_AA','similar_SAS','similar_SSS'):self.assertNotIn(forbidden,r['allowedRules'])
                    verify_geometry(self,q)
        self.assertEqual(len(prompts),600)

    def test_all_dependencies_are_checked_and_foreign_shortcuts_rejected(self):
        for family in M.FAMILIES[M.TOPIC_ID]:
            q=family(3,4);r=q['response'];v=json.loads(q['answer'])
            for index,step in enumerate(v['steps']):
                if not step['refs']:continue
                bad=copy.deepcopy(v);bad['steps'][index]['refs']=step['refs'][:-1]
                try:accepted=K.matches(json.dumps(bad),r)
                except AnswerError:accepted=False
                self.assertFalse(accepted,(family.__name__,index))
            bad={'steps':[{'rule':'similar_AA','refs':['g1','g2'],'claim':r['goals'][0]}],'final':['s1']}
            with self.assertRaises(AnswerError):K.matches(json.dumps(bad),r)

    def test_wrong_correspondence_or_same_auxiliary_point_rejected(self):
        q=M.sss(2,3);r=q['response'];v=json.loads(q['answer'])
        construction=next(s for s in v['steps'] if s['rule']=='construct_scaled');names=construction['claim'][12:-1].split(',')
        construction['claim']='scaled_copy('+','.join(names[:-1]+[names[-2]])+')'
        with self.assertRaises(AnswerError):K.matches(json.dumps(v),r)
        v=json.loads(q['answer']);v['steps'][-2]['claim']=v['steps'][-2]['claim'].replace('D23,G23,H23','D23,H23,G23')
        with self.assertRaises(AnswerError):K.matches(json.dumps(v),r)
        v=json.loads(q['answer']);v['final']=['s1'];self.assertFalse(K.matches(json.dumps(v),r))

    def test_hypotenuse_leg_needs_positive_root_and_sas_needs_included_angle(self):
        q=M.right_hypotenuse_leg(2,3);r=q['response'];v=json.loads(q['answer'])
        step=next(s for s in v['steps'] if s['rule']=='positive_square_root');step['refs']=step['refs'][:1]
        with self.assertRaises(AnswerError):K.matches(json.dumps(v),r)
        q=M.sas(2,3);r=q['response'];v=json.loads(q['answer']);step=next(s for s in v['steps'] if s['rule']=='congruence_SAS')
        step['refs'][-1]='g3'
        with self.assertRaises(AnswerError):K.matches(json.dumps(v),r)


if __name__=='__main__':unittest.main()
