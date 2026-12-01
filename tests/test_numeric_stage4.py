"""Prompt-derived exact oracles for power, scientific and sequence practice."""

import ast
import json
import re
import tempfile
import unittest
from fractions import Fraction as Q

from backend import numeric_stage4 as bank
from backend.grading import structured_matches
from backend.solution_sets import parse_intervals,parse_roots


def every(family):
    for i in range(10):
        for j in range(10):
            yield family(i,j)


def evaluate(text,x=0):
    def visit(node):
        if isinstance(node,ast.Constant):return Q(str(node.value))
        if isinstance(node,ast.Name) and node.id=='x':return Q(x)
        if isinstance(node,ast.UnaryOp):return -visit(node.operand) if isinstance(node.op,ast.USub) else visit(node.operand)
        if isinstance(node,ast.BinOp):
            a,b=visit(node.left),visit(node.right)
            if isinstance(node.op,ast.Add):return a+b
            if isinstance(node.op,ast.Sub):return a-b
            if isinstance(node.op,ast.Mult):return a*b
            if isinstance(node.op,ast.Div):return a/b
            if isinstance(node.op,ast.Pow):return a**int(b)
        raise AssertionError(ast.dump(node))
    return visit(ast.parse(text.replace('^','**'),mode='eval').body)


def polynomial(text):
    def clean(value):return {p:c for p,c in value.items() if c}
    def add(a,b):return clean({p:a.get(p,Q(0))+b.get(p,Q(0)) for p in set(a)|set(b)})
    def multiply(a,b):
        result={}
        for p,c in a.items():
            for q,d in b.items():result[p+q]=result.get(p+q,Q(0))+c*d
        return clean(result)
    def visit(node):
        if isinstance(node,ast.Constant):return clean({0:Q(str(node.value))})
        if isinstance(node,ast.Name) and node.id=='x':return {1:Q(1)}
        if isinstance(node,ast.UnaryOp):
            value=visit(node.operand)
            return {p:-c for p,c in value.items()} if isinstance(node.op,ast.USub) else value
        if isinstance(node,ast.BinOp):
            a,b=visit(node.left),visit(node.right)
            if isinstance(node.op,ast.Add):return add(a,b)
            if isinstance(node.op,ast.Sub):return add(a,{p:-c for p,c in b.items()})
            if isinstance(node.op,ast.Mult):return multiply(a,b)
            if isinstance(node.op,ast.Div):
                assert set(b)=={0};return clean({p:c/b[0] for p,c in a.items()})
            if isinstance(node.op,ast.Pow):
                assert set(b)<={0};power=int(b.get(0,Q(0)));assert power>=0
                result={0:Q(1)}
                for _ in range(power):result=multiply(result,a)
                return result
        raise AssertionError(ast.dump(node))
    return visit(ast.parse(text.replace('^','**'),mode='eval').body)


def coefficients(a,b,degree):
    """Repeated multiplication, deliberately independent of binomial comb()."""
    result=[Q(1)]
    for _ in range(degree):
        out=[Q(0)]*(len(result)+1)
        for k,value in enumerate(result):out[k]+=b*value;out[k+1]+=a*value
        result=out
    return result


def answer(task):return json.loads(task['answer'])


class NumericStage4Tests(unittest.TestCase):
    def test_all_1500_tasks_are_unique_deterministic_bounded_and_gradable(self):
        prompts=set();total=0
        self.assertEqual(len(bank.TOPICS),4)
        for topic in bank.TOPICS:
            self.assertFalse(topic['satReady'])
            self.assertEqual(len(bank.FAMILIES[topic['id']]),len(bank.LEVELS_BY_TOPIC[topic['id']]))
            lesson=topic['lesson']
            self.assertGreaterEqual(len(lesson['theory']),4)
            self.assertGreaterEqual(len(lesson['examples']),2)
            self.assertTrue(all(len(example['steps'])>=3 for example in lesson['examples']))
            for family in bank.FAMILIES[topic['id']]:
                for i in range(10):
                    for j in range(10):
                        task=family(i,j)
                        self.assertEqual(task,family(i,j))
                        normalized=' '.join(task['ru'].split())
                        self.assertNotIn(normalized,prompts,(family.__name__,i,j))
                        prompts.add(normalized);total+=1
                        json.dumps(task,allow_nan=False)
                        self.assertTrue(structured_matches(task['answer'],task['response'],task['answer']))
                        self.assertEqual(len(task['hints']),2)
                        self.assertNotEqual(*task['hints'])
                        self.assertGreaterEqual(len(task['solution']),3)
                        self.assertNotIn('answer',task['response'])
                        self.assertLessEqual(len(task['answer']),512)
        self.assertEqual(total,1500)

    def test_power_defined_distinguishes_undefined_from_zero_and_computes_control(self):
        cases=set()
        for task in every(bank.power_defined):
            base,exponent=map(Q,re.search(r'степень \(([^)]+)\)\^\(([^)]+)\)',task['ru']).groups())
            control,power=map(Q,re.search(r'контрольную степень \(([^)]+)\)\^\(([^)]+)\)',task['ru']).groups())
            self.assertEqual(exponent.denominator,1)
            defined=base!=0 or exponent>0
            value=answer(task)
            self.assertEqual(value['status'],'defined' if defined else 'undefined')
            self.assertEqual(parse_roots(value['value']),(base**int(exponent),) if defined else ())
            self.assertEqual(parse_roots(value['comparison']),(control**int(power),))
            cases.add((base==0,sign(exponent)))
            if not defined:
                wrong=dict(value,value='{0}')
                self.assertFalse(structured_matches(json.dumps(wrong),task['response'],task['answer']))
        self.assertTrue({(True,-1),(True,0),(True,1),(False,-1),(False,0),(False,1)}<=cases)

    def test_reverse_power_finds_all_integer_exponents_and_detects_absence(self):
        impossible=negative=reciprocal=False
        for task in every(bank.recover_integer_exponent):
            target,base=map(Q,re.search(r'число ([-\d/]+) в виде \(([^)]+)\)\^m',task['ru']).groups())
            self.assertNotIn(abs(base),(0,1))
            magnitude=max(abs(base),1/abs(base))
            # This proves no exponent outside the finite search can match the
            # magnitude, rather than silently assuming an arbitrary search cap.
            self.assertLess(abs(target),magnitude**32)
            self.assertGreater(abs(target),magnitude**-32)
            expected=tuple(Q(k) for k in range(-31,32) if base**k==target)
            self.assertEqual(parse_roots(answer(task)['exponents']),expected)
            impossible|=not expected;negative|=base<0;reciprocal|=abs(base)<1
        self.assertTrue(impossible and negative and reciprocal)

    def test_mixed_powers_and_full_domain_use_original_conditions(self):
        for task in every(bank.mixed_integer_powers):
            expression=task['ru'].split('Вычисли точно ',1)[1].split('. Введи',1)[0]
            self.assertEqual(Q(task['answer']),evaluate(expression))
        same=distinct=False
        for task in every(bank.power_domain):
            first,second,power=map(int,re.search(r'\(x-\((-?\d+)\)\)\^0\+\(x-\((-?\d+)\)\)\^\(-([0-9]+)\)',task['ru']).groups())
            proposed=parse_intervals(answer(task)['domain'])
            for x in {Q(first),Q(second),Q(first)-Q(1,3),Q(first)+Q(1,3),Q(second)-Q(1,3),Q(second)+Q(1,3),Q(-100),Q(100)}:
                self.assertEqual(member(proposed,x),x!=first and x!=second)
            self.assertEqual(len(proposed),2 if first==second else 3)
            same|=first==second;distinct|=first!=second
        self.assertTrue(same and distinct)

    def assert_scientific(self,task,expected):
        values=answer(task);c,order=Q(values['mantissa']),Q(values['order'])
        self.assertEqual(order.denominator,1)
        self.assertEqual(c*Q(10)**int(order),expected)
        if expected:self.assertTrue(1<=abs(c)<10)
        else:self.assertEqual((c,order),(0,0))
        # Equal numerical values in a non-normalized pair must not receive credit.
        if expected:
            wrong=dict(values,mantissa=str(c*10),order=str(order-1))
            self.assertFalse(structured_matches(json.dumps(wrong),task['response'],task['answer']))

    def test_scientific_all_operations_are_exact_and_normalized(self):
        negative=zero=changed_order=False
        for task in every(bank.scientific_normalize):
            c,p=map(Q,re.search(r'записью \(([^)]+)\)·10\^\(([^)]+)\)',task['ru']).groups())
            value=c*Q(10)**int(p)
            self.assert_scientific(task,value)
            negative|=value<0;zero|=value==0;changed_order|=Q(answer(task)['order'])!=p
        for task in every(bank.scientific_add_subtract):
            a,p,operator,b,q=re.search(r'Вычисли \(([^)]+)\)·10\^\(([^)]+)\) (−|\+) \(([^)]+)\)·10\^\(([^)]+)\)',task['ru']).groups()
            value=Q(a)*Q(10)**int(p)+(1 if operator=='+' else -1)*Q(b)*Q(10)**int(q)
            self.assert_scientific(task,value);zero|=value==0;negative|=value<0
        for task in every(bank.scientific_multiply_divide):
            a,p,operator,b,q=re.search(r'Вычисли \(([^)]+)\)·10\^\(([^)]+)\) (разделить на|умножить на) \(([^)]+)\)·10\^\(([^)]+)\)',task['ru']).groups()
            left,right=Q(a)*Q(10)**int(p),Q(b)*Q(10)**int(q)
            self.assert_scientific(task,left/right if operator=='разделить на' else left*right)
        self.assertTrue(negative and zero and changed_order)

    def test_unit_powers_and_models_are_derived_from_prompts(self):
        si={'мм':Q(1,1000),'см':Q(1,100),'м':Q(1),'км':Q(1000),'г':Q(1,1000),'кг':Q(1)}
        dimensions=set();directions=set()
        for task in every(bank.scientific_units):
            value,source,target=re.search(r'величину ([-\d/]+) (\S+) в (\S+) и',task['ru']).groups()
            dimension=3 if source.endswith('³') else 2 if source.endswith('²') else 1
            coefficient=(si[source.rstrip('²³')]/si[target.rstrip('²³')])**dimension
            self.assert_scientific(task,Q(value)*coefficient)
            dimensions.add(dimension);directions.add(sign(coefficient-1))
        self.assertEqual(dimensions,{1,2,3});self.assertEqual(directions,{-1,1})
        seen=set()
        for task in every(bank.scientific_model):
            prompt=task['ru'];values=answer(task)
            if 'скоростью' in prompt:
                x,factor=map(Q,re.search(r'скоростью ([-\d/]+) м/с в течение ([-\d/]+) с',prompt).groups())
                expected=x*factor;unit='m';rule=lambda v:v*factor
            elif 'масса одной частицы' in prompt:
                x,count=map(Q,re.search(r'частицы ([-\d/]+) кг, взято ([-\d/]+) одинаковых',prompt).groups())
                expected=x*count;unit='kg';rule=lambda v:v*count
            else:
                x,volume=map(Q,re.search(r'масса образца ([-\d/]+) кг, его объём ([-\d/]+) м³',prompt).groups())
                expected=x/volume;unit='density';rule=lambda v:v/volume
            self.assert_scientific(task,expected);self.assertEqual(values['unit'],unit);seen.add(unit)
            for v in (Q(1),Q(2,3),Q(5)):
                self.assertEqual(evaluate(values['model'],v),rule(v))
        self.assertEqual(seen,{'m','kg','density'})

    def test_binomial_all_coefficients_and_properties_use_independent_convolution(self):
        degrees=set();zero=False;negative=False
        for family in (bank.binomial_expansion,bank.binomial_term_properties):
            for task in every(family):
                a,b,degree=map(int,re.search(r'\(\((-?\d+)\)\*x\+\((-?\d+)\)\)\^(\d+)',task['ru']).groups())
                expected=coefficients(a,b,degree)
                degrees.add(degree);zero|=any(not value for value in expected);negative|=any(value<0 for value in expected)
                if family is bank.binomial_expansion:
                    self.assertEqual(polynomial(task['answer']),{k:c for k,c in enumerate(expected) if c})
                    if a and b:
                        self.assertFalse(structured_matches(f'(({a})*x+({b}))^{degree}',task['response'],task['answer']))
                else:
                    k=int(re.search(r'коэффициент при x\^(\d+)',task['ru'])[1])
                    values=answer(task)
                    self.assertEqual(Q(values['coefficient']),expected[k])
                    self.assertEqual(polynomial(values['term']),{k:expected[k]} if expected[k] else {})
                    self.assertEqual(Q(values['sum']),sum(expected))
                    self.assertEqual(Q(values['alternating']),sum(value*((-1)**p) for p,value in enumerate(expected)))
        self.assertEqual(degrees,{2,3,4,5,6});self.assertTrue(zero and negative)

    def test_recursive_sequences_use_initial_condition_and_each_index(self):
        multipliers=set();inhomogeneous=False
        for task in every(bank.recursive_sequence):
            first,p,q,t=map(Q,re.search(r'a₁=([-\d/]+), a_\(n\+1\)=\(([-\d/]+)\)\*a_n\+\(([-\d/]+)\)\*n\+\(([-\d/]+)\)',task['ru']).groups())
            current=first;values=answer(task)
            for index in range(1,5):
                current=p*current+q*index+t
                self.assertEqual(Q(values[f'a{index+1}']),current)
            self.assertEqual(values['mode'],'recursive')
            multipliers.add(p);inhomogeneous|=bool(q)
        self.assertEqual(multipliers,{-1,0,1,2});self.assertTrue(inhomogeneous)

    def test_explicit_verbal_and_recursive_general_formulas_match_all_indices(self):
        for task in every(bank.explicit_sequence_increment):
            a,b,c=map(Q,re.search(r'a_n=\(([-\d/]+)\)\*n\^2\+\(([-\d/]+)\)\*n\+\(([-\d/]+)\)',task['ru']).groups())
            values=answer(task)
            self.assertEqual(Q(values['first']),a+b+c)
            self.assertEqual(Q(values['a4']),16*a+4*b+c)
            self.assertEqual(values['mode'],'explicit')
            actual=polynomial(values['increment'])
            self.assertEqual(actual,{p:v for p,v in {1:2*a,0:a+b}.items() if v})
        for task in every(bank.verbal_sequence_formula):
            shift,constant=map(int,re.search(r'прибавь (-?\d+), результат возведи в квадрат, затем прибавь (-?\d+)',task['ru']).groups())
            index=int(re.search(r'член с номером (\d+)',task['ru'])[1]);values=answer(task)
            self.assertEqual(polynomial(values['formula']),{p:v for p,v in {2:Q(1),1:Q(2*shift),0:Q(shift*shift+constant)}.items() if v})
            self.assertEqual(Q(values['first']),(1+shift)**2+constant)
            self.assertEqual(Q(values['indexed']),(index+shift)**2+constant)
            self.assertEqual(values['mode'],'verbal')
        slopes=set()
        for task in every(bank.arithmetic_recursive_formula):
            first,d=map(int,re.search(r'a₁=(-?\d+), a_\(n\+1\)=a_n\+\((-?\d+)\)',task['ru']).groups())
            index=int(re.search(r'найди a_(\d+)',task['ru'])[1]);values=answer(task)
            self.assertEqual(polynomial(values['formula']),{p:v for p,v in {1:Q(d),0:Q(first-d)}.items() if v})
            self.assertEqual(Q(values['indexed']),first+(index-1)*d)
            slopes.add(sign(d))
        self.assertEqual(slopes,{-1,0,1})

    def test_registered_topics_have_valid_prerequisites_and_can_complete_sessions(self):
        from backend.curriculum import TOPIC_BY_ID,generate
        from backend.storage import StudyStore
        with tempfile.TemporaryDirectory() as folder:
            store=StudyStore(folder)
            for topic in bank.TOPICS:
                registered=TOPIC_BY_ID[topic['id']]
                self.assertEqual(registered['variants'],len(bank.FAMILIES[topic['id']])*100)
                for required in registered['prerequisites']:
                    self.assertIn(required,TOPIC_BY_ID)
                    self.assertLessEqual(TOPIC_BY_ID[required]['grade'],topic['grade'])
                for index in range(len(bank.FAMILIES[topic['id']])):
                    seed=index*100+56
                    raw=generate(topic['id'],seed)
                    state=store.start({'mode':'practice','count':1,'problemId':f"{topic['id']}:{seed}"})
                    self.assertNotIn('answer',state['question'])
                    self.assertNotIn('solution',state['question'])
                    result=store.access(state['id'],'answer',{'index':0,'answer':raw['answer']})
                    self.assertTrue(result['feedback']['correct'],(topic['id'],index))
                    self.assertTrue(result['feedback']['solution'])


def sign(value):return (value>0)-(value<0)


def member(components,value):
    return any((value>left or value==left and cl) and (value<right or value==right and cr) for left,right,cl,cr in components)


if __name__=='__main__':unittest.main()
