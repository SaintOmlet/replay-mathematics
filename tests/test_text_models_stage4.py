"""Text-derived model oracles, physical domains, and equivalent relations."""
import ast
import json
import re
import unittest
from fractions import Fraction as Q
from backend import text_models_stage4 as bank
from backend.model_answers import matches
from backend.grading import AnswerError


def evaluate(raw,x,y=0):
    def visit(node):
        if isinstance(node,ast.Constant):return Q(node.value)
        if isinstance(node,ast.Name):return Q({'x':x,'y':y}[node.id])
        if isinstance(node,ast.UnaryOp):return (-1 if isinstance(node.op,ast.USub) else 1)*visit(node.operand)
        a,b=visit(node.left),visit(node.right)
        if isinstance(node.op,ast.Add):return a+b
        if isinstance(node.op,ast.Sub):return a-b
        if isinstance(node.op,ast.Mult):return a*b
        if isinstance(node.op,ast.Div):return a/b
        if isinstance(node.op,ast.Pow):return a**int(b)
        raise AssertionError(ast.dump(node))
    return visit(ast.parse(raw.replace('^','**'),mode='eval').body)


class ModelTests(unittest.TestCase):
    def test_all_800_models_against_original_text(self):
        count=0
        for families in bank.FAMILIES.values():
            for family in families:
                for i in range(10):
                    for j in range(10):
                        task=family(i,j);a=json.loads(task['answer']);r=task['response'];p=task['ru'];count+=1
                        with self.subTest(family=family.__name__,i=i,j=j):
                            self.assertTrue(matches(task['answer'],r,task['answer']))
                            if family in (bank.cost_equation,bank.cost_budget):
                                nums=list(map(int,re.findall(r'\b\d+\b',p.split('Самостоятельно')[0])))
                                fixed,rate,budget=nums[:3];oracle=lambda x,y:fixed+rate*x-budget
                                self.assertEqual(a['domain'],'[0;+inf)');self.assertEqual(a['unit'],'мин')
                            elif family==bank.meeting:
                                distance,first,second=map(int,re.search(r'расстоянии (\d+) км.*скоростями (\d+) и (\d+)',p).groups())
                                oracle=lambda x,y:(first+second)*x-distance
                                self.assertEqual(a['domain'],'[0;+inf)');self.assertEqual(a['unit'],'ч')
                            elif family==bank.rectangle:
                                area,difference=map(int,re.search(r'площадь (\d+) м².*на (\d+) м',p).groups())
                                oracle=lambda x,y:x*(x+difference)-area
                                self.assertEqual(a['domain'],'(0;+inf)');self.assertEqual(a['unit'],'м')
                            elif family==bank.joint_work:
                                difference=int(re.search(r'на (\d+) часов',p)[1]);time=Q(re.search(r'за ([\d/]+) ч',p)[1])
                                oracle=lambda x,y:x*(x-difference)*(time*(1/x+1/(x-difference))-1)
                                self.assertEqual(a['domain'],f'({difference};+inf)')
                            elif family==bank.projectile:
                                velocity=Q(re.search(r'скорость ([\d/]+) м/с',p)[1]);acc=int(re.search(r'ускорение −(\d+)',p)[1]);height=Q(re.search(r'высоты ([\d/]+) м',p)[1]);flight=int(re.search(r'через (\d+) с',p)[1])
                                oracle=lambda x,y:velocity*x-acc*x*x/2-height
                                self.assertEqual(a['domain'],f'[0;{flight}]');self.assertEqual(a['unit'],'с')
                            elif family==bank.rectangle_system:
                                perimeter,area=map(int,re.search(r'периметр (\d+) м и площадь (\d+)',p).groups())
                                oracle=lambda x,y:x+y-Q(perimeter,2)
                                for x,y in ((2,3),(Q(1,2),Q(7,3)),(-4,9)):
                                    self.assertEqual(evaluate(a['model2'],x,y),x*y-area)
                                self.assertEqual(a['domainY'],'(0;+inf)')
                            else:
                                time=Q(re.search(r'за ([\d/]+) ч',p)[1]);difference=int(re.search(r'на (\d+) ч быстрее',p)[1]);oracle=lambda x,y:y-x-difference
                                for x,y in ((2,3),(Q(1,2),Q(7,3)),(-4,9)):
                                    self.assertEqual(evaluate(a['model2'],x,y),x*y*(time*(1/Q(x)+1/Q(y))-1))
                                self.assertEqual(a['domainY'],'(0;+inf)')
                            for x,y in ((Q(31,2),Q(17,3)),(Q(41,3),Q(7,2)),(Q(51,4),Q(-2))):
                                self.assertEqual(evaluate(a['model1'],x,y),oracle(x,y))
                            changed=dict(a);changed['model1']='('+a['model1']+')+1'
                            self.assertFalse(matches(json.dumps(changed),r,task['answer']))
                            changed=dict(a);changed['domain']='(-inf;+inf)'
                            self.assertFalse(matches(json.dumps(changed),r,task['answer']))
        self.assertEqual(count,800)

    def test_equation_scaling_swaps_and_inequality_direction(self):
        task=bank.rectangle_system(2,3);a=json.loads(task['answer']);r=task['response']
        a['model1'],a['model2']='-2*('+a['model2']+')','3*('+a['model1']+')'
        self.assertTrue(matches(json.dumps(a),r,task['answer']))
        task=bank.cost_budget(2,3);a=json.loads(task['answer']);r=task['response']
        a['model1']='-2*('+a['model1']+')'
        self.assertFalse(matches(json.dumps(a),r,task['answer']))
        a['relation']='ge';self.assertTrue(matches(json.dumps(a),r,task['answer']))

    def test_hidden_holes_variable_factors_and_malformed_fields(self):
        task=bank.rectangle_system(1,2);a=json.loads(task['answer']);r=task['response']
        for form in ('('+a['model1']+')+0/(x-2)','('+a['model1']+')*(x-2)/(x-2)'):
            with self.assertRaises(AnswerError):matches(json.dumps({**a,'model1':form}),r,task['answer'])
        self.assertFalse(matches(json.dumps({**a,'model1':'x*('+a['model1']+')'}),r,task['answer']))
        for raw in ('{}','[]',task['answer'][:-1],'{"unit":"м","unit":"м"}'):
            with self.assertRaises(AnswerError):matches(raw,r,task['answer'])


if __name__=='__main__':unittest.main()
