"""Independent rational-coefficient and geometric oracles for the converse."""
import ast
import copy
import json
import unittest
from fractions import Fraction as Q

from backend import pitot_converse_stage4 as bank
from backend.grading import AnswerError


def coefficients(raw):
    """An independent polynomial ring in sorted symbolic monomials."""
    def add(a, b):
        result = dict(a)
        for key, value in b.items():
            result[key] = result.get(key, Q(0)) + value
        return {key: value for key, value in result.items() if value}

    def multiply(a, b):
        result = {}
        for left, x in a.items():
            for right, y in b.items():
                key = tuple(sorted(left + right))
                result[key] = result.get(key, Q(0)) + x*y
        return {key: value for key, value in result.items() if value}

    def visit(node):
        if isinstance(node, ast.Constant) and type(node.value) is int:
            return {(): Q(node.value)} if node.value else {}
        if isinstance(node, ast.Name):
            return {(node.id,): Q(1)}
        if isinstance(node, ast.UnaryOp):
            value = visit(node.operand)
            return {key: -x for key, x in value.items()} if isinstance(node.op, ast.USub) else value
        assert isinstance(node, ast.BinOp)
        a, b = visit(node.left), visit(node.right)
        if isinstance(node.op, ast.Add):
            return add(a, b)
        if isinstance(node.op, ast.Sub):
            return add(a, {key: -x for key, x in b.items()})
        if isinstance(node.op, ast.Mult):
            return multiply(a, b)
        if isinstance(node.op, ast.Div):
            assert set(b) == {()} and b[()]
            return {key: x / b[()] for key, x in a.items()}
        assert isinstance(node.op, ast.Pow) and set(b) <= {()}
        exponent = b.get((), Q(0))
        assert exponent.denominator == 1 and 0 <= exponent <= 12
        value = {(): Q(1)}
        for _ in range(int(exponent)):
            value = multiply(value, a)
        return value
    return visit(ast.parse(raw.replace('^', '**'), mode='eval').body)


def expanded(raw):
    terms = []
    for monomial, value in sorted(coefficients(raw).items()):
        terms.append('(' + str(value) + ')' + ''.join('*' + variable for variable in monomial))
    return '+'.join(terms) or '0'


def evaluate(raw, values):
    result = Q(0)
    for monomial, coefficient in coefficients(raw).items():
        for variable in monomial:
            coefficient *= values[variable]
        result += coefficient
    return result


def encode(value):
    return json.dumps(value, separators=(',', ':'))


def intersection(first, second):
    a, b, c = first
    x, y, z = second
    determinant = a*y - b*x
    assert determinant
    return ((c*y - b*z)/determinant, (a*z - c*x)/determinant)


def dot(a, b):
    return sum((x*y for x, y in zip(a, b)), Q(0))


def sub(a, b):
    return tuple(x-y for x, y in zip(a, b))


def cross(a, b):
    return a[0]*b[1] - a[1]*b[0]


def geometry(index):
    """Rational unit normals and their intersections, no production geometry."""
    t = Q(index + 1, 13)
    c, s = (1-t*t)/(1+t*t), 2*t/(1+t*t)
    center, radius = (Q(index-4), Q(3-index)), Q(index+2, 3)
    normals = [(Q(1), Q(0)), (Q(0), Q(1)), (Q(-1), Q(0)), (c, -s)]
    lines = [(a, b, dot((a, b), center) + radius) for a, b in normals]
    vertices = [intersection(lines[i-1], lines[i]) for i in range(4)]
    feet = [tuple(center[j] + radius*normal[j] for j in range(2)) for normal in normals]
    # Differences lie on a line with a known exact unit tangent: no sqrt/float.
    lengths = [abs(dot(sub(vertices[(i+1) % 4], vertices[i]), (-normals[i][1], normals[i][0]))) for i in range(4)]
    return vertices, feet, lengths, center, radius


class PitotConverse(unittest.TestCase):
    def identity(self, left, right='0'):
        self.assertEqual(coefficients(left), coefficients(right))

    def test_100_certificates_with_independent_formal_algebra(self):
        prompts = set()
        for i in range(10):
            for j in range(10):
                task = bank.converse(i, j)
                value, p, q = json.loads(task['answer']), i+1, j+1
                self.assertTrue(bank.verify(task['answer'], task['response']))
                self.assertNotIn(task['ru'], prompts)
                prompts.add(task['ru'])
                self.assertLessEqual(len(task['answer']), 8192)
                self.assertEqual(set(value), {field['key'] for field in task['response']['fields']})
                self.identity(value['radiusDen'], 'k+l')
                self.identity(value['firstNum'] + '+' + value['secondNum'], 'b*(' + value['radiusDen'] + ')')
                self.identity(value['radiusNum'], 'b')
                self.identity(value['firstNum'], 'b*k')
                self.identity(value['secondNum'], 'b*l')
                self.identity(value['middle'], f'{p}*x+{q}*y-b')
                self.identity(value['pitot'], 'a+c-b-d')
                u, v = f'a-{p}*x', f'c-{q}*y'
                self.identity(value['u'], u)
                self.identity(value['v'], v)
                self.identity(value['positiveU'], f'a-b+{q}*y')
                self.identity(value['positiveV'], f'c-b+{p}*x')
                # Differences of the positive decompositions vanish using the
                # middle-side balance, not by substituting a numerical diagram.
                self.identity(f"({value['u']})-({value['positiveU']})", '-(' + value['middle'] + ')')
                self.identity(f"({value['v']})-({value['positiveV']})", '-(' + value['middle'] + ')')
                self.identity(value['balance'], f'd-({u})-({v})')
                self.identity(value['balance'], f"({value['middleWeight']})*({value['middle']})+({value['pitotWeight']})*({value['pitot']})")
                self.identity(value['powerA'], f'({u})^2+r^2')
                self.identity(value['powerD'], f'({v})^2+r^2')
                self.identity(value['projectionNum'], f"({value['powerA']})-({value['powerD']})+d^2")
                self.identity(value['projectionDen'], '2*d')
                self.identity(f"({value['projectionNum']})-({value['projectionDen']})*({value['u']})", f"({value['balance']})*({value['projectionFactor']})")
                self.identity(value['AH'], u)
                self.identity(value['HD'], v)
                self.identity(f"({value['powerA']})-({value['AH']})^2", value['radiusSquare'])
                self.identity(value['radiusSquare'], 'r^2')
                for key, letters, sign in [('bc', 'abcd', 1), ('cd', 'bcda', -1), ('da', 'cdab', 1), ('ab', 'dabc', -1)]:
                    for local, original in zip('abcd', letters):
                        self.identity(value[key + '_' + local], original)
                    bound = f"({value[key+'_a']})+({value[key+'_c']})-({value[key+'_b']})-({value[key+'_d']})"
                    self.identity(bound, f'({sign})*(a+c-b-d)')
                    self.identity(value[key + '_pitot'], str(sign))

    def test_own_expanded_scaled_proofs_and_different_combinations(self):
        for i, j in [(0, 0), (3, 8), (9, 9)]:
            task = bank.converse(i, j)
            value = json.loads(task['answer'])
            # A different valid syzygy gives the same exact linear consequence.
            value['middleWeight'] = '1+(' + value['pitot'] + ')'
            value['pitotWeight'] = '-1-(' + value['middle'] + ')'
            for key in ('radiusNum', 'radiusDen', 'firstNum', 'secondNum'):
                value[key] = '3*(' + value[key] + ')/2'
            for key in ('projectionNum', 'projectionDen', 'projectionFactor'):
                value[key] = '5*(' + value[key] + ')/3'
            for field in task['response']['fields']:
                if field['kind'] == 'expression':
                    value[field['key']] = expanded(value[field['key']])
            self.assertTrue(bank.verify(encode(value), task['response']))
            self.assertNotEqual(value, json.loads(task['answer']))
            self.assertTrue(bank.matches(encode(value), task['response'], 'ignored sample'))

    def test_each_algebra_and_geometric_obligation_is_required(self):
        task = bank.converse(3, 6)
        value = json.loads(task['answer'])
        for field in task['response']['fields']:
            bad = dict(value)
            if field['kind'] == 'expression':
                bad[field['key']] = '(' + bad[field['key']] + ')+1'
                self.assertFalse(bank.verify(encode(bad), task['response']), field['key'])
            else:
                for option in field['options']:
                    if option['value'] == value[field['key']]:
                        continue
                    bad[field['key']] = option['value']
                    self.assertFalse(bank.verify(encode(bad), task['response']), field['key'] + '/' + option['value'])
        for key in ('middle', 'pitot', 'balance', 'powerA', 'powerD', 'projectionNum', 'projectionDen', 'AH', 'HD', 'radiusSquare'):
            bad = dict(value, **{key: '0'})
            self.assertFalse(bank.verify(encode(bad), task['response']), 'A zero certificate cannot bypass ' + key)
        for scale in ('0', '-1'):
            bad = dict(value)
            for key in ('radiusNum', 'radiusDen', 'firstNum', 'secondNum'):
                bad[key] = scale + '*(' + bad[key] + ')'
            self.assertFalse(bank.verify(encode(bad), task['response']), 'A nonpositive construction denominator is not positive')
            bad = dict(value)
            for key in ('projectionNum', 'projectionDen', 'projectionFactor'):
                bad[key] = scale + '*(' + bad[key] + ')'
            self.assertFalse(bank.verify(encode(bad), task['response']))

    def test_rejects_case_leaks_and_mutated_source(self):
        task = bank.converse(1, 2)
        value = json.loads(task['answer'])
        for prefix in ('cd', 'da', 'ab'):
            bad = dict(value)
            for letter in 'abcd':
                bad[prefix + '_' + letter] = value['bc_' + letter]
            self.assertFalse(bank.verify(encode(bad), task['response']), prefix + ' cannot borrow BC assumptions')
        for edit in ('cases', 'given', 'fields', 'kind', 'limits'):
            response = copy.deepcopy(task['response'])
            if edit == 'cases':
                response['cases'][0]['assumptions'] = ['a+c=b+d', 'incircle exists']
            elif edit == 'given':
                response['given']['p'] = True
            elif edit == 'fields':
                response['fields'][-1]['options'][1]['value'] = 'four_internal_supports'
            elif edit == 'limits':
                response['limits']['raw'] = 16384
            else:
                response['kind'] = 'circle_theorem'
            with self.assertRaises(AnswerError, msg=edit):
                bank.verify(task['answer'], response)

    def test_bounded_parser_no_numeric_substitutions_or_hidden_exclusions(self):
        task = bank.converse(0, 0)
        good = json.loads(task['answer'])
        for expression in ('b/b', '(b-b)/(b-b)', 'a^0', 'a^-1', '__import__(1)', 'sqrt(2)', 'a^5', '1/0', 'a+'*150, '2^100', '<img>'):
            with self.assertRaises(AnswerError, msg=expression):
                bank.verify(encode(dict(good, u=expression)), task['response'])
        for raw in ('[]', '{}', 'null', 'not json', 'x'*8193, encode(dict(good, extra='0')), encode(dict(good, AH='')), encode(dict(good, AH=4))):
            with self.assertRaises(AnswerError):
                bank.verify(raw, task['response'])
        duplicate = '{"u":"0",' + task['answer'][1:]
        with self.assertRaises(AnswerError):
            bank.verify(duplicate, task['response'])
        missing = dict(good)
        del missing['cd_pitot']
        with self.assertRaises(AnswerError):
            bank.verify(encode(missing), task['response'])
        self.assertFalse(bank.matches(None, task['response']))
        self.assertEqual(bank.describe('bad', task['response']), '—')
        self.assertIn('AH=', bank.describe(task['answer'], task['response']))

    def test_independent_exact_geometry_all_rotations_and_actual_contacts(self):
        for index in range(12):
            vertices, feet, lengths, O, R = geometry(index)
            self.assertTrue(all(cross(sub(vertices[(k+1) % 4], vertices[k]), sub(vertices[(k+2) % 4], vertices[(k+1) % 4])) > 0 for k in range(4)))
            self.assertEqual(lengths[0] + lengths[2], lengths[1] + lengths[3])
            for shift in range(4):
                V = vertices[shift:] + vertices[:shift]
                F = feet[shift:] + feet[:shift]
                L = lengths[shift:] + lengths[:shift]
                minima = [k for k in range(4) if L[k] == min(L)]
                self.assertTrue(minima)
                for minimum in minima:
                    offset = (minimum-1) % 4
                    A, B, C, D = V[offset:] + V[:offset]
                    E, Fmiddle, G, H = F[offset:] + F[:offset]
                    a, b, c, d = L[offset:] + L[:offset]
                    self.assertLessEqual(b, min(a, c, d))
                    X = abs(dot(sub(B, Fmiddle), sub(C, B)))/b
                    Y = abs(dot(sub(C, Fmiddle), sub(C, B)))/b
                    u, v = a-X, c-Y
                    self.assertGreater(X, 0)
                    self.assertGreater(Y, 0)
                    self.assertEqual(X+Y, b)
                    self.assertGreater(u, 0)
                    self.assertGreater(v, 0)
                    self.assertEqual(d, u+v)
                    self.assertEqual(dot(sub(O, A), sub(O, A)), u*u+R*R)
                    self.assertEqual(dot(sub(O, D), sub(O, D)), v*v+R*R)
                    # Check the orthogonal foot before calling it a contact.
                    direction = sub(D, A)
                    parameter = dot(sub(O, A), direction)/dot(direction, direction)
                    projection = tuple(A[k] + parameter*direction[k] for k in range(2))
                    self.assertEqual(projection, H)
                    self.assertEqual(parameter*d, u)
                    self.assertGreater(parameter, 0)
                    self.assertLess(parameter, 1)
                    self.assertEqual(dot(sub(O, H), sub(O, H)), R*R)
                    # E strictly inside AD's inward half-plane is the witness
                    # that the fourth tangency cannot be an exterior circle.
                    self.assertGreater(cross(sub(D, A), sub(B, A))*cross(sub(D, A), sub(E, A)), 0)
                    self.assertGreater(cross(sub(D, A), sub(B, A))*cross(sub(D, A), sub(O, A)), 0)
                    for first, second, foot in zip((A, B, C, D), (B, C, D, A), (E, Fmiddle, G, H)):
                        line = sub(second, first)
                        self.assertEqual(cross(sub(foot, first), line), 0)
                        t = dot(sub(foot, first), line)/dot(line, line)
                        self.assertTrue(0 < t < 1)
                        self.assertEqual(dot(sub(foot, O), line), 0)
                        self.assertEqual(dot(sub(foot, O), sub(foot, O)), R*R)

    def test_worked_examples_and_scope_ties_are_explicit(self):
        self.assertEqual(len(bank.BODY['examples']), 2)
        self.assertEqual(len(bank.BODY['checks']), 2)
        square_sides = [4, 4, 4, 4]
        for case in bank.descriptor(1, 1)['cases']:
            self.assertTrue(all('≤' in inequality for inequality in case['assumptions']))
        self.assertEqual(sum(side == min(square_sides) for side in square_sides), 4)
        A, B, C, D = [(Q(-4), Q(2)), (Q(-1), Q(-2)), (Q(2), Q(-2)), (Q(2), Q(2))]
        O = (Q(0), Q(0))
        contacts = [(Q(-8, 5), Q(-6, 5)), (Q(0), Q(-2)), (Q(2), Q(0)), (Q(0), Q(2))]
        for first, second, H in zip((A, B, C, D), (B, C, D, A), contacts):
            self.assertEqual(cross(sub(H, first), sub(second, first)), 0)
            self.assertEqual(dot(sub(H, O), sub(second, first)), 0)
            self.assertEqual(dot(H, H), 4)
            self.assertTrue(0 < dot(sub(H, first), sub(second, first))/dot(sub(second, first), sub(second, first)) < 1)
        # A 4-by-2 rectangle has a legitimate three-contact construction but
        # does NOT satisfy Pitot. Its residual cannot simply be declared zero.
        values = dict(a=Q(4), b=Q(2), c=Q(4), d=Q(2), x=Q(1), y=Q(1), r=Q(1))
        proof = bank.formulas(1, 1)
        self.assertEqual(evaluate(proof['middle'], values), 0)
        self.assertEqual(evaluate(proof['pitot'], values), 4)
        self.assertEqual(evaluate(proof['balance'], values), -4)


if __name__ == '__main__':
    unittest.main()
