"""Independent polynomial and concrete compass oracles for unbounded n."""
import ast
from copy import deepcopy
from fractions import Fraction as Q
import itertools
import json
import unittest

from backend import compass_division_program as bank
from backend.grading import AnswerError


class Poly:
    """Tiny test-only polynomial ring, independent of backend.expressions."""
    names = ('b', 'u', 'n', 'k')

    def __init__(self, value=0):
        self.terms = ({powers: Q(c) for powers, c in value.items() if c}
                      if isinstance(value, dict) else {(0, 0, 0, 0): Q(value)} if value else {})

    @classmethod
    def coerce(cls, value):
        return value if isinstance(value, cls) else cls(value)

    def __add__(self, other):
        result = dict(self.terms)
        for powers, coefficient in self.coerce(other).terms.items():
            result[powers] = result.get(powers, Q(0)) + coefficient
        return Poly(result)

    __radd__ = __add__

    def __neg__(self):
        return Poly({powers: -c for powers, c in self.terms.items()})

    def __sub__(self, other):
        return self + -self.coerce(other)

    def __rsub__(self, other):
        return self.coerce(other) - self

    def __mul__(self, other):
        result = {}
        for a, x in self.terms.items():
            for b, y in self.coerce(other).terms.items():
                powers = tuple(i + j for i, j in zip(a, b))
                result[powers] = result.get(powers, Q(0)) + x * y
        return Poly(result)

    __rmul__ = __mul__

    def __pow__(self, exponent):
        if isinstance(exponent, Poly):
            self_constant = exponent.terms.get((0, 0, 0, 0), Q(0))
            assert exponent == Poly(self_constant)
            exponent = self_constant
        assert int(exponent) == exponent and exponent >= 0
        result = Poly(1)
        for _ in range(int(exponent)):
            result = result * self
        return result

    def __truediv__(self, other):
        denominator = self.coerce(other)
        constant = denominator.terms.get((0, 0, 0, 0), Q(0))
        assert constant and denominator == Poly(constant)
        return Poly({powers: c / constant for powers, c in self.terms.items()})

    def __eq__(self, other):
        return self.terms == self.coerce(other).terms

    def __repr__(self):
        return repr(self.terms)

    def replace(self, **values):
        result = Poly()
        variables = [values.get(name, variable(name)) for name in self.names]
        for powers, coefficient in self.terms.items():
            term = Poly(coefficient)
            for var, exponent in zip(variables, powers):
                term = term * (var ** exponent)
            result = result + term
        return result

    def evaluate(self, **values):
        return sum((coefficient * product(Q(values[name]) ** exponent for name, exponent in zip(self.names, powers))
                    for powers, coefficient in self.terms.items()), Q(0))


def product(values):
    result = Q(1)
    for value in values:
        result *= value
    return result


def variable(name):
    return Poly({tuple(int(item == name) for item in Poly.names): Q(1)})


def parse_poly(text):
    def walk(node):
        if isinstance(node, ast.Constant):
            assert type(node.value) is int
            return Poly(node.value)
        if isinstance(node, ast.Name):
            assert node.id in Poly.names
            return variable(node.id)
        if isinstance(node, ast.UnaryOp):
            return -walk(node.operand) if isinstance(node.op, ast.USub) else walk(node.operand)
        assert isinstance(node, ast.BinOp)
        a, b = walk(node.left), walk(node.right)
        if isinstance(node.op, ast.Add): return a + b
        if isinstance(node.op, ast.Sub): return a - b
        if isinstance(node.op, ast.Mult): return a * b
        if isinstance(node.op, ast.Div): return a / b
        assert isinstance(node.op, ast.Pow)
        return a ** b
    return walk(ast.parse(text.replace('^', '**'), mode='eval').body)


def minus(a, b): return tuple(x - y for x, y in zip(a, b))
def plus(a, b): return tuple(x + y for x, y in zip(a, b))
def scaled(a, factor): return tuple(x * factor for x in a)
def dot(a, b): return sum(x * y for x, y in zip(a, b))
def det(a, b): return a[0] * b[1] - a[1] * b[0]
def at(point, **values): return tuple(coordinate.replace(**values) for coordinate in point)
def encode(value): return json.dumps(value, separators=(',', ':'))


class GeneralCompassDivisionTests(unittest.TestCase):
    def setUp(self):
        self.task = bank.general_division(2, 3)
        self.response = self.task['response']
        self.answer = json.loads(self.task['answer'])

    def independent_symbolic_oracle(self, value, response):
        p = {key: parse_poly(value[key]) for key in value if key in bank.LABELS}
        g = response['given']
        b, u, n, k = [variable(name) for name in Poly.names]
        A = tuple(Poly(g[name]) for name in ('tx', 'ty'))
        e = (g['sx'] * g['p'] * b, Poly())
        v = (Poly(), g['sy'] * g['q'] * u)
        B, U1 = plus(A, e), plus(A, v)
        U, W, N = [(p[x], p[y]) for x, y in [('auxX', 'auxY'), ('bridgeX', 'bridgeY'), ('partX', 'partY')]]
        # The complete closed forms are reconstructed from source geometry,
        # rather than reusing the generator's sample or checker internals.
        self.assertEqual(U, plus(A, scaled(v, k)))
        self.assertEqual(N, plus(scaled(A, n), scaled(e, k)))
        Un, nextU = at(U, k=n), at(U, k=k + 1)
        N1, nextN = at(N, k=Poly(1)), at(N, k=k + 1)
        self.assertEqual(at(U, k=Poly()), A)
        self.assertEqual(at(U, k=Poly(1)), U1)
        self.assertEqual(at(N, k=n), scaled(B, n))
        self.assertEqual(W, plus(U1, minus(B, Un)))
        self.assertEqual(det(v, minus(nextU, A)), Poly())
        self.assertEqual(dot(minus(nextU, U), minus(nextU, U)), dot(v, v))
        self.assertEqual(dot(minus(W, U1), minus(W, U1)), dot(minus(Un, B), minus(Un, B)))
        self.assertEqual(dot(minus(W, B), minus(W, B)), dot(minus(Un, U1), minus(Un, U1)))
        self.assertEqual(det(minus(W, U1), minus(B, Un)), Poly())
        self.assertEqual(det(e, minus(N1, scaled(A, n))), Poly())
        self.assertEqual(det(minus(W, U1), minus(N1, scaled(U1, n))), Poly())
        self.assertEqual(dot(minus(nextN, N), minus(nextN, N)), dot(minus(N1, scaled(A, n)), minus(N1, scaled(A, n))))
        witnesses = dict(auxStepSquared=dot(v, v), auxAdvance=dot(v, v),
                         bridgeArea=det(minus(W, U1), minus(W, B)), cutDet=det(e, minus(W, U1)),
                         partStepSquared=dot(e, e), partAdvance=dot(e, e),
                         startGap=k * dot(e, e), endGap=(n - k) * dot(e, e), outputCount=n - 1)
        for key, expected in witnesses.items():
            self.assertEqual(p[key], expected, key)
        # Independently inspect the actual construction syntax, not a theorem
        # option. All 11 operations really have point or earlier curve refs.
        operations = {
            'auxLineOp': ('line', ['A', 'U1']), 'auxCircleOp': ('circle', ['Uk', 'A', 'U1']),
            'auxIntersectionOp': ('intersection', ['auxLine', 'auxCircle']),
            'bridgeCircle1Op': ('circle', ['U1', 'Un', 'B']),
            'bridgeCircle2Op': ('circle', ['B', 'Un', 'U1']),
            'bridgeIntersectionOp': ('intersection', ['bridgeCircle1', 'bridgeCircle2']),
            'cutLineOp': ('line', ['U1', 'W']), 'baseLineOp': ('line', ['A', 'B']),
            'firstIntersectionOp': ('intersection', ['baseLine', 'cutLine']),
            'partCircleOp': ('circle', ['Pk', 'A', 'P1']),
            'partIntersectionOp': ('intersection', ['baseLine', 'partCircle'])}
        for key, (name, refs) in operations.items():
            operation = ast.parse(value[key], mode='eval').body
            self.assertIsInstance(operation, ast.Call)
            self.assertEqual(operation.func.id, name)
            actual = [argument.id for argument in operation.args]
            if name == 'circle':
                self.assertEqual(actual[0], refs[0])
                self.assertCountEqual(actual[1:], refs[1:])
            else:
                self.assertCountEqual(actual, refs)

    def test_all_100_translated_scaled_reflected_programs_symbolically(self):
        prompts, signs = set(), set()
        for i, j in itertools.product(range(10), repeat=2):
            with self.subTest(i=i, j=j):
                task = bank.general_division(i, j)
                value = json.loads(task['answer'])
                self.independent_symbolic_oracle(value, task['response'])
                self.assertTrue(bank.matches(task['answer'], task['response']))
                self.assertLess(len(task['answer']), 8192)
                self.assertEqual(len(task['response']['fields']), 26)
                self.assertNotIn('n', task['response']['given'])
                self.assertIn('n>=2', task['response']['assumptions'])
                prompts.add(task['ru'])
                signs.add((task['response']['given']['sx'], task['response']['given']['sy']))
        self.assertEqual(len(prompts), 100)
        self.assertEqual(len(signs), 4)

    def test_concrete_true_compass_loops_n2_n8_n17_n101_n1009(self):
        for i, j in [(0, 0), (1, 0), (0, 1), (3, 7)]:
            task = bank.general_division(i, j)
            value = json.loads(task['answer'])
            g = task['response']['given']
            inv = {key: parse_poly(value[key]) for key in ('auxX', 'auxY', 'bridgeX', 'bridgeY', 'partX', 'partY')}
            b, u = Q(7, 3), Q(5, 2)
            A = (Q(g['tx']), Q(g['ty']))
            e, v = (g['sx'] * g['p'] * b, Q(0)), (Q(0), g['sy'] * g['q'] * u)
            B, U1 = plus(A, e), plus(A, v)
            for n in (2, 8, 17, 101, 1009):
                with self.subTest(frame=(i, j), n=n):
                    def point(x, y, k, denominator=1):
                        return tuple(inv[key].evaluate(b=b, u=u, n=n, k=k) / denominator for key in (x, y))
                    # Execute rather than merely inspect both loop families.
                    auxiliary = [A, U1]
                    for k in range(1, n):
                        next_u = point('auxX', 'auxY', k + 1)
                        self.assertEqual(det(v, minus(next_u, A)), 0)
                        self.assertEqual(dot(minus(next_u, auxiliary[-1]), minus(next_u, auxiliary[-1])), dot(v, v))
                        self.assertGreater(dot(minus(next_u, auxiliary[-1]), v), 0)
                        auxiliary.append(next_u)
                    Un = auxiliary[-1]
                    W = point('bridgeX', 'bridgeY', 1)
                    self.assertEqual(dot(minus(W, U1), minus(W, U1)), dot(minus(Un, B), minus(Un, B)))
                    self.assertEqual(dot(minus(W, B), minus(W, B)), dot(minus(Un, U1), minus(Un, U1)))
                    self.assertNotEqual(det(minus(W, U1), minus(W, B)), 0)
                    cut = minus(W, U1)
                    # Independent 2x2 line solve, without using the proposed P1.
                    ratio = det(minus(U1, A), cut) / det(e, cut)
                    first = plus(A, scaled(e, ratio))
                    self.assertEqual(first, point('partX', 'partY', 1, n))
                    self.assertEqual(ratio, Q(1, n))
                    radius2 = dot(minus(first, A), minus(first, A))
                    self.assertGreater(radius2, 0)
                    divisions = [A, first]
                    for k in range(1, n):
                        next_p = point('partX', 'partY', k + 1, n)
                        delta = minus(next_p, divisions[-1])
                        self.assertEqual(det(e, minus(next_p, A)), 0)
                        self.assertEqual(dot(delta, delta), radius2)
                        self.assertGreater(dot(delta, e), 0)
                        divisions.append(next_p)
                    self.assertEqual(divisions[-1], B)
                    self.assertEqual(len(divisions[1:-1]), n - 1)
                    self.assertEqual(len(set(divisions)), n + 1)
                    for P in divisions[1:-1]:
                        self.assertGreater(dot(minus(P, A), e), 0)
                        self.assertGreater(dot(minus(B, P), e), 0)

    def test_no_upper_bound_or_number_field_claim(self):
        self.assertIn('не заявляет поддержку всех конструктивных', bank.BODY['theory'][-1])
        n = 10 ** 100 + 7
        p = parse_poly(self.answer['partX'])
        g = self.response['given']
        for k in (1, n // 2, n - 1, n):
            self.assertEqual(p.evaluate(b=Q(2, 7), u=3, n=n, k=k) / n,
                             g['tx'] + Q(g['sx'] * g['p'] * k, n) * Q(2, 7))
        self.assertTrue(bank.matches(encode(self.answer), self.response))

    def test_AB_only_prefix_and_positive_specialization_of_auxiliary_length(self):
        # Exact independent prefix: with L=AB>0, the two radius-2L circles
        # around B and C=2A-B meet at H=A+(0,±sqrt(3)L). Their residual is
        # exactly h²-3L²; h=sqrt(3)L exists and is nonzero. This is not a
        # numerical drawing or an arbitrary freely introduced final point.
        b, h = variable('b'), variable('u')
        for i, j in itertools.product(range(10), repeat=2):
            task = bank.general_division(i, j)
            g = task['response']['given']
            A = (Poly(g['tx']), Poly(g['ty']))
            length = g['p'] * b
            e = (g['sx'] * length, Poly())
            B, C = plus(A, e), minus(A, e)
            H = plus(A, (Poly(), g['sy'] * h))
            U1 = plus(A, (Poly(), g['sy'] * length))
            self.assertEqual(det(minus(C, A), e), Poly())
            self.assertEqual(dot(minus(C, A), minus(C, A)), length ** 2)
            for center in (B, C):
                residual = dot(minus(H, center), minus(H, center)) - dot(minus(B, C), minus(B, C))
                self.assertEqual(residual, h ** 2 - 3 * length ** 2)
            # The circle intersection is transverse: the determinant has
            # nonzero factors L and h. The resulting line is perpendicular.
            self.assertEqual(det(minus(H, B), minus(H, C)), -2 * g['sx'] * g['sy'] * length * h)
            self.assertEqual(dot(minus(H, A), e), Poly())
            self.assertEqual(det(minus(H, A), minus(U1, A)), Poly())
            self.assertEqual(dot(minus(U1, A), minus(U1, A)), length ** 2)
            value = json.loads(task['answer'])
            invariant = (parse_poly(value['auxX']), parse_poly(value['auxY']))
            constructed_u = Q(g['p'], g['q']) * b
            self.assertEqual(at(invariant, k=Poly(1), u=constructed_u), U1)
            self.assertTrue(bank.matches(task['answer'], task['response']))
        self.assertTrue(any('восемь' in text for text in bank.BODY['theory']))

    def test_equivalent_polynomial_invariants_and_reversed_operands(self):
        value = deepcopy(self.answer)
        for field in self.response['fields']:
            key = field['key']
            if field['kind'] == 'expression':
                value[key] = '(' + value[key] + ')*2/2+0*b'
            else:
                node = ast.parse(value[key], mode='eval').body
                args = [argument.id for argument in node.args]
                args = [args[0], args[2], args[1]] if node.func.id == 'circle' else args[::-1]
                value[key] = node.func.id + '(' + ','.join(args) + ')'
        self.independent_symbolic_oracle(value, self.response)
        self.assertTrue(bank.matches(encode(value), self.response))

    def test_every_authored_field_is_material(self):
        for field in self.response['fields']:
            value = deepcopy(self.answer)
            key = field['key']
            value[key] = '(' + value[key] + ')+1' if field['kind'] == 'expression' else 'line(A,A)'
            with self.subTest(key=key):
                self.assertFalse(bank.matches(encode(value), self.response))

    def test_formula_only_false_loops_sample_fitting_and_endpoint_cheats(self):
        for key, expression in [('auxY', '(' + self.answer['auxY'] + ')+k*(k-1)*(k-2)'),
                                ('partX', '(' + self.answer['partX'] + ')+b*k*(n-k)'),
                                ('partX', '(' + self.answer['partX'] + ')+b*(n-8)*(n-17)*(n-101)'),
                                ('partX', '(' + self.answer['partX'] + ')-2*k*b'),
                                ('startGap', 'k^2*b^2'), ('endGap', '0'), ('outputCount', 'n')]:
            value = deepcopy(self.answer)
            value[key] = expression
            with self.subTest(key=key, expression=expression):
                self.assertFalse(bank.matches(encode(value), self.response))
        with self.assertRaises(AnswerError):
            bank.matches(encode({'partX': self.answer['partX'], 'partY': self.answer['partY']}), self.response)

    def test_invalid_graph_refs_backward_branches_and_zero_witnesses(self):
        for key, operation in [('auxCircleOp', 'circle(Uk,A,B)'),
                               ('auxIntersectionOp', 'intersection(auxLine,auxIntersection)'),
                               ('bridgeCircle1Op', 'circle(W,Un,B)'),
                               ('bridgeCircle2Op', 'circle(B,Un,Un)'),
                               ('bridgeIntersectionOp', 'intersection(bridgeCircle1,bridgeCircle1)'),
                               ('firstIntersectionOp', 'intersection(baseLine,baseLine)'),
                               ('partCircleOp', 'circle(Pk,A,B)'),
                               ('partIntersectionOp', 'intersection(partCircle,partCircle)')]:
            value = deepcopy(self.answer)
            value[key] = operation
            with self.subTest(key=key, operation=operation):
                self.assertFalse(bank.matches(encode(value), self.response))
        for key in ('auxAdvance', 'bridgeArea', 'cutDet', 'partAdvance', 'auxStepSquared', 'partStepSquared'):
            value = deepcopy(self.answer)
            value[key] = '0'
            self.assertFalse(bank.matches(encode(value), self.response))
        for key in ('auxAdvance', 'partAdvance'):
            value = deepcopy(self.answer)
            value[key] = '-(' + value[key] + ')'
            self.assertFalse(bank.matches(encode(value), self.response))

    def test_source_cannot_drop_positivity_integrality_or_change_frame(self):
        for key, content in [('assumptions', ['b>0', 'u>0', 'n>=2']),
                             ('assumptions', ['b>=0', 'u>0', 'n is integer', 'n>=2']),
                             ('output', 'P1 only'), ('source', {}), ('fields', [])]:
            response = deepcopy(self.response)
            response[key] = content
            with self.subTest(key=key), self.assertRaises(AnswerError):
                bank.matches(encode(self.answer), response)
        for key, content in [('p', True), ('q', 0), ('sx', 0), ('tx', 100), ('sy', 1)]:
            response = deepcopy(self.response)
            response['given'][key] = content
            with self.subTest(key=key), self.assertRaises(AnswerError):
                bank.matches(encode(self.answer), response)

    def test_malformed_oversized_and_unsafe_expressions_and_operations(self):
        for expression in ('b/n', 'n/n', '(n-n+1)/(n-n+1)', '1/0', 'sqrt(b)', '__import__(b)', 'b^(-1)', 'b^5', 'x', '9'*40, '('*100+'b'+')'*100):
            value = deepcopy(self.answer)
            value['auxX'] = expression
            with self.subTest(expression=expression), self.assertRaises(AnswerError):
                bank.matches(encode(value), self.response)
        for operation in ('parallel(U1,Un,B)', 'point(1,2)', 'line(A)', 'circle(Uk,A,U1,B)', 'line(A,U1);evil()', '__import__(os)', 'line(A,U1)'+' '*241):
            value = deepcopy(self.answer)
            value['auxLineOp'] = operation
            with self.subTest(operation=operation[:50]), self.assertRaises(AnswerError):
                bank.matches(encode(value), self.response)
        for raw in ('null', '[]', '{}', 'broken', 'x'*8193, '['*1500+'0'+']'*1500, '{"auxX":"0","auxX":"1"}'):
            with self.subTest(raw=raw[:30]), self.assertRaises(AnswerError):
                bank.matches(raw, self.response)
        for content in (None, 5, [], {}, True):
            value = deepcopy(self.answer)
            value['auxX'] = content
            with self.assertRaises(AnswerError):
                bank.matches(encode(value), self.response)
        self.assertFalse(bank.matches(None, self.response))
        self.assertEqual(bank.describe('broken', self.response), '—')
        self.assertIn('n≥2', bank.describe(encode(self.answer), self.response))


if __name__ == '__main__':
    unittest.main()
