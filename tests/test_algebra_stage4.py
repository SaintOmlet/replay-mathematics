"""Independent symbolic oracles for all 2000 polynomial/rational exercises."""
import ast
import json
import re
import tempfile
import unittest
from fractions import Fraction as Q
from math import isqrt

from backend import algebra_stage4 as bank
from backend.grading import structured_matches
from backend.solution_sets import parse_roots


ONE={(0,0):Q(1)}


def clean(poly):return {power:value for power,value in poly.items() if value}


def add(a,b):return clean({power:a.get(power,Q(0))+b.get(power,Q(0)) for power in set(a)|set(b)})


def multiply(a,b):
    result={}
    for p,c in a.items():
        for q,d in b.items():
            power=tuple(x+y for x,y in zip(p,q));result[power]=result.get(power,Q(0))+c*d
    return clean(result)


def power(poly,n):
    result=ONE
    for _ in range(n):result=multiply(result,poly)
    return result


def rational(raw):
    """Independent AST polynomial ring, returning numerator/denominator."""
    def visit(node):
        if isinstance(node,ast.Constant):return clean({(0,0):Q(str(node.value))}),ONE
        if isinstance(node,ast.Name) and node.id in ('x','y'):return {(1,0) if node.id=='x' else (0,1):Q(1)},ONE
        if isinstance(node,ast.UnaryOp):
            a,b=visit(node.operand);return ({p:-c for p,c in a.items()} if isinstance(node.op,ast.USub) else a),b
        if isinstance(node,ast.BinOp):
            a,b=visit(node.left);c,d=visit(node.right)
            if isinstance(node.op,ast.Add):return add(multiply(a,d),multiply(c,b)),multiply(b,d)
            if isinstance(node.op,ast.Sub):return add(multiply(a,d),{p:-v for p,v in multiply(c,b).items()}),multiply(b,d)
            if isinstance(node.op,ast.Mult):return multiply(a,c),multiply(b,d)
            if isinstance(node.op,ast.Div):return multiply(a,d),multiply(b,c)
            if isinstance(node.op,ast.Pow):
                assert set(c)<={(0,0)} and set(d)=={(0,0)}
                exponent=c.get((0,0),Q(0))/d[(0,0)];assert exponent.denominator==1
                exponent=int(exponent)
                return (power(a,exponent),power(b,exponent)) if exponent>=0 else (power(b,-exponent),power(a,-exponent))
        raise AssertionError(ast.dump(node))
    return visit(ast.parse(raw.replace('^','**'),mode='eval').body)


def equal(a,b):return multiply(a[0],b[1])==multiply(b[0],a[1])


def simple_zeros(polynomial):
    """Author denominators factor into rational linear/quadratic pieces."""
    assert all(p[1]==0 for p in polynomial)
    values={p[0]:c for p,c in polynomial.items() if c}
    if not values:raise AssertionError('identically zero author denominator')
    degree=max(values)
    if not degree:return set()
    if degree==1:return {-values.get(0,Q(0))/values[1]}
    assert degree==2,polynomial
    a,b,c=values[2],values.get(1,Q(0)),values.get(0,Q(0));disc=b*b-4*a*c
    if disc<0:return set()
    num,den=isqrt(disc.numerator),isqrt(disc.denominator)
    assert num*num==disc.numerator and den*den==disc.denominator
    root=Q(num,den)
    return {(-b-root)/(2*a),(-b+root)/(2*a)}


def source_exclusions(raw):
    excluded=set()
    def visit(node):
        if not isinstance(node,ast.BinOp):
            if isinstance(node,ast.UnaryOp):visit(node.operand)
            return
        visit(node.left);visit(node.right)
        if isinstance(node.op,ast.Div):excluded.update(simple_zeros(rational(ast.unparse(node.right))[0]))
        if isinstance(node.op,ast.Pow):
            numerator,denominator=rational(ast.unparse(node.right))
            exponent=numerator.get((0,0),Q(0))/denominator[(0,0)]
            if exponent<=0:excluded.update(simple_zeros(rational(ast.unparse(node.left))[0]))
    visit(ast.parse(raw.replace('^','**'),mode='eval').body)
    return excluded


def original(task,family):
    prompt=task['ru']
    parts={
        bank.common_factor:('Разложи полностью ',' вынесением'),
        bank.grouping_factor:('слагаемые ',' и разложи'),
        bank.cube_expand:('Раскрой ',' по формуле'),
        bank.square_expand:('Раскрой ',' по формуле'),
        bank.conjugate_product_expand:('произведение ',' по формуле'),
        bank.cubes_factor:('Разложи ',' как сумму'),
        bank.nested_difference_squares:('Разложи ',' на многочленные'),
        bank.perfect_square_factor:('многочлен ','. Запиши'),
        bank.identity_chain:('выражение ','. '),
        bank.cancel_rational:('Сократи полностью ',' и самостоятельно'),
        bank.rational_add_subtract:('действие ','. Введи'),
        bank.rational_multiply:('произведение ','. Введи'),
        bank.rational_divide:('деление ','. Самостоятельно'),
        bank.rational_power:('степень ','. Введи'),
        bank.rational_chain:('выражение ','. Сдай'),
        bank.rational_identity_cancel:('к дроби ','. Сократи'),
    }
    left,right=parts[family]
    return prompt.split(left,1)[1].split(right,1)[0]


class AlgebraStage4Tests(unittest.TestCase):
    def test_all_2000_authored_tasks_are_unique_complete_and_grade_their_full_key(self):
        seen=set();count=0
        for topic in bank.TOPICS:
            body=topic['lesson'];self.assertGreaterEqual(len(body['theory']),5);self.assertGreaterEqual(len(body['examples']),4)
            self.assertTrue(all(len(example['steps'])>=3 for example in body['examples']))
            for family in bank.FAMILIES[topic['id']]:
                for i in range(10):
                    for j in range(10):
                        task=family(i,j);self.assertEqual(task,family(i,j))
                        normalized=' '.join(task['ru'].split());self.assertNotIn(normalized,seen,(family.__name__,i,j));seen.add(normalized);count+=1
                        json.dumps(task,allow_nan=False);self.assertLessEqual(len(task['answer']),512)
                        self.assertTrue(structured_matches(task['answer'],task['response'],task['answer']))
                        self.assertEqual(len(task['hints']),2);self.assertNotEqual(*task['hints']);self.assertGreaterEqual(len(task['solution']),3)
                        self.assertNotIn('answer',task['response'])
                        if task['response']['kind']=='expression':self.assertTrue(task['response']['polynomialOnly'])
        self.assertEqual(count,2000)

    def test_each_polynomial_identity_is_verified_in_an_independent_multivariate_ring(self):
        for families in list(bank.FAMILIES.values())[:2]:
            for family in families:
                for i in range(10):
                    for j in range(10):
                        task=family(i,j)
                        if family is bank.missing_monomial:
                            product=task['ru'].split('Представь одночлен ',1)[1]
                            product=product.split(' как произведение',1)[0]
                            known=task['ru'].split('множителя (',1)[1].split(') и недостающего',1)[0]
                            found=rational(task['answer']);given=rational(known)
                            candidate=(multiply(found[0],given[0]),multiply(found[1],given[1]))
                            self.assertTrue(equal(candidate,rational(product)))
                        elif family is bank.monomial_times_polynomial:
                            a,s,b,p,c,d=map(int,re.search(r'одночлен \((-?\d+)\)\*x\*y\^(\d+) на многочлен \((\d+)\)\*x\^(\d+)-\((\d+)\)\*y\+\((\d+)\)',task['ru']).groups())
                            source=f'({a})*x*y^{s}*(({b})*x^{p}-({c})*y+({d}))'
                            self.assertTrue(equal(rational(source),rational(task['answer'])))
                        else:self.assertTrue(equal(rational(original(task,family)),rational(task['answer'])),(family.__name__,i,j))

    def test_recognition_checks_polynomial_numerator_and_exact_forbidden_values(self):
        for i in range(10):
            for j in range(10):
                task=bank.rational_recognition(i,j);values=json.loads(task['answer']);options=task['response']['fields'][0]['options']
                candidates=[item for item in options if '√' not in item['label'] and 'sin' not in item['label']]
                self.assertEqual(len(candidates),1)
                self.assertEqual(values['fraction'],candidates[0]['value'])
                self.assertEqual(set(parse_roots(values['excluded'])),source_exclusions(candidates[0]['label']))

    def test_all_800_rational_transformations_preserve_full_original_domains(self):
        families=bank.FAMILIES['g7-rational-domains-complete'][1:]
        for family in families:
            for i in range(10):
                for j in range(10):
                    task=family(i,j);values=json.loads(task['answer'])
                    if family is bank.extend_fraction:
                        b,c,a=map(int,re.search(r'Дана дробь \(x-\((-?\d+)\)\)/\(x-\((-?\d+)\)\). Умножь числитель и знаменатель на x-\((-?\d+)\)',task['ru']).groups())
                        self.assertTrue(equal(rational(values['numerator']),rational(f'(x-({b}))*(x-({a}))')))
                        self.assertTrue(equal(rational(values['denominator']),rational(f'(x-({c}))*(x-({a}))')))
                        self.assertTrue(equal(rational(values['factor']),rational(f'x-({a})')))
                        exclusions={Q(a),Q(c)}
                    else:
                        source=original(task,family)
                        self.assertTrue(equal(rational(source),rational(values['expression'])),(family.__name__,i,j))
                        exclusions=source_exclusions(source)
                    self.assertEqual(set(parse_roots(values['excluded'])),exclusions,(family.__name__,i,j))
                    wrong=dict(values,excluded='∅')
                    self.assertFalse(structured_matches(json.dumps(wrong),task['response'],task['answer']))

    def test_wrong_identity_form_or_extra_hole_is_not_credit(self):
        for family in (bank.common_factor,bank.grouping_factor,bank.cubes_factor,bank.nested_difference_squares):
            task=family(2,3)
            self.assertFalse(structured_matches(original(task,family),task['response'],task['answer']))
        for family in (bank.cancel_rational,bank.rational_add_subtract,bank.rational_divide,bank.rational_power,bank.rational_chain):
            task=family(2,3);values=json.loads(task['answer'])
            extra=f"({values['expression']})*(x-99)/(x-99)"
            self.assertFalse(structured_matches(json.dumps(dict(values,expression=extra)),task['response'],task['answer']))

    def test_public_registry_and_each_family_can_complete_without_leaking_answers(self):
        from backend.curriculum import TOPIC_BY_ID,generate
        from backend.storage import StudyStore
        with tempfile.TemporaryDirectory() as folder:
            store=StudyStore(folder)
            for topic in bank.TOPICS:
                registered=TOPIC_BY_ID[topic['id']]
                for prerequisite in registered['prerequisites']:self.assertIn(prerequisite,TOPIC_BY_ID)
                for index in range(len(bank.FAMILIES[topic['id']])):
                    seed=index*100+56;raw=generate(topic['id'],seed)
                    state=store.start({'mode':'practice','count':1,'problemId':f"{topic['id']}:{seed}"})
                    self.assertNotIn('answer',state['question']);self.assertNotIn('solution',state['question'])
                    graded=store.access(state['id'],'answer',{'index':0,'answer':raw['answer']})
                    self.assertTrue(graded['feedback']['correct'],(topic['id'],index))


if __name__=='__main__':unittest.main()
