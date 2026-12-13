"""Independent polynomial witnesses for every authored induction certificate."""
import ast
import json
import math
import re
import unittest
from fractions import Fraction as Q

from backend import induction_extended_curriculum as course
from backend import induction_extended as checker


def plus(a,b):
    result=dict(a)
    for p,c in b.items():result[p]=result.get(p,Q(0))+c
    return {p:c for p,c in result.items() if c}


def times(a,b):
    result={}
    for p,c in a.items():
        for q,d in b.items():
            power=tuple(x+y for x,y in zip(p,q));result[power]=result.get(power,Q(0))+c*d
    return {p:c for p,c in result.items() if c}


def poly(source,variables):
    zero=(0,)*len(variables)
    def visit(node):
        if isinstance(node,ast.Constant) and type(node.value) is int:return {zero:Q(node.value)} if node.value else {}
        if isinstance(node,ast.Name) and node.id in variables:
            degree=list(zero);degree[variables.index(node.id)]=1;return {tuple(degree):Q(1)}
        if isinstance(node,ast.UnaryOp):
            value=visit(node.operand)
            return {p:-c for p,c in value.items()} if isinstance(node.op,ast.USub) else value
        if isinstance(node,ast.BinOp):
            a,b=visit(node.left),visit(node.right)
            if isinstance(node.op,ast.Add):return plus(a,b)
            if isinstance(node.op,ast.Sub):return plus(a,{p:-c for p,c in b.items()})
            if isinstance(node.op,ast.Mult):return times(a,b)
            if isinstance(node.op,ast.Div):
                assert set(b)=={zero} and b[zero]
                return {p:c/b[zero] for p,c in a.items()}
            if isinstance(node.op,ast.Pow):
                assert set(b)<={zero};exponent=b.get(zero,Q(0));assert exponent.denominator==1 and 0<=exponent<=6
                result={zero:Q(1)}
                for _ in range(int(exponent)):result=times(result,a)
                return result
        raise AssertionError(ast.dump(node))
    return visit(ast.parse(source.replace('^','**').replace('²','**2').replace('³','**3'),mode='eval').body)


def normalized_equation(raw):
    left,right=raw.split('=');result=plus(poly(left,['u','v','k']),{p:-c for p,c in poly(right,['u','v','k']).items()})
    if not result:return {}
    leading=result[sorted(result)[0]]
    return {p:c/leading for p,c in result.items()}


def shifted(coefficients,amount):
    result={}
    for (degree,),coefficient in coefficients.items():
        factor={(0,):Q(1)}
        for _ in range(degree):factor=times(factor,{(1,):Q(1),(0,):Q(amount)})
        result=plus(result,{p:coefficient*c for p,c in factor.items()})
    return result


class InductionCurriculum(unittest.TestCase):
    def test_all_600_certificates_from_their_statements(self):
        seen=set();negative_witness=0
        for generator in course.FAMILIES[course.TOPIC_ID]:
            for i in range(10):
                for j in range(10):
                    task=generator(i,j);response=task['response'];given=response['given'];data=json.loads(task['answer']);prompt=task['ru']
                    with self.subTest(family=generator.__name__,i=i,j=j):
                        self.assertNotIn((prompt,task['answer']),seen);seen.add((prompt,task['answer']))
                        self.assertTrue(checker.matches(task['answer'],response))
                        self.assertGreaterEqual(len(task['hints']),2);self.assertGreaterEqual(len(task['solution']),4)
                        if given['mode']=='divisibility':
                            odd=given['pattern']=='odd_sum'
                            pattern=r'n≥(\d+) число (\d+)\^\(2\*n\+1\)\+(\d+)\^\(2\*n\+1\) делится на (\d+)' if odd else r'n≥(\d+) число (\d+)\^n-(\d+)\^n делится на (\d+)'
                            start,a,b,m=map(int,re.search(pattern,prompt).groups())
                            self.assertEqual(m,a+b if odd else a-b);self.assertEqual((str(a),str(b)),(given['a'],given['b']))
                            self.assertEqual(Q(data['n0']),start)
                            base=a**(2*start+1)+b**(2*start+1) if odd else a**start-b**start
                            self.assertEqual(Q(data['baseLeft']),base);self.assertEqual(Q(data['baseQuotient']),Q(base,m))
                            expected_h=f'u+v={m}*k' if odd else f'u-v={m}*k'
                            self.assertEqual(normalized_equation(data['hypothesis']),normalized_equation(expected_h))
                            next_left={(1,0,0):Q(a*a if odd else a),(0,1,0):Q(b*b if odd else -b)}
                            witness={(0,0,1):Q(a*a if odd else a),(0,1,0):Q(b-a if odd else 1)}
                            witness={p:c for p,c in witness.items() if c}
                            self.assertEqual(poly(data['nextLeft'],['u','v','k']),next_left)
                            self.assertEqual(poly(data['nextWitness'],['u','v','k']),witness)
                            self.assertEqual(poly(data['substitution'],['u','v','k']),{p:m*c for p,c in witness.items()})
                            self.assertTrue(all(c.denominator==1 for c in witness.values()))
                            negative_witness+=any(c<0 for c in witness.values())
                            self.assertEqual(data['integerReason'],'integer_polynomial')
                        else:
                            a,source=re.search(r'Докажи (\d+)\^n≥(.+?)\.',prompt).groups();a=int(a)
                            source=source.replace('n','x');expected=poly(source,['x'])
                            start=int(re.search(r'для всех целых n≥(\d+)',prompt)[1])
                            self.assertEqual((given['a'],given['start']),(str(a),str(start)))
                            self.assertEqual(poly(given['claim'],['x']),expected)
                            value=sum(c*start**degree for (degree,),c in expected.items())
                            self.assertEqual(Q(data['baseLeft']),a**start);self.assertEqual(Q(data['baseRight']),value)
                            self.assertGreaterEqual(a**start,value)
                            self.assertEqual(Q(data['n0']),start);self.assertEqual(Q(data['multiplier']),a)
                            self.assertEqual(poly(data['hypothesis'],['x']),expected)
                            lower={p:a*c for p,c in expected.items()};next_claim=shifted(expected,1)
                            difference=plus(lower,{p:-c for p,c in next_claim.items()});certificate=shifted(difference,start)
                            for key,want in [('lowerBound',lower),('nextClaim',next_claim),('gap',difference),('shiftedGap',certificate)]:
                                self.assertEqual(poly(data[key],['x']),want,key)
                            self.assertTrue(all(c>=0 for c in certificate.values()))
                            self.assertEqual(data['rule'],'positive_multiply')
                        self.assertEqual(data['scope'],'all')
                        changed={**data,'baseLeft':str(Q(data['baseLeft'])+1)}
                        self.assertFalse(checker.matches(json.dumps(changed),response))
        self.assertEqual(len(seen),600);self.assertGreater(negative_witness,0)

    def test_scope_remains_honest(self):
        self.assertEqual(course.GOAL_EVIDENCE[0]['code'],'9.2.3.3')
        self.assertEqual(course.GOAL_EVIDENCE[0]['status'],'F')
        text=json.dumps(course.BODY,ensure_ascii=False)
        for phrase in ('целый','неотрицатель','произвольн','достаточный','не произвольный'):
            self.assertIn(phrase,text)
        self.assertFalse(course.TOPICS[0]['satReady'])


if __name__=='__main__':unittest.main()
