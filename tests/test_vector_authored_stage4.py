"""Independent exact coefficient oracle for authored affine proof DAGs."""
import ast
from copy import deepcopy
from fractions import Fraction as Q
import itertools
import json
import unittest

from backend import vector_authored_stage4 as bank
from backend.grading import AnswerError


def encode(value):
    return json.dumps(value, separators=(',', ':'))


def step(key, left, right, refs=(), weights=(), rule='combine'):
    return dict(id=key, rule=rule, left=left, right=right,
                refs=list(refs), weights=list(weights))


class CoefficientOracle:
    """A dense rational row for each formal point, without production algebra.

    Comparing rows proves an equality for arbitrary coordinates, rather than
    testing a chosen numerical drawing or comparing to the authored answer.
    """
    def __init__(self, points):
        self.points = tuple(points)
        self.zero = (Q(0),) * len(points)

    def point(self, name):
        return tuple(Q(p == name) for p in self.points)

    def linear(self, rows, weights):
        return tuple(sum((k * row[i] for row, k in zip(rows, weights)), Q(0))
                     for i in range(len(self.points)))

    def expression(self, text, origin):
        def evaluate(node):
            if isinstance(node, ast.Constant):
                assert type(node.value) is int
                return Q(node.value)
            if isinstance(node, ast.Call):
                assert not node.keywords
                args = [self.point(arg.id) for arg in node.args]
                if node.func.id == 'pos':
                    return self.linear([args[0], self.point(origin)], [1, -1])
                assert node.func.id == 'vec' and len(args) == 2
                return self.linear(args, [-1, 1])
            if isinstance(node, ast.UnaryOp):
                value = evaluate(node.operand)
                factor = -1 if isinstance(node.op, ast.USub) else 1
                return value * factor if isinstance(value, Q) else self.linear([value], [factor])
            assert isinstance(node, ast.BinOp)
            a, b = evaluate(node.left), evaluate(node.right)
            if isinstance(node.op, (ast.Add, ast.Sub)):
                sign = -1 if isinstance(node.op, ast.Sub) else 1
                if isinstance(a, Q) and isinstance(b, Q):
                    return a + sign * b
                if a == 0:
                    a = self.zero
                if b == 0:
                    b = self.zero
                return self.linear([a, b], [1, sign])
            if isinstance(node.op, ast.Mult):
                if isinstance(a, Q) and isinstance(b, Q):
                    return a * b
                return self.linear([b], [a]) if isinstance(a, Q) else self.linear([a], [b])
            assert isinstance(node.op, ast.Div) and isinstance(b, Q) and b
            return a / b if isinstance(a, Q) else self.linear([a], [1 / b])
        result = evaluate(ast.parse(text, mode='eval').body)
        if isinstance(result, Q):
            assert result == 0
            return self.zero
        return result

    def residue(self, equation, origin):
        return self.linear([self.expression(equation['left'], origin),
                            self.expression(equation['right'], origin)], [1, -1])

    def equivalent(self, a, b):
        # Rank of the two nonzero coefficient rows must be exactly one.
        if a == self.zero or b == self.zero:
            return a == b
        return all(a[i] * b[j] == a[j] * b[i]
                   for i, j in itertools.combinations(range(len(a)), 2))


def alternate(spec):
    """Different constructions, origins and dependency graphs in every family."""
    mode = spec['given']['mode']
    suffix = spec['points'][0][1:]
    A, B, C, D, L, M, N = [k + suffix for k in 'ABCDLMN']
    t = Q(spec['given']['p'], spec['given']['p'] + spec['given']['q'] + 1)
    value = dict(origin='H', aux=[], steps=[], final=[], witness='')
    if mode == 'parallel_section':
        value['aux'] = [dict(name='H', weights=f'{B}:1/2,{C}:1/2')]
        value['steps'] = [
            step('via_h', f'vec({M},H)', f'({Q(1,2)-t})*vec({A},{B})+vec({A},{C})/2', ['a1','g1'], ['1','-1']),
            step('from_h', f'vec(H,{N})', f'-vec({A},{B})/2+({t-Q(1,2)})*vec({A},{C})', ['g2','a1'], ['1','-1']),
            step('conclusion', f'-3*vec({M},{N})', f'(-3*({t}))*vec({B},{C})', ['via_h','from_h'], ['-3','-3'])]
        value['final'] = ['conclusion']
    elif mode == 'diagonal_midpoints':
        value['aux'] = [dict(name='H', weights=f'{A}:1/2,{C}:1/2'),
                        dict(name='J', weights=f'{B}:1/2,{D}:1/2')]
        value['origin'] = 'J'
        value['steps'] = [
            step('to_h', f'vec({M},H)', '0', ['a1','g2'], ['1','-1']),
            step('between', 'vec(H,J)', '0', ['a2','a1','g1'], ['1','-1','-1/2']),
            step('to_n', f'vec(J,{N})', '0', ['g3','a2'], ['1','-1']),
            step('conclusion', f'vec({N},{M})', '0', ['to_h','between','to_n'], ['-1','-1','-1'])]
        value['final'] = ['conclusion']
    else:
        value['aux'] = [dict(name='H', weights=f'{A}:1/2,{B}:1/2'),
                        dict(name='J', weights=f'H:2/3,{C}:1/3')]
        value['witness'] = 'J'
        value['steps'] = [step('centroid', 'pos(J)', f'(pos({A})+pos({B})+pos({C}))/3', ['a1','a2'], ['2/3','1'])]
        for index, (vertex, middle) in enumerate([(A,M),(B,N),(C,L)], 1):
            key = 'route' + str(index)
            value['steps'].append(step(key, f'3*vec({vertex},J)', f'2*vec({vertex},{middle})', ['centroid','g'+str(index)], ['3','-2']))
            value['final'].append(key)
    return value


class AuthoredAffineVectorTests(unittest.TestCase):
    def check_graph(self, spec, value):
        names = spec['points'] + [item['name'] for item in value['aux']]
        oracle = CoefficientOracle(names)
        origin = value['origin']
        facts = {item['id']: oracle.residue(item, origin) for item in spec['givens']}
        suffix = spec['points'][0][1:]
        A,B,C,D,L,M,N = [oracle.point(k+suffix) for k in 'ABCDLMN']
        mode = spec['given']['mode']
        t = Q(spec['given']['p'], spec['given']['p']+spec['given']['q']+1)
        if mode == 'parallel_section':
            expected = [oracle.linear([M,A,B],[1,t-1,-t]), oracle.linear([N,A,C],[1,t-1,-t])]
        elif mode == 'diagonal_midpoints':
            expected = [oracle.linear([C,B,D,A],[1,-1,-1,1]), oracle.linear([M,A,C],[1,-Q(1,2),-Q(1,2)]), oracle.linear([N,B,D],[1,-Q(1,2),-Q(1,2)])]
        else:
            expected = [oracle.linear([middle,u,v],[1,-Q(1,2),-Q(1,2)]) for middle,u,v in [(M,B,C),(N,A,C),(L,A,B)]]
        self.assertEqual(list(facts.values()), expected)
        for index, item in enumerate(value['aux'],1):
            pairs = [part.split(':') for part in item['weights'].split(',')]
            weights = [Q(weight) for _,weight in pairs]
            self.assertEqual(sum(weights), 1)
            facts['a'+str(index)] = oracle.linear([oracle.point(item['name'])]+[oracle.point(name) for name,_ in pairs], [1]+[-weight for weight in weights])
        for item in value['steps']:
            row = oracle.residue(item,origin)
            self.assertEqual(sum(row), 0)
            if item['rule'] == 'identity':
                self.assertEqual(row, oracle.zero)
            else:
                self.assertEqual(row,oracle.linear([facts[ref] for ref in item['refs']],list(map(Q,item['weights']))))
            facts[item['id']] = row
        for target in spec['targets']:
            concrete = {key:text.replace('WITNESS',value['witness']) for key,text in target.items()}
            row = oracle.residue(concrete,origin)
            self.assertNotEqual(row,oracle.zero)
            self.assertTrue(any(oracle.equivalent(row,facts[ref]) for ref in value['final']))
        return facts

    def test_all_300_graphs_and_300_different_routes_by_independent_coefficients(self):
        total = 0
        for family in bank.FAMILIES[bank.TOPIC_ID]:
            prompts = set()
            for i,j in itertools.product(range(10),repeat=2):
                with self.subTest(family=family.__name__,i=i,j=j):
                    task = family(i,j)
                    spec = task['response']
                    original = json.loads(task['answer'])
                    other = alternate(spec)
                    self.check_graph(spec,original)
                    self.check_graph(spec,other)
                    self.assertNotEqual(original['origin'],other['origin'])
                    self.assertNotEqual(original['steps'],other['steps'])
                    self.assertTrue(bank.matches(task['answer'],spec))
                    self.assertTrue(bank.matches(encode(other),spec))
                    self.assertEqual(spec['guards'],[dict(kind='noncollinear',points=[spec['points'][0],spec['points'][1],spec['points'][3] if spec['given']['mode']=='diagonal_midpoints' else spec['points'][2]])])
                    self.assertTrue(0 < Q(i+1,i+j+3) < 1)
                    prompts.add(task['ru'])
                    total += 1
            self.assertEqual(len(prompts),100)
        self.assertEqual(total,300)

    def setUp(self):
        self.task = bank.parallel_section(2,4)
        self.spec = self.task['response']
        self.value = json.loads(self.task['answer'])

    def rejected(self,value,spec=None):
        with self.assertRaises(AnswerError):
            bank.matches(encode(value),self.spec if spec is None else spec)

    def test_false_premise_cannot_become_identity_or_an_added_assumption(self):
        given = self.spec['givens'][0]
        for rule in ('identity','assumption','given','numeric_trials'):
            value = deepcopy(self.value)
            value['steps'].insert(0,step('invented',given['left'],given['right'],rule=rule))
            self.rejected(value)
        value = deepcopy(self.value)
        value['steps'][0]['weights'] = ['0']
        self.rejected(value)
        value = deepcopy(self.value)
        value['steps'][0]['right'] += '+vec(A24,B24)'
        self.rejected(value)

    def test_forward_references_self_cycles_mutual_cycles_and_reserved_names(self):
        for ref in ('radial_n','radial_m','missing'):
            value = deepcopy(self.value)
            value['steps'][0]['refs'] = [ref]
            self.rejected(value)
        value = deepcopy(self.value)
        value['steps'][0]['refs'] = ['radial_n']
        value['steps'][1]['refs'] = ['radial_m']
        self.rejected(value)
        for name in ('g1','a1','g99','a99','section','Bad','bad-id'):
            value = deepcopy(self.value)
            value['steps'][0]['id'] = name
            self.rejected(value)

    def test_affine_weights_accept_negative_zero_and_chained_points(self):
        value = alternate(self.spec)
        value['aux'].extend([dict(name='X',weights='A24:-1,B24:2,H:0'),dict(name='Y',weights='X:1/2,H:1/2')])
        value['origin'] = 'Y'
        self.check_graph(self.spec,value)
        self.assertTrue(bank.matches(encode(value),self.spec))
        for weights in ('A24:1,B24:1','A24:0,B24:0','A24:1,A24:0','X:1','Y:1','Z:1','A24:1/0','A24:0.5,B24:0.5','A24:True'):
            wrong = deepcopy(value)
            wrong['aux'][0]['weights'] = weights
            self.rejected(wrong)
        wrong = deepcopy(value)
        wrong['aux'][0]['name'] = 'A24'
        self.rejected(wrong)

    def test_zero_equalities_are_valid_steps_but_do_not_prove_nonzero_goals(self):
        for family in bank.FAMILIES[bank.TOPIC_ID]:
            task = family(2,4)
            value = json.loads(task['answer'])
            zero = step('zero','vec(A24,A24)','0',rule='identity')
            value['steps'].insert(0,zero)
            self.assertTrue(bank.matches(encode(value),task['response']))
            value['final'] = ['zero']
            self.assertFalse(bank.matches(encode(value),task['response']))
            value['steps'][0] = step('zero','0','0',['g1'],['0'])
            self.assertFalse(bank.matches(encode(value),task['response']))
        value = deepcopy(self.value)
        value['steps'][0] = step('zero','0','0')
        self.rejected(value)

    def test_all_median_goals_and_valid_final_references_are_required(self):
        task = bank.medians(2,4)
        value = json.loads(task['answer'])
        for index in range(3):
            wrong = deepcopy(value)
            del wrong['final'][index]
            self.assertFalse(bank.matches(encode(wrong),task['response']))
        for final in ([],['g1'],['a1'],['median1','median1'],['missing']):
            wrong = deepcopy(value)
            wrong['final'] = final
            self.rejected(wrong,task['response'])

    def test_source_corruption_and_degenerate_geometry_are_rejected(self):
        changes = [('kind','other'),('points',['A24','A24','A24']),('guards',[]),('guards',[dict(kind='collinear',points=['A24','B24','C24'])]),('givens',[]),('targets',[]),('witness',True),('limits',{}),('given',dict(mode='parallel_section',p=0,q=5)),('given',dict(mode='parallel_section',p=True,q=5))]
        for key,value in changes:
            with self.subTest(field=key,value=value):
                wrong = deepcopy(self.spec)
                wrong[key] = value
                self.rejected(self.value,wrong)
        wrong = deepcopy(self.spec)
        wrong['givens'][0]['right'] = 'pos(A24)'
        self.rejected(self.value,wrong)
        wrong = deepcopy(self.spec)
        wrong['targets'][0]['left'] = '0'
        wrong['targets'][0]['right'] = '0'
        self.rejected(self.value,wrong)

    def test_expression_language_and_exact_arithmetic_boundaries(self):
        for expression in ('1','pos(Z)','vec(A24,B24)*vec(A24,C24)','pos(A24)+1','pos(A24)/0','pos(A24)/pos(B24)','(1,2)','dot(A24,B24)','__import__("os")','pos(A24)**2','1.0*pos(A24)','True*pos(A24)','9'*13,'('*100+'0'+')'*100,'pos(A24)'+'+0'*120):
            with self.subTest(expression=expression):
                wrong = deepcopy(self.value)
                wrong['steps'][0]['left'] = expression
                self.rejected(wrong)
        for weight in ('1/0','0.5','1e0','9'*13,1,None):
            wrong = deepcopy(self.value)
            wrong['steps'][0]['weights'] = [weight]
            self.rejected(wrong)
        wrong = deepcopy(self.value)
        wrong['steps'][0]['left'] = '999999999999*999999999999*999999999999*999999999999*999999999999*pos(A24)'
        self.rejected(wrong)

    def test_strict_json_types_cardinality_large_inputs_and_duplicate_keys(self):
        for raw in ('broken','[]','null','{}','x'*8193,'['*1500+'0'+']'*1500,'{"origin":"A24","origin":"B24"}'):
            with self.subTest(raw=raw[:30]),self.assertRaises(AnswerError):
                bank.matches(raw,self.spec)
        for field,content in [('origin','Z'),('origin',[]),('witness','A24'),('aux',[dict(name='H',weights='A24:1')]*7),('steps',[]),('steps',self.value['steps']*9),('final',['a']*9)]:
            wrong = deepcopy(self.value)
            wrong[field] = content
            self.rejected(wrong)
        for mutation in ('extra','refs_duplicate','refs_count','refs_type','weights_type','step_type','aux_type'):
            wrong = deepcopy(self.value)
            if mutation=='extra': wrong['extra']='0'
            elif mutation=='refs_duplicate': wrong['steps'][0].update(refs=['g1','g1'],weights=['1','0'])
            elif mutation=='refs_count': wrong['steps'][0]['weights']=[]
            elif mutation=='refs_type': wrong['steps'][0]['refs']={}
            elif mutation=='weights_type': wrong['steps'][0]['weights']={}
            elif mutation=='step_type': wrong['steps'][0]=[]
            else: wrong['aux']={}
            self.rejected(wrong)
        self.assertFalse(bank.matches(None,self.spec))
        self.assertEqual(bank.describe('broken',self.spec),'—')


if __name__ == '__main__':
    unittest.main()
