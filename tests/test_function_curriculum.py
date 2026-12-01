"""Independent preimage oracles for all function-representation exercises."""

import ast
from fractions import Fraction as Q
import json
from math import inf
import re
import tempfile
import unittest

from backend import function_curriculum as bank
from backend.function_answers import matches
from backend.solution_sets import parse_intervals, parse_roots


def every(family):
    for i in range(10):
        for j in range(10):
            yield family(i,j)


def evaluate(expression,x):
    """Small independent test evaluator; the generated expressions are polynomials."""
    def visit(node):
        if isinstance(node,ast.Constant): return Q(str(node.value))
        if isinstance(node,ast.Name) and node.id=='x': return Q(x)
        if isinstance(node,ast.UnaryOp):
            return -visit(node.operand) if isinstance(node.op,ast.USub) else visit(node.operand)
        if isinstance(node,ast.BinOp):
            a,b=visit(node.left),visit(node.right)
            if isinstance(node.op,ast.Add):return a+b
            if isinstance(node.op,ast.Sub):return a-b
            if isinstance(node.op,ast.Mult):return a*b
            if isinstance(node.op,ast.Div):return a/b
            if isinstance(node.op,ast.Pow):return a**int(b)
        raise AssertionError(ast.dump(node))
    return visit(ast.parse(expression.replace('^','**'),mode='eval').body)


def member(components,value):
    return any((value>left or value==left and cl) and (value<right or value==right and cr)
               for left,right,cl,cr in components)


def coordinates(values):
    return tuple(Q(str(value)) for value in values)


def check_set(test,answer,expected_member,critical):
    proposed=parse_intervals(answer)
    points={Q(x) for x in critical if x not in (-inf,inf)}
    points.update(x for row in proposed for x in row[:2] if x not in (-inf,inf))
    points.update((Q(-50),Q(50)))
    ordered=sorted(points)
    probes=set(ordered)
    probes.update((a+b)/2 for a,b in zip(ordered,ordered[1:]))
    probes.update(x+offset for x in ordered for offset in (Q(-1,4),Q(1,4)))
    for value in probes:
        test.assertEqual(member(proposed,value),expected_member(value),(answer,value))


def sign(value):
    return (value>0)-(value<0)


def compare_root(square,bound,negative=False):
    """Compare ±sqrt(square) to a rational bound without root rounding."""
    if negative:return -compare_root(square,-bound)
    if bound<0:return 1
    return sign(square-bound*bound)


def quadratic_preimage(domain,h,c,value):
    square=value-c
    if square<0:return False
    for negative in (False,True):
        for left,right,cl,cr in domain:
            dl=compare_root(square,left-h,negative)
            dr=compare_root(square,right-h,negative)
            if (dl>0 or dl==0 and cl) and (dr<0 or dr==0 and cr):return True
    return False


class FunctionCurriculumTests(unittest.TestCase):
    def test_all_1100_variants_have_valid_distinct_complete_contracts(self):
        seen=set()
        for family in bank.FAMILIES[bank.TOPIC_ID]:
            for i in range(10):
                for j in range(10):
                    task=family(i,j)
                    self.assertEqual(task,family(i,j))
                    self.assertNotIn(task['ru'],seen,(family.__name__,i,j))
                    seen.add(task['ru'])
                    json.dumps(task,allow_nan=False)
                    self.assertEqual(task['response']['kind'],'function')
                    answers=json.loads(task['answer'])
                    fields=task['response']['fields']
                    self.assertEqual(set(answers),{f['key'] for f in fields})
                    self.assertTrue(all(isinstance(value,str) for value in answers.values()))
                    self.assertTrue(matches(task['answer'],task['response'],task['answer']))
                    self.assertEqual(len(task['hints']),2)
                    self.assertNotEqual(*task['hints'])
                    self.assertGreaterEqual(len(task['solution']),3)
                    self.assertNotIn('answer',task['response'])
                    self.assertNotIn('target',task['response'])
                    # One wrong component must invalidate the complete answer.
                    wrong=dict(answers)
                    if 'range' in wrong:wrong['range']='∅'
                    elif 'y0' in wrong:wrong['y0']=str(Q(wrong['y0'])+1)
                    else:wrong['formula']='('+wrong['formula']+')+1'
                    self.assertFalse(matches(json.dumps(wrong),task['response'],task['answer']))
        self.assertEqual(len(seen),1100)

    def test_finite_relations_test_all_ambiguous_inputs_not_repeated_outputs(self):
        constant=duplicate_pair=two_bad=False
        for family in (bank.table_relation,bank.graph_relation):
            for task in every(family):
                points=[coordinates(p) for p in task['response']['given']['points']]
                answers=json.loads(task['answer'])
                mapping={}
                for x,y in points:mapping.setdefault(x,set()).add(y)
                ambiguous={x for x,ys in mapping.items() if len(ys)>1}
                self.assertEqual(answers['isFunction'],'no' if ambiguous else 'yes')
                self.assertEqual(set(parse_roots(answers['ambiguous'])),ambiguous)
                self.assertEqual(set(parse_roots(answers['domain'])),set(mapping))
                self.assertEqual(set(parse_roots(answers['range'])),{y for x,y in points})
                constant |= len({y for x,y in points})==1 and not ambiguous
                duplicate_pair |= len(set(points))<len(points) and not ambiguous
                two_bad |= len(ambiguous)==2
                self.assertEqual(task['response']['given']['showTable'],family is bank.table_relation)
        self.assertTrue(constant and duplicate_pair and two_bad)

    def test_word_rule_and_formula_tables_have_all_four_outputs(self):
        for family in (bank.verbal_to_table,bank.formula_to_table):
            for task in every(family):
                answers=json.loads(task['answer'])
                xs=list(map(lambda value:Q(str(value)),task['response']['table']['x']))
                if family is bank.verbal_to_table:
                    prompt=task['ru']
                    if 'Умножь вход на' in prompt:
                        a,b=map(Q,re.search(r'Умножь вход на ([-\d/]+) и прибавь ([-\d/]+)',prompt).groups())
                        rule=lambda x:a*x+b
                    else:
                        h,c=map(Q,re.search(r'Из входа вычти ([-\d/]+), результат возведи в квадрат и прибавь ([-\d/]+)',prompt).groups())
                        rule=lambda x:(x-h)**2+c
                    for x in (Q(-7,2),Q(0),Q(9,4)):
                        self.assertEqual(evaluate(answers['formula'],x),rule(x))
                else:
                    formula=task['ru'].split('Функция y=',1)[1].split(' задана ТОЛЬКО',1)[0]
                    rule=lambda x:evaluate(formula,x)
                    self.assertEqual(set(parse_roots(answers['domain'])),set(xs))
                ys=[rule(x) for x in xs]
                self.assertEqual([Q(answers[f'y{k}']) for k in range(4)],ys)
                if family is bank.formula_to_table:
                    self.assertEqual(set(parse_roots(answers['range'])),set(ys))

    def test_table_interpolation_is_in_an_explicit_class_and_checks_fourth_row(self):
        for task in every(bank.table_to_formula):
            self.assertIn('полиномом степени не выше 2',task['ru'])
            points=[coordinates(p) for p in task['response']['given']['points']]
            formula=json.loads(task['answer'])['formula']
            # Independent Lagrange interpolation from three given points.
            def interpolate(x):
                total=Q(0)
                for k,(xk,yk) in enumerate(points[:3]):
                    term=yk
                    for l,(xl,_) in enumerate(points[:3]):
                        if l!=k:term*=Q(x-xl,xk-xl)
                    total+=term
                return total
            for x,y in points:self.assertEqual(evaluate(formula,x),y)
            for x in (Q(-9,2),Q(0),Q(5,3),Q(8)):
                self.assertEqual(evaluate(formula,x),interpolate(x))

    def test_given_segments_and_isolated_points_define_exact_domains_and_images(self):
        constants=holes=overlaps=False
        for family in (bank.graph_to_formula,bank.graph_segments_ranges,bank.graph_horizontal_ranges):
            for task in every(family):
                given=task['response']['given']
                points=[coordinates(point) for point in given.get('points',[])]
                parts=[]
                for item in given['segments']:
                    a,b=coordinates(item['from']),coordinates(item['to'])
                    parts.append((a,b,item['leftClosed'],item['rightClosed']))
                answers=json.loads(task['answer'])
                def has_x(x):
                    return any((x>a[0] or x==a[0] and cl) and (x<b[0] or x==b[0] and cr) for a,b,cl,cr in parts) or any(x==p[0] for p in points)
                def has_y(y):
                    if any(y==p[1] for p in points):return True
                    for a,b,cl,cr in parts:
                        if a[1]==b[1]:
                            if y==a[1]:return True
                        else:
                            parameter=(y-a[1])/(b[1]-a[1])
                            if 0<parameter<1 or parameter==0 and cl or parameter==1 and cr:return True
                    return False
                check_set(self,answers['domain'],has_x,[p[0] for a,b,cl,cr in parts for p in (a,b)]+[p[0] for p in points])
                check_set(self,answers['range'],has_y,[p[1] for a,b,cl,cr in parts for p in (a,b)]+[p[1] for p in points])
                constants |= any(a[1]==b[1] for a,b,cl,cr in parts)
                if len(parts)==2:
                    holes |= parts[0][1][0]==parts[1][0][0] and not parts[0][3] and not parts[1][2]
                    overlaps |= has_y(parts[0][1][1]) and not parts[0][3]
                if family is bank.graph_to_formula:
                    a,b,cl,cr=parts[0]
                    slope=(b[1]-a[1])/(b[0]-a[0])
                    for x in (a[0],b[0],(a[0]+b[0])/2,Q(-5),Q(7)):
                        self.assertEqual(evaluate(answers['formula'],x),a[1]+slope*(x-a[0]))
        self.assertTrue(constants and holes and overlaps)

    def test_affine_ranges_include_negative_zero_positive_slopes_and_open_ends(self):
        slopes=set()
        for task in every(bank.affine_interval_ranges):
            m,b=map(Q,re.search(r'y=\(([^)]+)\)\*x\+\(([^)]+)\)',task['ru']).groups())
            domain_text=task['ru'].split('x∈',1)[1].split('. Найди',1)[0]
            domain=parse_intervals(domain_text)
            answers=json.loads(task['answer'])
            self.assertEqual(parse_intervals(answers['domain']),domain)
            bounds=[m*x+b for row in domain for x in row[:2]]
            def has_y(y):
                return y==b if m==0 else member(domain,(y-b)/m)
            check_set(self,answers['range'],has_y,bounds)
            slopes.add(sign(m))
        self.assertEqual(slopes,{-1,0,1})

    def test_parabola_ranges_use_exact_preimages_including_vertex_and_one_sided_holes(self):
        vertex_hole=retained_mirror=outside=False
        for task in every(bank.quadratic_interval_ranges):
            h,c=map(Q,re.search(r'y=\(x-\(([^)]+)\)\)\^2\+\(([^)]+)\)',task['ru']).groups())
            domain_text=task['ru'].split('x∈',1)[1].split('. Найди',1)[0]
            domain=parse_intervals(domain_text)
            answers=json.loads(task['answer'])
            self.assertEqual(parse_intervals(answers['domain']),domain)
            critical=[c]+[(x-h)**2+c for row in domain for x in row[:2]]
            check_set(self,answers['range'],lambda y:quadratic_preimage(domain,h,c,y),critical)
            if not member(domain,h) and any(left==h or right==h for left,right,cl,cr in domain):
                self.assertFalse(member(parse_intervals(answers['range']),c));vertex_hole=True
            if not member(domain,h+1) and member(domain,h-1):
                self.assertTrue(member(parse_intervals(answers['range']),c+1));retained_mirror=True
            outside |= all(h<left or h>right for left,right,cl,cr in domain)
        self.assertTrue(vertex_hole and retained_mirror and outside)

    def test_reciprocal_ranges_follow_inverse_rule_and_exclude_the_pole(self):
        signs=set()
        for task in every(bank.reciprocal_interval_ranges):
            a,h,b=map(Q,re.search(r'y=\(([^)]+)\)/\(x-\(([^)]+)\)\)\+\(([^)]+)\)',task['ru']).groups())
            source=parse_intervals(task['ru'].split('x∈',1)[1].split('. Найди',1)[0])
            answers=json.loads(task['answer'])
            critical=[x for row in source for x in row[:2]]+[h]
            has_x=lambda x: x!=h and member(source,x)
            check_set(self,answers['domain'],has_x,critical)
            outputs=[a/(x-h)+b for x in critical if x!=h]+[b]
            has_y=lambda y:y!=b and has_x(h+a/(y-b))
            check_set(self,answers['range'],has_y,outputs)
            self.assertFalse(member(parse_intervals(answers['range']),b))
            self.assertFalse(member(parse_intervals(answers['domain']),h))
            signs.add(sign(a))
        self.assertEqual(signs,{-1,1})

    def test_topic_material_and_public_sessions_keep_all_answers_private(self):
        from backend.curriculum import TOPIC_BY_ID, generate
        from backend.storage import StudyStore
        topic=TOPIC_BY_ID[bank.TOPIC_ID]
        self.assertEqual(topic['variants'],1100)
        self.assertEqual(topic['families'],11)
        self.assertFalse(topic['satReady'])
        self.assertEqual(topic['prerequisites'],['g7-course-functions'])
        self.assertIn('g7-course-functions',TOPIC_BY_ID)
        body=topic['lesson']
        self.assertGreaterEqual(len(body['examples']),3)
        self.assertGreaterEqual(len(body['checks']),3)
        self.assertTrue(all(len(example['steps'])>=3 for example in body['examples']))
        with tempfile.TemporaryDirectory() as folder:
            store=StudyStore(folder)
            for family_index in range(11):
                seed=family_index*100+56
                raw=generate(bank.TOPIC_ID,seed)
                state=store.start({'mode':'practice','count':1,'problemId':f'{bank.TOPIC_ID}:{seed}'})
                self.assertNotIn('answer',state['question'])
                self.assertNotIn('solution',state['question'])
                self.assertEqual(state['question']['response']['kind'],'function')
                result=store.access(state['id'],'answer',{'index':0,'answer':raw['answer']})
                self.assertTrue(result['feedback']['correct'],family_index)
                self.assertTrue(result['feedback']['solution'])


if __name__=='__main__':
    unittest.main()
