"""Independent numerical and set-theoretic checks of periodic trig answers."""
from fractions import Fraction as Q
from itertools import product
import json
import math
import unittest

from backend import trig_properties_stage4 as T, solution_sets as S
from backend.grading import AnswerError, structured_matches
from backend.diagnostics import explain


def contains(intervals, x, period):
    return any((x + k * period > a or cl and x + k * period == a)
               and (x + k * period < b or cr and x + k * period == b)
               for a, b, cl, cr in intervals for k in range(-20, 21))


class TrigProperties(unittest.TestCase):
    def test_all_400_against_function_and_derivative(self):
        for family in T.FAMILIES[T.TOPIC_ID]:
            for i in range(10):
                for j in range(10):
                    question = family(i, j)
                    response = question['response']
                    answer = json.loads(question['answer'])
                    g = response['given']
                    a, b, c = Q(g['a']), Q(g['b']), Q(g['phase'])
                    fn = g['function']
                    period = Q(2 if fn in ('sin', 'cos') else 1) / abs(b)
                    self.assertEqual(Q(answer['period']), period)
                    self.assertTrue(structured_matches(question['answer'], response, question['answer']))
                    self.assertLessEqual(len(question['answer']), 512)
                    sets = {key: S.parse_intervals(answer[key]) for key in T.PERIODIC}
                    def value(x):
                        u = math.pi * (float(b) * x + float(c))
                        s, co = math.sin(u), math.cos(u)
                        return float(a) * {'sin': lambda: s, 'cos': lambda: co,
                                           'tan': lambda: s / co, 'cot': lambda: co / s}[fn]()
                    for n in range(1, 42):
                        x = period * Q(2*n-43, 17)
                        u = math.pi * float(b*x+c)
                        si, co = math.sin(u), math.cos(u)
                        # Avoid zeros, extrema and poles; their endpoints are checked below.
                        if min(abs(si), abs(co)) < 1e-8:
                            continue
                        v = value(float(x))
                        derivative = float(a*b) * {'sin': co, 'cos': -si,
                                                   'tan': 1/co**2, 'cot': -1/si**2}[fn]
                        self.assertEqual(contains(sets['positive'], x, period), v > 0, (g, x))
                        self.assertEqual(contains(sets['negative'], x, period), v < 0, (g, x))
                        self.assertEqual(contains(sets['increasing'], x, period), derivative > 0, (g, x))
                        self.assertEqual(contains(sets['decreasing'], x, period), derivative < 0, (g, x))
                        self.assertAlmostEqual(value(float(x+period)), v, delta=max(1, abs(v))*1e-8)
                    zero, step = Q(answer['zeroPhase']), Q(answer['zeroStep'])
                    self.assertEqual(step, 1/abs(b))
                    for k in (-3, 0, 4):
                        self.assertAlmostEqual(value(float(zero+k*step)), 0, delta=1e-8)
                    if fn in ('sin', 'cos'):
                        self.assertEqual(answer['domain'], 'all')
                        self.assertEqual(answer['polePhase'], '∅')
                        self.assertEqual(S.parse_intervals(answer['range']), ((-abs(a), abs(a), True, True),))
                        for key in ('increasing', 'decreasing'):
                            for left, right, cl, cr in sets[key]:
                                self.assertTrue(cl and cr)
                                self.assertAlmostEqual(abs(value(float(left))), abs(float(a)), delta=1e-8)
                                self.assertAlmostEqual(abs(value(float(right))), abs(float(a)), delta=1e-8)
                    else:
                        self.assertEqual(answer['domain'], 'excluded')
                        pole, h = Q(answer['polePhase']), Q(answer['poleStep'])
                        self.assertEqual(h, 1/abs(b))
                        for k in (-2, 0, 3):
                            u = math.pi*float(b*(pole+k*h)+c)
                            self.assertLess(abs(math.cos(u) if fn == 'tan' else math.sin(u)), 1e-8)
                        for key in ('increasing', 'decreasing'):
                            self.assertTrue(all(not cl and not cr for _, _, cl, cr in sets[key]))
                    parity = answer['parity']
                    pairs = [(value(x), value(-x)) for x in (.173123, .619234)]
                    even = all(math.isclose(v, w, abs_tol=1e-8) for v,w in pairs)
                    odd = all(math.isclose(v, -w, abs_tol=1e-8) for v,w in pairs)
                    self.assertEqual(parity, 'even' if even else 'odd' if odd else 'neither', g)

    def test_equivalent_periodic_representatives_and_wrong_fields(self):
        for family in T.FAMILIES[T.TOPIC_ID]:
            q = family(4, 7); response = q['response']; answer = json.loads(q['answer'])
            shifted = dict(answer); period = Q(answer['period'])
            for key in T.PERIODIC:
                shifted[key] = S.format_intervals(tuple((a+3*period,b+3*period,cl,cr)
                                                       for a,b,cl,cr in S.parse_intervals(answer[key])))
            for phase, step in (('zeroPhase', 'zeroStep'), ('polePhase', 'poleStep')):
                if answer[phase] != '∅': shifted[phase] = str(Q(answer[phase])-2*Q(answer[step]))
            self.assertTrue(T.matches(json.dumps(shifted,ensure_ascii=False), response))
            for key in answer:
                wrong = dict(answer)
                if key in T.PERIODIC: wrong[key] = 'R' if answer[key] == '∅' else '∅'
                elif key == 'range': wrong[key] = '[0;0]'
                elif key == 'parity': wrong[key] = 'neither' if answer[key] != 'neither' else 'even'
                elif key == 'domain': wrong[key] = 'excluded' if answer[key] == 'all' else 'all'
                elif key.endswith('Phase'):
                    wrong[key] = '0' if answer[key] == '∅' else str(Q(answer[key])+Q(answer[key.replace('Phase','Step')])/3)
                else: wrong[key] = '1' if answer[key] == '∅' else str(2*Q(answer[key]))
                self.assertFalse(T.matches(json.dumps(wrong,ensure_ascii=False), response), key)

    def test_periodic_endpoints_and_bounded_input(self):
        canon = lambda raw: T.canonical(S.parse_intervals(raw), Q(2))
        self.assertEqual(canon('[-1;0]'), canon('[1;2]'))
        self.assertNotEqual(canon('(-1;0)'), canon('[-1;0]'))
        self.assertEqual(canon('[0;2)'), canon('R'))
        self.assertNotEqual(canon('(0;2)'), canon('R'))
        self.assertNotEqual(canon('(0;2)'), canon('(1;3)'))
        self.assertEqual(canon('(-2;0) U {0}'), canon('R'))
        for text in ('(-inf;0)', '[10001;10002]'):
            with self.assertRaises(AnswerError): canon(text)
        q = T.sine(0,0)
        for raw in ('{}', '{"period":"1","period":"2"}', '[]', '__import__("os")', 'x'*513):
            with self.assertRaises(AnswerError): T.matches(raw,q['response'])

    def test_diagnostic_accepts_equivalent_phase_and_identifies_included_pole(self):
        q = T.cotangent(7, 2)
        answer = json.loads(q['answer'])
        answer['zeroPhase'] = str(Q(answer['zeroPhase']) + Q(answer['zeroStep']))
        # Deliberately include one pole in a monotonic branch.
        key = 'increasing' if answer['increasing'] != '∅' else 'decreasing'
        intervals = S.parse_intervals(answer[key])
        answer[key] = S.format_intervals(tuple((a,b,True,cr) for a,b,cl,cr in intervals))
        diagnostic = explain(q, {'correct':False, 'submitted':json.dumps(answer,ensure_ascii=False)})
        self.assertIn('Максимальные промежутки', diagnostic)
        self.assertNotIn('Нули: начальная фаза', diagnostic)

    def test_exact_periodic_seams_against_lifted_membership(self):
        # Membership is computed in the original intervals over integer
        # translates, independently of clipping/modulo canonicalization.
        for period in (Q(1,3),Q(1),Q(2)):
            for left,right in product(range(-4,5),repeat=2):
                if left>right:continue
                for cl,cr in product((False,True),repeat=2):
                    original=S.normalize(((Q(left,3),Q(right,3),cl,cr),))
                    normalized=T.canonical(original,period)
                    for n in range(24):
                        x=period*Q(n,24)
                        lifted=any(S.contains(original,x+k*period) for k in range(-6,7))
                        self.assertEqual(S.contains(normalized,x),lifted,(period,original,x))

    def test_domain_symmetry_and_shifted_parity_exact_cases(self):
        # These follow directly from sin/cos addition and the oddness of
        # tan/cot. In particular, tan(x+pi/2) is odd on R minus pi*Z;
        # being undefined at zero does not prevent a function being odd.
        cases={
            'sin':{Q(0):'odd',Q(1,2):'even',Q(1,4):'neither'},
            'cos':{Q(0):'even',Q(1,2):'odd',Q(1,4):'neither'},
            'tan':{Q(0):'odd',Q(1,2):'odd',Q(1,4):'neither'},
            'cot':{Q(0):'odd',Q(1,2):'odd',Q(1,4):'neither'},
        }
        for fn,phases in cases.items():
            for phase,parity in phases.items():
                for a,b in product((-2,3),(-3,2)):
                    result=T.expected({'given':{'function':fn,'a':str(a),'b':str(b),'phase':str(phase)}})
                    self.assertEqual(result['parity'],parity)
                    if fn in ('tan','cot'):
                        p,h=result['polePhase'],result['poleStep']
                        symmetric=(2*p/h).denominator==1
                        self.assertEqual(symmetric,parity=='odd')

    def test_late_periodic_format_error_is_not_hidden_by_wrong_early_field(self):
        task=T.sine(0,0);answer=json.loads(task['answer'])
        answer['period']='99'
        for bad in ('(-inf;0)','[10001;10002]'):
            with self.subTest(bad=bad),self.assertRaises(AnswerError):
                T.matches(json.dumps({**answer,'decreasing':bad}),task['response'])


if __name__ == '__main__': unittest.main()
