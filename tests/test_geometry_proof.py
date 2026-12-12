"""Adversarial soundness and alternative authored paths of the proof kernel."""
import json
import unittest
from fractions import Fraction as Q

from backend import geometry_proof as kernel
from backend import geometry_logic_stage4 as bank
from backend.grading import AnswerError


class GeometryProofTests(unittest.TestCase):
    def rejects(self,value,response):
        try:valid=kernel.matches(json.dumps(value),response)
        except AnswerError:return
        self.assertFalse(valid)

    def test_alternative_vertical_proof_uses_additivity_instead_of_ready_linear_pairs(self):
        task=bank.vertical(2,3);r=task['response'];a,o,b,c,d=list(r['geometryDiagram']['points']);ang=bank.ang;goal=r['goals'][0]
        steps=[bank.step('straight_angle',['g1'],ang(a,o,b)+'=180'),bank.step('angle_addition',['g5'],ang(a,o,b)+'='+ang(a,o,c)+'+'+ang(c,o,b)),bank.step('combine',['s1','s2'],ang(a,o,c)+'+'+ang(c,o,b)+'=180',['1','-1']),
               bank.step('straight_angle',['g2'],ang(c,o,d)+'=180'),bank.step('angle_addition',['g6'],ang(c,o,d)+'='+ang(c,o,b)+'+'+ang(b,o,d)),bank.step('combine',['s4','s5'],ang(c,o,b)+'+'+ang(b,o,d)+'=180',['1','-1']),bank.step('combine',['s3','s6'],goal,['1','-1'])]
        self.assertTrue(kernel.matches(json.dumps({'steps':steps,'final':['s7']}),r))

    def test_triangle_sum_can_use_another_vertex_and_fresh_names(self):
        task=bank.triangle_sum(1,2);r=task['response'];a,b,c=list(r['geometryDiagram']['points']);d,e=r['freshPoints'][-2:];ang=bank.ang
        steps=[bank.step('construct_parallel',['g1'],f'aux_parallel({b},{a},{c},{d},{e})'),bank.step('aux_partition',['s1'],ang(d,b,a)+'+'+ang(a,b,c)+'+'+ang(c,b,e)+'=180'),bank.step('aux_left_alternate',['s1'],ang(d,b,a)+'='+ang(b,a,c)),bank.step('aux_right_alternate',['s1'],ang(c,b,e)+'='+ang(a,c,b)),bank.step('combine',['s2','s3','s4'],r['goals'][0],['1','-1','-1'])]
        self.assertTrue(kernel.matches(json.dumps({'steps':steps,'final':['s5']}),r))
        self.assertNotIn('triangle_sum',r['allowedRules'],'The theorem being proved cannot be applied as a ready rule')

    def test_false_premises_forward_refs_cycles_and_missing_goal_cannot_pass(self):
        task=bank.vertical(0,0);r=task['response'];value=json.loads(task['answer'])
        bad=json.loads(task['answer']);bad['steps'][0]['refs']=['s1'];self.rejects(bad,r)
        bad=json.loads(task['answer']);bad['steps'][0]['refs']=['s2'];self.rejects(bad,r)
        bad=json.loads(task['answer']);bad['steps'][1]['refs']=['s2'];self.rejects(bad,r)
        bad=json.loads(task['answer']);bad['steps'][0]['claim']=r['goals'][0];self.rejects(bad,r)
        bad=json.loads(task['answer']);bad['steps'][0]['rule']='given';bad['steps'][0]['refs']=[];self.rejects(bad,r)
        bad=json.loads(task['answer']);bad['final']=['s1'];self.rejects(bad,r)
        bad=json.loads(task['answer']);bad['steps'][-1]['weights']=['1','1'];self.rejects(bad,r)
        bad=json.loads(task['answer']);bad['steps'][-1]['refs']=['s1','s1'];self.rejects(bad,r)
        self.assertTrue(kernel.matches(json.dumps(value),r))

    def test_formal_negation_is_not_an_arbitrary_disjunct_and_scope_must_be_discharged(self):
        task=bank.contradiction(1,0);r=task['response'];value=json.loads(task['answer']);self.assertTrue(kernel.matches(task['answer'],r))
        goal=r['goals'][0]
        for assumption in [goal.replace('=','>'),goal.replace('=','<'),'not('+goal+'+1)']:
            bad=json.loads(task['answer']);bad['steps'][0]['claim']=assumption;self.rejects(bad,r)
        bad=json.loads(task['answer']);bad['final']=['s4'];self.rejects(bad,r),'A direct conclusion without discharge is not the requested contradiction proof'
        bad=json.loads(task['answer']);bad['final']=['s1'];self.rejects(bad,r)
        bad=json.loads(task['answer']);bad['steps'][-1]['refs']=['s4'];self.rejects(bad,r)
        # != is exactly the formal negation of equality, never a chosen sign.
        bad=json.loads(task['answer']);bad['steps'][0]['claim']=goal.replace('=','!=');self.assertTrue(kernel.matches(json.dumps(bad),r))

    def test_inequality_combinations_require_positive_weights(self):
        task=bank.exterior_bounds(0,1);r=task['response'];self.assertTrue(kernel.matches(task['answer'],r))
        bad=json.loads(task['answer']);bad['steps'][-1]['weights']=['1','-1'];self.rejects(bad,r)
        bad=json.loads(task['answer']);bad['final']=bad['final'][:1];self.rejects(bad,r),'Both requested strict inequalities are required'
        bad=json.loads(task['answer']);bad['steps'][4]['claim']=bad['steps'][4]['claim'].replace('>','<');self.rejects(bad,r)

    def test_affine_parser_is_exact_and_has_no_products_or_code_evaluation(self):
        response={'symbols':{'points':['A','B','C','O'],'lines':[]}}
        self.assertEqual(kernel.parse_fact('2*ang(A,O,B)=2*ang(C,O,B)',response),kernel.parse_fact('ang(B,O,C)=ang(B,O,A)',response))
        self.assertEqual(kernel.parse_fact('ang(A,O,B)>0',response),kernel.parse_fact('-ang(A,O,B)<0',response))
        self.assertNotEqual(kernel.parse_fact('ang(A,O,B)>ang(C,O,B)',response),kernel.parse_fact('ang(A,O,B)!=ang(C,O,B)',response))
        for raw in ['ang(A,O,B)*len(A,B)=1','1/len(A,B)=2','ang(A,A,B)=2','len(SECRET,A)=2','__import__(os)=1','1/0=2','1'*25+'=1','('*20+'1'+')'*20+'=1']:
            with self.subTest(raw=raw),self.assertRaises(AnswerError):kernel.parse_fact(raw,response)
        self.assertEqual(kernel.parse_fact('1/3+1/6=1/2',response),kernel.Fact('eq',()))

    def test_limits_structural_shapes_and_duplicate_json(self):
        task=bank.adjacent(0,0);r=task['response'];value=json.loads(task['answer'])
        for raw in ['broken','x'*8193,'{"steps":[],"steps":[],"final":[]}','['*1000+'0'+']'*1000]:
            with self.assertRaises(AnswerError):kernel.matches(raw,r)
        for wrong in [[],{}, {'steps':[],'final':[]},{**value,'extra':1},{'steps':value['steps']*11,'final':['s1']},{'steps':[{'rule':'copy','refs':['g1']*7,'claim':'x'*241}],'final':['s1']}]:
            self.rejects(wrong,r)
        self.assertFalse(kernel.matches(None,r));self.assertEqual(kernel.describe('broken',r),'—');self.assertIn('s1:',kernel.describe(task['answer'],r))

    def test_all_valid_counterexample_transforms_are_accepted_and_false_witnesses_rejected(self):
        for i in range(3):
            task=bank.false_converse(i,0);r=task['response'];value=json.loads(task['answer']);other=json.loads(task['answer']);other['counterexample']={name:[str(3*Q(x)+7),str(3*Q(y)-4)] for name,(x,y) in value['counterexample'].items()}
            self.assertTrue(kernel.matches(json.dumps(other),r,task['answer']))
            square=[(0,0),(4,0),(4,4),(0,4)];bad=json.loads(task['answer']);bad['counterexample']={name:list(map(str,p)) for name,p in zip(r['counterexamplePoints'],square)};self.assertFalse(kernel.matches(json.dumps(bad),r,task['answer']))
            bad=json.loads(task['answer']);bad['conversePremises']=bad['premises'];self.assertFalse(kernel.matches(json.dumps(bad),r,task['answer']))
            bad=json.loads(task['answer']);bad['counterexample']={}
            with self.assertRaises(AnswerError):kernel.matches(json.dumps(bad),r,task['answer'])


if __name__=='__main__':unittest.main()
