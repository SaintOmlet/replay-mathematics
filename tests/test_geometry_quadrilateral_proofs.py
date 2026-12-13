"""Independent Euclidean models, arbitrary n and missing-premise attacks."""
import ast
import json
import math
import re
import unittest
from fractions import Fraction as Q

from backend import geometry_quadrilateral_proofs as bank
from backend import geometry_proof as kernel
from backend.grading import AnswerError


def expression(raw,points,n=None):
    def visit(node):
        if isinstance(node,ast.Constant) and type(node.value) in (int,float):return Q(str(node.value))
        if isinstance(node,ast.UnaryOp):return -visit(node.operand) if isinstance(node.op,ast.USub) else visit(node.operand)
        if isinstance(node,ast.BinOp):
            a,b=visit(node.left),visit(node.right)
            if isinstance(node.op,ast.Add):return a+b
            if isinstance(node.op,ast.Sub):return a-b
            if isinstance(node.op,ast.Mult):return a*b
            if isinstance(node.op,ast.Div):return a/b
        if isinstance(node,ast.Call) and isinstance(node.func,ast.Name):
            kind=node.func.id;names=[arg.id for arg in node.args]
            if kind in ('sides','rays','pieces','anglesum','extsum'):return {'sides':n,'rays':n-1,'pieces':n-2,'anglesum':180*(n-2),'extsum':360}[kind]
            if kind=='len':return math.dist(points[names[0]],points[names[1]])
            if kind=='ang':
                a,o,b=(points[name] for name in names);u=[a[k]-o[k] for k in range(2)];v=[b[k]-o[k] for k in range(2)];return math.degrees(math.acos(max(-1,min(1,sum(x*y for x,y in zip(u,v))/math.hypot(*u)/math.hypot(*v)))))
        raise AssertionError(ast.dump(node))
    return visit(ast.parse(raw,mode='eval').body)


class QuadrilateralProofTests(unittest.TestCase):
    def reject(self,value,response):
        try:valid=kernel.matches(json.dumps(value),response)
        except AnswerError:return
        self.assertFalse(valid)

    def test_all_1500_proofs_with_independent_models_and_general_n(self):
        count=0;maximum=0
        for family in bank.FAMILIES[bank.ID]:
            prompts=set()
            for i in range(10):
                for j in range(10):
                    task=family(i,j);count+=1;prompts.add(task['ru']);r=task['response'];value=json.loads(task['answer']);points=r['geometryDiagram']['points'];self.assertTrue(kernel.matches(task['answer'],r));self.assertLessEqual(len(task['answer']),8192);self.assertLessEqual(len(value['steps']),32);maximum=max(maximum,len(value['steps']))
                    for entry in value['steps']:
                        claim=entry['claim'];relation=re.search(r'>=|<=|=|>|<',claim)
                        if relation:
                            if family==bank.polygon_sums:
                                for n in [3,4,5,6,8,11,25,100,1000]:self.assertEqual(expression(claim[:relation.start()],points,n),expression(claim[relation.end():],points,n))
                            else:self.assertAlmostEqual(float(expression(claim[:relation.start()],points)),float(expression(claim[relation.end():],points)),places=7,msg=(family.__name__,claim))
                        if claim.startswith('congruent('):
                            names=re.fullmatch(r'congruent\(([^)]+)\)',claim)[1].split(',');p,q=names[:3],names[3:]
                            for a in range(3):
                                for b in range(3):self.assertAlmostEqual(math.dist(points[p[a]],points[p[b]]),math.dist(points[q[a]],points[q[b]]))
                    self.assertTrue(set(entry['rule'] for entry in value['steps'])<=set(r['allowedRules']))
            self.assertEqual(len(prompts),100,family.__name__)
        self.assertEqual(count,1500);self.assertGreaterEqual(maximum,15)

    def test_general_polygon_proof_accepts_a_different_combination_path(self):
        task=bank.polygon_sums(1,2);r=task['response'];p=r['symbols']['polygons'][0];v=r['symbols']['points'][0]
        steps=[bank.step('construct_fan',['g1','g2'],f'fan({p},{v})'),bank.step('fan_partition',['s1'],f'anglesum({p})=180*pieces({p})'),bank.step('fan_pieces',['s1'],f'pieces({p})=rays({p})-1'),bank.step('fan_rays',['s1'],f'rays({p})=sides({p})-1'),bank.step('combine',['s3','s4'],f'pieces({p})=sides({p})-2',['1','1']),bank.step('combine',['s2','s5'],r['goals'][0],['1','180']),bank.step('polygon_supplements',['g1'],f'extsum({p})+anglesum({p})=180*sides({p})'),bank.step('combine',['s7','s6'],r['goals'][1],['1','-1'])]
        self.assertTrue(kernel.matches(json.dumps({'steps':steps,'final':['s6','s8']}),r))
        for invalid in [f'sides({v})=5',f'len({p},{v})=2',f'anglesum({p})*sides({p})=1']:
            with self.assertRaises(AnswerError):kernel.parse_fact(invalid,r)
        wrong=json.loads(task['answer']);wrong['steps'][2]['claim']=f'pieces({p})=rays({p})';self.reject(wrong,r)

    def test_the_proved_property_is_not_an_available_shortcut(self):
        for family,rule in [(bank.opposite_sides,'para_sides'),(bank.opposite_angles,'para_angles'),(bank.diagonal_halves,'para_diagonal_halves'),(bank.criterion_sides,'para_both_sides')]:
            task=family(0,0);self.assertNotIn(rule,task['response']['allowedRules']);self.reject({'steps':[{'rule':rule,'refs':['g1'],'claim':task['response']['goals'][0]}],'final':['s1']},task['response'])

    def test_equal_or_perpendicular_diagonals_do_not_replace_parallelogram_premise(self):
        for family in (bank.rectangle_diagonals,bank.rhombus_perpendicular):
            task=family(0,0);r=json.loads(json.dumps(task['response']));quad=re.search(r'\(([^)]+)\)',r['givens'][0]['fact'])[1];r['givens'][0]['fact']='convex_quad('+quad+')';self.reject(json.loads(task['answer']),r)
        # Equal diagonals but no rectangle: isosceles trapezoid.
        p=[(0,0),(8,0),(6,3),(2,3)];self.assertEqual(math.dist(p[0],p[2]),math.dist(p[1],p[3]));self.assertNotEqual(p[1][0]-p[0][0],p[2][0]-p[3][0])
        # Perpendicular diagonals but no rhombus: a genuine kite.
        p=[(0,3),(2,0),(0,-1),(-2,0)];d1=[p[2][k]-p[0][k] for k in range(2)];d2=[p[3][k]-p[1][k] for k in range(2)];self.assertEqual(sum(x*y for x,y in zip(d1,d2)),0);self.assertNotEqual(math.dist(p[0],p[1]),math.dist(p[1],p[2]))

    def test_each_dependency_and_every_goal_is_material(self):
        for family in bank.FAMILIES[bank.ID]:
            task=family(0,0);target=json.loads(task['answer']);r=task['response']
            for index,entry in enumerate(target['steps']):
                if not entry['refs']:continue
                bad=json.loads(task['answer']);bad['steps'][index]['refs']=[];self.reject(bad,r)
            if len(target['final'])>1:
                bad=json.loads(task['answer']);bad['final']=bad['final'][:1];self.reject(bad,r)


if __name__=='__main__':unittest.main()
