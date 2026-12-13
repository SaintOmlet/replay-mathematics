import copy
import json
import math
import re
import unittest

from backend import geometry_triangle_properties as M, geometry_proof as K
from backend.grading import AnswerError
from tests.test_geometry_logic_stage4 import expression


class TriangleProperties(unittest.TestCase):
    def test_500_general_certificates_and_independent_geometric_interpretation(self):
        seen=set()
        for family in M.FAMILIES[M.TOPIC_ID]:
            for i in range(10):
                for j in range(10):
                    q=family(i,j);r=q['response'];v=json.loads(q['answer']);points=r['geometryDiagram']['points']
                    self.assertTrue(K.matches(q['answer'],r,q['answer']));self.assertLessEqual(len(q['answer']),8192)
                    self.assertNotIn(q['ru'],seen);seen.add(q['ru'])
                    for forbidden in ('equal_angles_sides','isosceles_angles','equilateral_angles','median_is_altitude'):
                        self.assertNotIn(forbidden,r['allowedRules'])
                    for claim in [g['fact'] for g in r['givens']]+[s['claim'] for s in v['steps']]+r['goals']:
                        if claim.startswith('congruent('):
                            names=claim[10:-1].split(',')
                            for k,l in ((0,1),(0,2),(1,2)):
                                self.assertAlmostEqual(math.dist(points[names[k]],points[names[l]]),math.dist(points[names[k+3]],points[names[l+3]]),places=8)
                        relation=re.search('=',claim)
                        if relation:
                            left=expression(claim[:relation.start()],points,{})
                            right=expression(claim[relation.end():],points,{})
                            self.assertAlmostEqual(left,right,places=7,msg=(family.__name__,claim))
                    # Every claim actually needed in the sample must remain justified.
                    for index,step in enumerate(v['steps']):
                        if not step['refs']:continue
                        wrong=copy.deepcopy(v);wrong['steps'][index]['refs']=[]
                        try:accepted=K.matches(json.dumps(wrong),r)
                        except AnswerError:accepted=False
                        self.assertFalse(accepted,(family.__name__,index))

    def test_alternative_sas_self_comparison_is_allowed(self):
        q=M.base_angles(2,3);r=q['response'];value=json.loads(q['answer']);a,b,c=list(r['geometryDiagram']['points'])
        value['steps'][2]={'rule':'reflexive','refs':[],'claim':f'ang({b},{a},{c})=ang({c},{a},{b})'}
        value['steps'][3]['rule']='congruence_SAS'
        self.assertTrue(K.matches(json.dumps(value),r))

    def test_every_requested_goal_is_required_and_not_an_assumed_premise(self):
        for family in (M.median,M.equilateral):
            q=family(4,6);r=q['response'];v=json.loads(q['answer'])
            self.assertGreater(len(r['goals']),1)
            for goal in r['goals']:self.assertNotIn(goal,[g['fact'] for g in r['givens']])
            v['final']=v['final'][:1];self.assertFalse(K.matches(json.dumps(v),r))
        q=M.converse(4,6);v=json.loads(q['answer']);v['steps'][0]['refs']=['s4']
        with self.assertRaises(AnswerError):K.matches(json.dumps(v),q['response'])


if __name__=='__main__':unittest.main()
