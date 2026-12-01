"""Verify every exact root/set against public equations and independent cells."""
import ast
from functools import cmp_to_key
from fractions import Fraction as Q
from math import inf
import re
import unittest
from backend import irrational_curriculum as bank,exact_radicals as exact

def expression(source):
    return ast.parse(re.sub(r'\|([^|]+)\|',r'abs(\1)',source).replace('^','**'),mode='eval').body

def evaluate(tree,x):
    if isinstance(tree,str):tree=expression(tree)
    if isinstance(tree,ast.Constant):return exact.rational(Q(str(tree.value)))
    if isinstance(tree,ast.Name) and tree.id=='x':return x
    if isinstance(tree,ast.UnaryOp):
        value=evaluate(tree.operand,x);return -value if isinstance(tree.op,ast.USub) else value
    if isinstance(tree,ast.Call) and isinstance(tree.func,ast.Name) and tree.func.id=='abs':
        value=evaluate(tree.args[0],x);return -value if exact.sign(value)<0 else value
    if isinstance(tree,ast.BinOp):
        a,b=evaluate(tree.left,x),evaluate(tree.right,x)
        if isinstance(tree.op,ast.Add):return a+b
        if isinstance(tree.op,ast.Sub):return a-b
        if isinstance(tree.op,ast.Mult):return a*b
        if isinstance(tree.op,ast.Div):return a/b
        if isinstance(tree.op,ast.Pow):return a**int(b.as_fraction())
    raise AssertionError(ast.dump(tree))

def quadratic_roots(tree):
    zero=evaluate(tree,exact.rational(0)).as_fraction()
    positive=evaluate(tree,exact.rational(1)).as_fraction()
    negative=evaluate(tree,exact.rational(-1)).as_fraction()
    a,b,c=(positive+negative-2*zero)/2,(positive-negative)/2,zero
    if not a:return [] if not b else [exact.rational(-c/b)]
    d=b*b-4*a*c
    return [] if d<0 else list({(-b-exact.sqrt(d))/(2*a),(-b+exact.sqrt(d))/(2*a)})

def compare(a,b):
    if isinstance(a,float):return 0 if a==b else -1 if a==-inf else 1
    if isinstance(b,float):return 1 if b==-inf else -1
    return exact.compare(a,b)

def number(text):
    if text in ('-inf','+inf'):return -inf if text=='-inf' else inf
    return exact.parse(text)

def raw_parts(raw):
    if raw=='∅':return []
    if raw.casefold()=='r':return [(-inf,inf,False,False)]
    result=[]
    for part in raw.split(' U '):
        if part.startswith('{'):
            for token in part[1:-1].split(';'):
                x=number(token);result.append((x,x,True,True))
        else:
            a,b=part[1:-1].split(';')
            result.append((number(a),number(b),part[0]=='[',part[-1]==']'))
    return result

def member(parts,x):
    return any((compare(x,a)>0 or cl and compare(x,a)==0) and
               (compare(x,b)<0 or cr and compare(x,b)==0) for a,b,cl,cr in parts)

def test_sign(value,operation):
    sign=exact.sign(value)
    return {'<':sign<0,'<=':sign<=0,'>':sign>0,'>=':sign>=0}[operation]

def radial_candidates(prompt):
    values=[]
    for h,d in re.findall(r'\(x-\(([-\d/]+)\)\)\^2-\(([-\d/]+)\)',prompt):
        if Q(d)>=0:values.extend((Q(h)-exact.sqrt(Q(d)),Q(h)+exact.sqrt(Q(d))))
    return values

class IrrationalContent(unittest.TestCase):
    def test_all_1300_root_and_interval_answers_from_original_conditions(self):
        prompts=set()
        for family in bank.FAMILIES[bank.TOPIC_ID]:
            name=family.__name__
            for i in range(10):
                for j in range(10):
                    q=family(i,j);prompt=q['ru']
                    self.assertNotIn(prompt,prompts);prompts.add(prompt)
                    with self.subTest(family=name,i=i,j=j):
                        if q['response']['kind']=='algebraic_roots':self.check_roots(name,prompt,q['answer'])
                        else:self.check_intervals(name,prompt,q['answer'])
        self.assertEqual(len(prompts),1300)

    def check_roots(self,name,prompt,answer):
        if name=='quadratic_all_roots':
            source=re.search(r'уравнение (.+?)=0\.',prompt)[1]
            expected=quadratic_roots(source)
        elif name=='absolute_quadratic_roots':
            h,d,e=map(Q,re.search(r'\|\(x-\(([-\d/]+)\)\)\^2-\(([-\d/]+)\)\|=([-\d/]+)',prompt).groups())
            expected=[]
            if e>=0:
                for radicand in (d+e,d-e):
                    if radicand>=0:expected.extend((h-exact.sqrt(radicand),h+exact.sqrt(radicand)))
        elif name in ('biquadratic_filtered','modulus_substitution'):
            source=re.search(r'уравнение (.+?)=0\.',prompt)[1]
            h=Q(re.search(r'x-\(([-\d/]+)\)',source)[1]);c=evaluate(source,exact.rational(h)).as_fraction()
            b=evaluate(source,exact.rational(h+1)).as_fraction()-c-1
            discriminant=b*b-4*c
            ts=[] if discriminant<0 else {(-b-exact.sqrt(discriminant))/2,(-b+exact.sqrt(discriminant))/2}
            expected=[]
            for t in ts:
                if exact.sign(t)>=0:
                    r=exact.sqrt(t.as_fraction()) if name=='biquadratic_filtered' else t
                    expected.extend((h-r,h+r))
        elif name=='reciprocal_substitution':
            s=Q(re.search(r'x\+1/x=([-\d/]+)',prompt)[1])
            expected=quadratic_roots(f'x^2-({s})*x+1')
        else:
            source=re.search(r'уравнение (.+?)=0\.',prompt)[1];expected=[]
            for candidate in radial_candidates(prompt):
                try:
                    if evaluate(source,candidate).is_zero:expected.append(candidate)
                except ValueError:pass
        actual=[] if answer=='∅' else [exact.parse(token) for token in answer.split(';')]
        self.assertEqual(len(actual),len(set(actual)))
        self.assertEqual(set(actual),set(expected))

    def check_intervals(self,name,prompt,answer):
        critical=[]
        if name=='linear_quadratic_intersection':
            source,op,linear,cut=re.search(r'одновременно (.+?) (<=|>=|<|>) 0 и x (<=|>=|<|>) ([-\d/]+)\.',prompt).groups()
            cutoff=exact.rational(Q(cut));critical=quadratic_roots(source)+[cutoff]
            predicate=lambda x:test_sign(evaluate(source,x),op) and test_sign(x-cutoff,linear)
        elif name in ('quadratic_intersection','quadratic_union'):
            source,op,join,other,op2=re.search(r'все x: (.+?) (<=|>=|<|>) 0 (и одновременно \(система\)|или \(совокупность\)) (.+?) (<=|>=|<|>) 0\.',prompt).groups()
            critical=quadratic_roots(source)+quadratic_roots(other)
            predicate=lambda x:(test_sign(evaluate(source,x),op) or test_sign(evaluate(other,x),op2)) if 'совокупность' in join else (test_sign(evaluate(source,x),op) and test_sign(evaluate(other,x),op2))
        else:
            source,op=re.search(r'неравенств[оа] (.+?) (<=|>=|<|>) 0\.',prompt).groups()
            tree=expression(source)
            if name=='rational_inequality_poles':critical=quadratic_roots(tree.left)+quadratic_roots(tree.right)
            elif name=='rational_cancelled_poles':critical=radial_candidates(prompt)
            else:critical=quadratic_roots(tree)
            predicate=lambda x:test_sign(evaluate(tree,x),op)
        parts=raw_parts(answer)
        critical+=list(value for row in parts for value in row[:2] if not isinstance(value,float))
        ordered=sorted(set(critical),key=cmp_to_key(exact.compare))
        probes=list(ordered)
        probes.extend((a+b)/2 for a,b in zip(ordered,ordered[1:]))
        probes.extend((ordered[0]-1,ordered[-1]+1) if ordered else (exact.rational(0),))
        for value in probes:
            try:expected=predicate(value)
            except ValueError:expected=False
            self.assertEqual(member(parts,value),expected,(name,prompt,answer,exact.format(value)))

if __name__=='__main__':unittest.main()
