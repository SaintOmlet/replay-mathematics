"""Independent geometric interpretation of every generated proof and statement."""
import ast
import json
import math
import re
import unittest
from fractions import Fraction as Q

from backend import geometry_logic_stage4 as bank
from backend import geometry_proof as kernel


def sub(a,b):return tuple(x-y for x,y in zip(a,b))
def dot(a,b):return sum(x*y for x,y in zip(a,b))
def cross(a,b):return a[0]*b[1]-a[1]*b[0]
def angle_key(a,o,b):return (tuple(sorted((a,b))),o)
def expression(source,points,overrides):
    def visit(node):
        if isinstance(node,ast.Constant) and type(node.value) in (int,float):return node.value
        if isinstance(node,ast.UnaryOp):return -visit(node.operand) if isinstance(node.op,ast.USub) else visit(node.operand)
        if isinstance(node,ast.BinOp):
            a,b=visit(node.left),visit(node.right)
            if isinstance(node.op,ast.Add):return a+b
            if isinstance(node.op,ast.Sub):return a-b
            if isinstance(node.op,ast.Mult):return a*b
            if isinstance(node.op,ast.Div):return a/b
        if isinstance(node,ast.Call) and isinstance(node.func,ast.Name):
            names=[arg.id for arg in node.args]
            if node.func.id=='len':return math.dist(points[names[0]],points[names[1]])
            if node.func.id=='ang':
                key=angle_key(*names)
                if key in overrides:return overrides[key]
                a,o,b=(points[name] for name in names);u,v=sub(a,o),sub(b,o);cosine=dot(u,v)/math.hypot(*u)/math.hypot(*v)
                return math.degrees(math.acos(max(-1,min(1,cosine))))
        raise AssertionError(ast.dump(node))
    return visit(ast.parse(source,mode='eval').body)


class GeometryLogicCurriculumTests(unittest.TestCase):
    def test_all_900_variants_and_independent_geometric_claims(self):
        count=0;categories=set();truths=set();method=set()
        for topic,families in bank.FAMILIES.items():
            for family in families:
                prompts=set()
                for i in range(10):
                    for j in range(10):
                        task=family(i,j);count+=1;prompts.add(task['ru']);spec=task['response'];value=json.loads(task['answer'])
                        self.assertTrue(kernel.matches(task['answer'],spec,task['answer']));self.assertLessEqual(len(task['answer']),8192);self.assertGreaterEqual(len(task['hints']),2);self.assertGreaterEqual(len(task['solution']),3)
                        if spec['mode']=='parts':
                            categories.add(value['category']);truths.add(value['converseTruth']);self.assertEqual(set(value['conversePremises']),set(value['conclusions']));self.assertEqual(set(value['converseConclusions']),set(value['premises']))
                            if value['converseTruth']=='false':
                                p=[tuple(map(Q,value['counterexample'][name])) for name in spec['counterexamplePoints']];e=[sub(p[(k+1)%4],p[k]) for k in range(4)];turns=[cross(e[k],e[(k+1)%4]) for k in range(4)];self.assertTrue(all(t>0 for t in turns) or all(t<0 for t in turns));d1,d2=sub(p[2],p[0]),sub(p[3],p[1]);para=cross(e[0],e[2])==0 and cross(e[1],e[3])==0;rect=para and dot(e[0],e[1])==0;rhomb=para and len({dot(v,v) for v in e})==1
                                if 'perp' in value['conclusions'][0]:self.assertEqual(dot(d1,d2),0);self.assertFalse(rhomb)
                                else:
                                    self.assertEqual(dot(d1,d1),dot(d2,d2))
                                    if value['premises'][0].startswith('rectangle'):self.assertFalse(rect)
                                    else:self.assertFalse(rect and rhomb)
                            continue
                        method.add(spec['method']);points={name:tuple(p) for name,p in spec['geometryDiagram']['points'].items()};overrides={}
                        if family==bank.numeric:
                            for given in spec['givens'][1:]:
                                match=re.fullmatch(r'ang\(([^,]+),([^,]+),([^,]+)\)=([\d]+)',given['fact']);overrides[angle_key(*match.groups()[:3])]=float(match[4])
                            a,b,c=points;overrides[angle_key(c,a,b)]=180-sum(overrides.values())
                        for entry in value['steps']:
                            if entry['rule']=='construct_parallel':
                                a,b,c,d,e=re.fullmatch(r'aux_parallel\(([^,]+),([^,]+),([^,]+),([^,]+),([^,]+)\)',entry['claim']).groups();u=sub(points[c],points[b]);points[d]=tuple(x-y for x,y in zip(points[a],u));points[e]=tuple(x+y for x,y in zip(points[a],u));self.assertEqual(cross(sub(points[e],points[d]),u),0)
                            claim=entry['claim']
                            if entry['rule'] in ('assume_negation','contradiction'):continue
                            relation=re.search(r'>=|<=|=|>|<',claim)
                            if relation:
                                left,right=expression(claim[:relation.start()],points,overrides),expression(claim[relation.end():],points,overrides)
                                if relation[0]=='=':self.assertAlmostEqual(left,right,places=7,msg=(family.__name__,claim))
                                elif relation[0]=='>':self.assertGreater(left,right)
                                else:self.fail('Unexpected relation in sample certificate')
                self.assertEqual(len(prompts),100,(topic,family.__name__))
        self.assertEqual(count,900);self.assertEqual(categories,{'axiom','definition','theorem'});self.assertEqual(truths,{'true','false'});self.assertEqual(method,{'direct','contradiction'})

    def test_parts_are_sets_and_false_converse_requires_true_antecedent_false_conclusion(self):
        task=bank.statement_parts(0,1);target=json.loads(task['answer']);other=json.loads(task['answer']);other['conclusions'].reverse();other['conversePremises'].reverse();self.assertTrue(kernel.matches(json.dumps(other),task['response'],task['answer']))
        wrong={**target,'category':'axiom'};self.assertFalse(kernel.matches(json.dumps(wrong),task['response'],task['answer']))
        wrong={**target,'conversePremises':target['premises']};self.assertFalse(kernel.matches(json.dumps(wrong),task['response'],task['answer']))
        for family in bank.FAMILIES['g7-authored-angle-proofs']:
            task=family(2,1);target=json.loads(task['answer'])
            for index,entry in enumerate(target['steps']):
                if not entry['refs']:continue
                wrong=json.loads(task['answer']);wrong['steps'][index]['refs']=[]
                try:valid=kernel.matches(json.dumps(wrong),task['response'])
                except kernel.AnswerError:valid=False
                self.assertFalse(valid,(family.__name__,index))


if __name__=='__main__':unittest.main()
