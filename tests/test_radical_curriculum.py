"""Independent integer-radicand oracle for all original A12 exercises.

This oracle uses square divisors/gcd, not the kernel's prime-basis arithmetic.
It reads only each prompt's given expression, never generator parameters or
the generated answer to obtain its expected mathematical value.
"""
import ast
import json
import re
import unittest
from fractions import Fraction as Q
from math import gcd

from backend import radical_curriculum as course
from backend import radical_answers, function_answers


def add(first, second):
    result=dict(first)
    for radicand,c in second.items():result[radicand]=result.get(radicand,Q(0))+c
    return {r:c for r,c in result.items() if c}


def multiply(first, second):
    result={}
    for d,a in first.items():
        for e,b in second.items():
            common=gcd(d,e)
            root=d*e//(common*common)
            result[root]=result.get(root,Q(0))+a*b*common
    return {r:c for r,c in result.items() if c}


def inverse(value):
    if len(value)==1:
        d,c=next(iter(value.items()))
        return {d:1/(c*d)}
    assert len(value)==2 and 1 in value, value
    a=value[1]
    d=next(d for d in value if d!=1)
    b=value[d]
    norm=a*a-b*b*d
    assert norm
    return {1:a/norm,d:-b/norm}


def square_root(value):
    assert set(value)<={1}
    ratio=value.get(1,Q(0))
    assert ratio>=0
    if not ratio:return {}
    # sqrt(p/q)=sqrt(p*q)/q; strip square divisors of the integer product.
    radicand=ratio.numerator*ratio.denominator
    outside,divisor=1,2
    while divisor*divisor<=radicand:
        while radicand%(divisor*divisor)==0:
            outside*=divisor;radicand//=divisor*divisor
        divisor+=1
    return {radicand:Q(outside,ratio.denominator)}


def oracle(source):
    def visit(node):
        if isinstance(node,ast.Constant) and type(node.value) is int:
            return {1:Q(node.value)} if node.value else {}
        if isinstance(node,ast.UnaryOp) and isinstance(node.op,(ast.UAdd,ast.USub)):
            value=visit(node.operand)
            return value if isinstance(node.op,ast.UAdd) else {d:-c for d,c in value.items()}
        if isinstance(node,ast.Call) and isinstance(node.func,ast.Name) and node.func.id=='sqrt' and len(node.args)==1:
            return square_root(visit(node.args[0]))
        if isinstance(node,ast.BinOp):
            a,b=visit(node.left),visit(node.right)
            if isinstance(node.op,ast.Add):return add(a,b)
            if isinstance(node.op,ast.Sub):return add(a,{d:-c for d,c in b.items()})
            if isinstance(node.op,ast.Mult):return multiply(a,b)
            if isinstance(node.op,ast.Div):return multiply(a,inverse(b))
            if isinstance(node.op,ast.Pow):
                assert set(b)<={1}
                exponent=b.get(1,Q(0));assert exponent.denominator==1 and abs(exponent)<=12
                if exponent<0:a=inverse(a)
                result={1:Q(1)}
                for _ in range(abs(int(exponent))):result=multiply(result,a)
                return result
        raise AssertionError(ast.dump(node))
    return visit(ast.parse(source.replace('^','**'),mode='eval').body)


def comparison(first, second):
    # Given A/B in this family are each a signed rational multiple of one root.
    assert len(first)<=1 and len(second)<=1
    d,a=next(iter(first.items())) if first else (1,Q(0))
    e,b=next(iter(second.items())) if second else (1,Q(0))
    sa,sb=(a>0)-(a<0),(b>0)-(b<0)
    if sa!=sb:return (sa>sb)-(sa<sb)
    if not sa:return 0
    diff=a*a*d-b*b*e
    return ((diff>0)-(diff<0))*sa


def given_expression(family, prompt):
    patterns={
        'root_product_rule':r'произведение (.+?)\. Вынеси',
        'root_quotient_rule':r'частное (.+?)\. Все',
        'factor_out_signed':r'упрости (.+?)\. Корень',
        'factor_in_signed':r'выражении (.+?)\. Ответ',
        'rationalize_monomial':r'знаменателя в (.+?)\. В окончательном',
        'rationalize_binomial':r'дроби (.+?)\. Можно',
        'combine_radicals':r'упрости (.+?): вынеси',
    }
    match=re.search(patterns[family],prompt)
    assert match,(family,prompt)
    return match[1]


class RadicalCurriculum(unittest.TestCase):
    def test_all_900_keys_independently_from_prompts(self):
        seen=set();types=set();negative_comparisons=equal_comparisons=positive_comparisons=0
        for generator in course.FAMILIES[course.TOPIC_ID]:
            family=generator.__name__
            for i in range(10):
                for j in range(10):
                    task=generator(i,j);prompt=task['ru'];answer=task['answer'];spec=task['response']
                    with self.subTest(family=family,i=i,j=j):
                        self.assertNotIn((prompt,answer),seen);seen.add((prompt,answer))
                        self.assertGreaterEqual(len(task['hints']),2)
                        self.assertGreaterEqual(len(task['solution']),3)
                        types.add(spec['kind'])
                        if family=='root_rule_conditions':
                            a,operation,b=re.search(r'sqrt\(\((-?\d+)\)([*/])\((-?\d+)\)\)',prompt).groups()
                            a,b=int(a),int(b)
                            valid=a>=0 and (b>0 if operation=='/' else b>=0)
                            expected={'valid':'yes' if valid else 'no'}
                            self.assertEqual(json.loads(answer),expected)
                            self.assertTrue(function_answers.matches(answer,spec,answer))
                        elif family=='compare_signed_radicals':
                            left,right=re.search(r'A=(.+?) и B=(.+?)\. Введи',prompt).groups()
                            expected=comparison(oracle(left),oracle(right))
                            self.assertEqual(oracle(answer),{1:Q(expected)} if expected else {})
                            negative_comparisons+=expected<0;equal_comparisons+=expected==0;positive_comparisons+=expected>0
                            self.assertTrue(radical_answers.matches(answer,spec,answer))
                        else:
                            source=given_expression(family,prompt)
                            self.assertEqual(oracle(answer),oracle(source))
                            self.assertTrue(radical_answers.matches(answer,spec,answer))
                            self.assertFalse(radical_answers.matches('('+answer+')+1',spec,answer))
                            self.assertFalse(radical_answers.matches(source,spec,answer),'Original expression must not satisfy a required transformation form')
        self.assertEqual(len(seen),900)
        self.assertEqual(types,{'radical','function'})
        self.assertGreater(negative_comparisons,0);self.assertGreater(equal_comparisons,0);self.assertGreater(positive_comparisons,0)

    def test_required_forms_negative_signs_and_rationalization(self):
        for i in range(10):
            for j in range(10):
                t=course.factor_in_signed(i,j)
                source=given_expression('factor_in_signed',t['ru'])
                value=oracle(source)
                coefficient=next(iter(value.values()))
                self.assertEqual(t['answer'].startswith('-'),coefficient<0)
                if coefficient<0:
                    self.assertFalse(radical_answers.matches(t['answer'][1:],t['response'],t['answer']))
                t=course.factor_out_signed(i,j)
                self.assertTrue(all(c>0 for c in oracle(t['answer']).values()))
                self.assertFalse(radical_answers.matches('-('+t['answer']+')',t['response'],t['answer']))
        t=course.rationalize_binomial(1,2)
        # a=2,d=5,b=-3/2: the factorized numerator is a legitimate rationalization.
        self.assertTrue(radical_answers.matches('(-3/2)*(sqrt(5)+2)',t['response'],t['answer']))

    def test_lesson_explains_all_five_actions_and_limits(self):
        self.assertEqual({g['code'] for g in course.GOAL_EVIDENCE},
                         {'8.1.2.1','8.1.2.3','8.1.2.4','8.1.2.5','8.1.2.6'})
        text=json.dumps(course.BODY,ensure_ascii=False)
        for phrase in ('|a|','сопряж','отрицатель','неотрицатель','округлен','Вложенные'):
            self.assertIn(phrase,text)
        self.assertEqual(len(course.FAMILIES[course.TOPIC_ID]),9)
        self.assertEqual(len(course.LEVELS_BY_TOPIC[course.TOPIC_ID]),9)
        self.assertFalse(course.TOPICS[0]['satReady'])


if __name__=='__main__':unittest.main()
