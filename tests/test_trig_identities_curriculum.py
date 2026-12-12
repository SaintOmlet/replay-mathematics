"""All keys checked against separately derived textbook transformations."""
import ast
import json
import re
import unittest
from fractions import Fraction as Q

from backend import trig_identities_curriculum as course
from backend import trig_identities as trig
from backend import exact_radicals as exact
from backend import radical_answers


def same(first,second):
    a,b=trig.parse(first),trig.parse(second);budget=trig.Budget()
    return trig.pmul(a.numerator,b.denominator,budget)==trig.pmul(b.numerator,a.denominator,budget)


def individual_arguments(item):
    """Read the public expression/allowed argument condition, never its key."""
    response=item['response']
    if response.get('allowed_arguments'):return response['allowed_arguments']
    tree=ast.parse(response['source'].replace('^','**'),mode='eval')
    result=[]
    for call in ast.walk(tree):
        if isinstance(call,ast.Call) and isinstance(call.func,ast.Name) and call.func.id in ('sin','cos','tan','cot'):
            source=ast.unparse(call.args[0])
            if source not in result:result.append(source)
    return result


def new_formula_oracle(item,name):
    args=individual_arguments(item);source=item['response']['source']
    function='tan' if name.startswith('tangent') else 'cot'
    if name.endswith('addition'):
        a=next(value for value in args if 'x' in value and 'y' not in value)
        b=next(value for value in args if 'y' in value and 'x' not in value)
        tree=ast.parse(source.replace('^','**'),mode='eval')
        negative=any(isinstance(node,ast.UnaryOp) and isinstance(node.op,ast.USub) and isinstance(node.operand,ast.Constant) and node.operand.value==1 for node in ast.walk(tree))
        s=-1 if negative else 1;combined=f'({a})+({s})*({b})'
        # Independently use the sin/cos addition theorem, not the production
        # tangent/cotangent numerator/denominator generation helper.
        sine=f'sin({a})*cos({b})+({s})*cos({a})*sin({b})'
        cosine=f'cos({a})*cos({b})-({s})*sin({a})*sin({b})'
        expected=f'({sine})/({cosine})' if function=='tan' else f'({cosine})/({sine})'
        pole='cos' if function=='tan' else 'sin'
        return expected,f'{pole}({a})!=0;{pole}({b})!=0;{pole}({combined})!=0'
    a=args[0]
    if name.endswith('double'):
        expected=f'2*sin({a})*cos({a})/(cos({a})^2-sin({a})^2)' if function=='tan' else f'(cos({a})^2-sin({a})^2)/(2*sin({a})*cos({a}))'
        domain=f'cos({a})!=0;cos(2*({a}))!=0' if function=='tan' else f'sin({a})!=0;cos({a})!=0'
        return expected,domain
    self_tree=ast.parse(source.replace('^','**'),mode='eval').body
    # The visible integer factor multiplies the numerator. It is the
    # leftmost number in the source, independent of the hidden answer.
    coefficient=Q(re.match(r'(\d+)\*',source)[1]);half=f'({a})/2'
    expected=f'{coefficient}*sin({a})/(1+cos({a}))' if function=='tan' else f'{coefficient}*sin({a})/(1-cos({a}))'
    denominator=self_tree.right
    domain=f'sin({a})!=0' if isinstance(denominator,ast.Call) else f'{"cos" if isinstance(denominator.op,ast.Add) else "sin"}({half})!=0'
    return expected,domain


class TrigCurriculum(unittest.TestCase):
    def test_all_keys_from_given_sources_not_generator_helpers(self):
        seen=set();reduction_cases=set();half_signs=set();product_types=set()
        # Preserve the independent oracle for the 19 original application families;
        # authored derivation certificates have a separate per-step oracle.
        for family in course.FAMILIES[course.TOPIC_ID][:19]:
            for i in range(10):
                for j in range(10):
                    item=family(i,j);kind=item['response']['kind'];name=family.__name__
                    with self.subTest(family=name,i=i,j=j):
                        self.assertNotIn((item['ru'],item['answer']),seen);seen.add((item['ru'],item['answer']))
                        self.assertGreaterEqual(len(item['hints']),2);self.assertGreaterEqual(len(item['solution']),3)
                        if kind=='radical':
                            cosine=Q(re.search(r'cos\(alpha\)=(-?\d+/\d+|-?\d+)',item['ru'])[1])
                            quadrant=int(re.search(r'\((\d+)\*pi/2;',item['ru'])[1])
                            function=re.search(r'значение (sin|cos|tan|cot)\(alpha/2\)',item['ru'])[1]
                            sign=(1,1,-1,-1)[quadrant] if function=='sin' else (1,-1,-1,1)[quadrant] if function=='cos' else (1,-1,1,-1)[quadrant]
                            value=exact.parse(item['answer']);self.assertEqual(exact.sign(value),sign)
                            square=(1-cosine)/2 if function=='sin' else (1+cosine)/2 if function=='cos' else (1-cosine)/(1+cosine) if function=='tan' else (1+cosine)/(1-cosine)
                            self.assertEqual(value*value,exact.rational(square))
                            self.assertTrue(radical_answers.matches(item['answer'],item['response'],item['answer']))
                            self.assertFalse(radical_answers.matches('-('+item['answer']+')',item['response'],item['answer']))
                            half_signs.add((function,quadrant))
                            continue
                        source=item['response']['source'];actual=json.loads(item['answer'])
                        if name=='reduction_all':
                            coefficient,function,k,s=re.fullmatch(r'\(([^)]+)\)\*(sin|cos|tan|cot)\(\((\d+)\)\*pi/2\+\((-?\d+)\)\*x\)',source).groups()
                            coefficient=Q(coefficient);quarter=int(k)%4;s=int(s)
                            # Independent quarter-turn rotation of (cos x,sin x),
                            # then form tangent/cotangent as the correct ratio.
                            c0=(1,0,-1,0)[quarter];s0=(0,1,0,-1)[quarter]
                            sine=(s*c0,'sin') if c0 else (s0,'cos')
                            cosine=(c0,'cos') if c0 else (-s*s0,'sin')
                            def term(pair):return f'({pair[0]})*{pair[1]}(x)'
                            if function in ('sin','cos'):
                                expected=f'({coefficient})*({term(sine if function=="sin" else cosine)})';domain='all'
                            else:
                                numerator,denominator=(sine,cosine) if function=='tan' else (cosine,sine)
                                expected=f'({coefficient})*({term(numerator)})/({term(denominator)})'
                                domain=denominator[1]+'(x)!=0'
                            reduction_cases.add((function,quarter,s))
                        elif name in ('sine_addition','cosine_addition'):
                            function,p,s,q=re.fullmatch(r'(sin|cos)\((\d+)\*x\+\((-?\d+)\)\*(\d+)\*y\)',source).groups()
                            if function=='sin':expected=f'sin({p}*x)*cos({q}*y)+({s})*cos({p}*x)*sin({q}*y)'
                            else:expected=f'cos({p}*x)*cos({q}*y)-({s})*sin({p}*x)*sin({q}*y)'
                            domain='all'
                        elif name=='double_angle':
                            c,function,twice=re.fullmatch(r'(\d+)\*(sin|cos)\((\d+)\*x\)',source).groups();c=int(c);p=Q(int(twice),2)
                            expected=f'{2*c}*sin(({p})*x)*cos(({p})*x)' if function=='sin' else f'{c}*(1-2*sin(({p})*x)^2)';domain='all'
                        elif name=='half_angle_squared':
                            c,function=re.fullmatch(r'(\d+)\*(sin|cos)\(x/2\)\^2',source).groups();op='-' if function=='sin' else '+'
                            expected=f'{c}*(1{op}cos(x))/2';domain='all'
                        elif name in ('sum_to_product_sine','sum_to_product_cosine'):
                            function,p,s,q=re.fullmatch(r'(sin|cos)\((\d+)\*x\)\+\((-?\d+)\)\*(?:sin|cos)\((\d+)\*y\)',source).groups()
                            u=f'({p}*x+{q}*y)/2';v=f'({p}*x-{q}*y)/2'
                            if function=='sin':expected=f'2*sin({u})*cos({v})' if s=='1' else f'2*cos({u})*sin({v})'
                            else:expected=f'2*cos({u})*cos({v})' if s=='1' else f'-2*sin({u})*sin({v})'
                            domain='all'
                        elif name=='product_to_sum':
                            f,p,g,q=re.fullmatch(r'2\*(sin|cos)\((\d+)\*x\)\*(sin|cos)\((\d+)\*y\)',source).groups();product_types.add((f,g))
                            if (f,g)==('sin','cos'):expected=f'sin({p}*x+{q}*y)+sin({p}*x-{q}*y)'
                            elif (f,g)==('cos','cos'):expected=f'cos({p}*x+{q}*y)+cos({p}*x-{q}*y)'
                            else:expected=f'cos({p}*x-{q}*y)-cos({p}*x+{q}*y)'
                            domain='all'
                        elif name.startswith(('tangent_','cotangent_')):
                            expected,domain=new_formula_oracle(item,name)
                            if item['response'].get('assumptions'):
                                self.assertIn(item['response']['assumptions'],item['ru'])
                        else:
                            self.assertEqual(name,'rational_cancellation')
                            if '(1-cos' in source:
                                c,p=re.fullmatch(r'(\d+)\*\(1-cos\((\d+)\*x\)\^2\)/sin\(\d+\*x\)',source).groups();expected=f'{c}*sin({p}*x)';domain=f'sin({p}*x)!=0'
                            elif 'tan(' in source:
                                c,p=re.match(r'(\d+)\*\(tan\((\d+)\*x\)',source).groups();expected=c;domain=f'sin({p}*x)!=0;cos({p}*x)!=0'
                            else:
                                c,twice,p=re.fullmatch(r'(\d+)\*sin\((\d+)\*x\)/\(2\*cos\((\d+)\*x\)\)',source).groups()
                                self.assertEqual(int(twice),2*int(p));expected=f'{c}*sin({p}*x)';domain=f'cos({p}*x)!=0'
                        self.assertTrue(same(actual['expression'],expected))
                        self.assertTrue(trig.domain_equal(trig.parse_restrictions(actual['restrictions']),trig.parse_restrictions(domain)))
                        self.assertTrue(trig.matches(item['answer'],item['response'],item['answer']))
                        unchanged=json.dumps({'expression':source,'restrictions':actual['restrictions']})
                        self.assertFalse(trig.matches(unchanged,item['response'],item['answer']),'Required action cannot be skipped')
                        wrong=json.dumps({'expression':'('+actual['expression']+')+1','restrictions':actual['restrictions']})
                        self.assertFalse(trig.matches(wrong,item['response'],item['answer']))
                        if domain!='all':
                            widened=json.dumps({'expression':actual['expression'],'restrictions':'all'})
                            self.assertFalse(trig.matches(widened,item['response'],item['answer']))
        self.assertEqual(len(seen),1900)
        self.assertEqual(reduction_cases,{(f,q,s) for f in ('sin','cos','tan','cot') for q in range(4) for s in (-1,1)})
        self.assertEqual(half_signs,{(f,q) for f in ('sin','cos','tan','cot') for q in range(4)})
        self.assertEqual(product_types,{('sin','cos'),('cos','cos'),('sin','sin')})

    def test_honest_coverage_and_theory(self):
        statuses={row['code']:row['status'] for row in course.GOAL_EVIDENCE}
        self.assertEqual(statuses,{'9.2.4.3':'F','9.2.4.4':'F','9.2.4.7':'F','9.2.4.8':'F'})
        text=json.dumps(course.BODY,ensure_ascii=False)
        for phrase in ('ОДЗ','сопряж','четверт','знаменател','pi/12','ограниченный'):
            self.assertIn(phrase,text)
        self.assertFalse(course.TOPICS[0]['satReady'])


if __name__=='__main__':unittest.main()
