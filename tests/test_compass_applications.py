"""Independent exact geometry and provenance acceptance for six applications."""
import copy
import json
import math
import unittest
from fractions import Fraction as Q

from backend import compass_applications as bank, compass_construction as kernel
from backend.grading import AnswerError
from tests.test_compass_construction import (
    independent_graph, rsub, rscale, rmul, rconstant, psub,
    rdot, rcross, rdistance, approx, rsign,
)


class CompassApplicationsTests(unittest.TestCase):
    def reject(self, answer, response):
        try:
            accepted = kernel.matches(json.dumps(answer), response)
        except AnswerError:
            return
        self.assertFalse(accepted)

    def oracle(self, task, i=None, j=None):
        # independent_graph checks every exact curve residual and finite parent
        # intersection using its own rational/radical arithmetic, not the kernel.
        objects, on, final = independent_graph(task)
        response = task['response']
        steps = {step['id']: step for step in json.loads(task['answer'])['steps']}
        for ref in final.get('points', [final.get('point')]):
            self.assertIn(ref, steps)
            self.assertEqual(steps[ref]['op'], 'intersection')
        if 'line' in final:
            self.assertEqual(steps[final['line']]['op'], 'line')
        mode = response['given']['mode']
        p = {name: objects[name][1] for name in response['source']}
        if mode == 'divide_segment':
            n = response['given']['n']
            self.assertEqual(len(final['points']), n - 1)
            self.assertTrue(rcross(psub(p['B'], p['A']), psub(p['U'], p['A'])))
            self.assertEqual(rdot(psub(p['B'], p['A']), psub(p['U'], p['A'])), {})
            for index, ref in enumerate(final['points'], 1):
                self.assertEqual(objects[ref][0], 'point')
                for q, a, b in zip(objects[ref][1], p['A'], p['B']):
                    self.assertEqual(rscale(rsub(q, a), n), rscale(rsub(b, a), index))
            if i is not None:
                self.assertEqual(n, 2 + (i + j) % 6)
                self.assertEqual(rdistance(p['A'], p['B']), rconstant((8 + i) ** 2))
                self.assertEqual(rdistance(p['A'], p['U']), rconstant((2 + j % 3) ** 2))
        else:
            ray = psub(p['U'], p['T'])
            self.assertGreater(rsign(rdot(ray, ray)), 0)
            m2, r2 = rdistance(p['M'], p['N']), rdistance(p['R'], p['S'])
            self.assertGreater(rsign(m2), 0)
            self.assertGreater(rsign(r2), 0)
            if i is not None:
                self.assertEqual(m2, rconstant((i + 2) ** 2))
                self.assertEqual(r2, rconstant((j + 14) ** 2))
            q = objects[final['point']][1]
            w = psub(q, p['T'])
            projection, oriented_area = rdot(ray, w), rcross(ray, w)
            self.assertGreater(rsign(projection), 0)
            if mode == 'proportional_length':
                self.assertEqual(oriented_area, {})
                self.assertTrue(rcross(ray, psub(p['V'], p['T'])))
                self.assertEqual(rmul(rdot(w, w), r2), rmul(rdistance(p['A'], p['B']), m2))
                if i is not None:
                    self.assertEqual(rdistance(p['A'], p['B']), rconstant((3 + j) ** 2))
            else:
                self.assertTrue(on(objects[final['line']], p['T']))
                self.assertTrue(on(objects[final['line']], q))
                self.assertEqual(rsign(oriented_area), response['given']['side'])
                d2, c2 = rmul(projection, projection), rmul(oriented_area, oriented_area)
                hypot2 = rmul(rdot(ray, ray), rdot(w, w))
                numerator, denominator = {
                    'angle_sine': (c2, hypot2), 'angle_cosine': (d2, hypot2),
                    'angle_tangent': (c2, d2), 'angle_cotangent': (d2, c2),
                }[mode]
                self.assertEqual(rmul(numerator, r2), rmul(denominator, m2))
                theta = math.atan2(abs(approx(oriented_area)), approx(projection))
                self.assertGreater(theta, 0)
                self.assertLess(theta, math.pi / 2)
                actual = {'angle_sine': math.sin, 'angle_cosine': math.cos,
                          'angle_tangent': math.tan, 'angle_cotangent': lambda x: 1 / math.tan(x)}[mode](theta)
                self.assertAlmostEqual(actual, math.sqrt(approx(m2) / approx(r2)), places=10)
        return objects, final

    def test_all_600_sources_graphs_ratios_sides_and_contracts_independently(self):
        prompts, modes, n_values, sides = set(), set(), set(), set()
        max_steps = max_raw = 0
        for family in bank.FAMILIES[bank.TOPIC_ID]:
            for i in range(10):
                for j in range(10):
                    task = family(i, j)
                    self.oracle(task, i, j)
                    # Only after the independent source/graph/target oracle.
                    self.assertTrue(kernel.matches(task['answer'], task['response'], 'not a rubric'))
                    self.assertNotIn(task['ru'], prompts)
                    prompts.add(task['ru'])
                    mode = task['response']['given']['mode']
                    modes.add(mode)
                    if mode == 'divide_segment':
                        n_values.add(task['response']['given']['n'])
                    elif mode.startswith('angle_'):
                        sides.add(task['response']['given']['side'])
                    self.assertNotIn('answer', task['response'])
                    self.assertGreaterEqual(len(task['hints']), 2)
                    self.assertGreaterEqual(len(task['solution']), 2)
                    max_steps = max(max_steps, len(json.loads(task['answer'])['steps']))
                    max_raw = max(max_raw, len(task['answer']))
        self.assertEqual(len(prompts), 600)
        self.assertEqual(len(modes), 6)
        self.assertEqual(n_values, set(range(2, 8)))
        self.assertEqual(sides, {-1, 1})
        self.assertLessEqual(max_steps, 32)
        self.assertLessEqual(max_raw, 8192)
        for key in ('theory', 'examples', 'mistakes', 'checks'):
            self.assertGreaterEqual(len(bank.BODY[key]), 2)
        # The explicit graph retains its n<=7 bound; general-n construction
        # is covered by a separate verified parametric-program module.
        self.assertEqual({e['code']: e['status'] for e in bank.GOAL_EVIDENCE},
                         {'8.1.1.9': 'P', '8.1.1.10': 'F', '8.1.3.5': 'F'})
        self.assertEqual({e['code'] for e in bank.GOAL_EVIDENCE}, {'8.1.1.9', '8.1.1.10', '8.1.3.5'})

    def test_alternative_graph_parent_order_and_equivalent_derived_final_references(self):
        for family in bank.FAMILIES[bank.TOPIC_ID]:
            for i, j in ((0, 0), (9, 9)):
                task = family(i, j)
                answer = json.loads(task['answer'])
                for step in answer['steps']:
                    if step['op'] == 'circle':
                        step['refs'][1:] = reversed(step['refs'][1:])
                    else:
                        step['refs'].reverse()
                final = answer['final']
                old_ref = final['points'][0] if 'points' in final else final['point']
                original = answer['steps'][int(old_ref[1:]) - 1]
                new_ref = 's' + str(len(answer['steps']) + 1)
                answer['steps'].append(dict(copy.deepcopy(original), id=new_ref))
                if 'points' in final:
                    final['points'][0] = new_ref
                else:
                    final['point'] = new_ref
                if 'line' in final:
                    line_ref = 's' + str(len(answer['steps']) + 1)
                    answer['steps'].append({'id': line_ref, 'op': 'line', 'refs': [new_ref, 'T']})
                    final['line'] = line_ref
                raw = json.dumps(answer)
                self.oracle(dict(task, answer=raw))
                self.assertTrue(kernel.matches(raw, task['response']))

    def test_trig_same_ray_different_radius_is_accepted_opposite_ray_rejected(self):
        for family in bank.FAMILIES[bank.TOPIC_ID][2:]:
            task = family(9, 8)
            original = json.loads(task['answer'])
            qref, line = original['final']['point'], original['final']['line']
            coords = original['steps'][int(qref[1:]) - 1]['point']
            origin = task['response']['source']['T']
            for coefficient, accepted in ((2, True), (-1, False)):
                answer = copy.deepcopy(original)
                center = qref if coefficient == 2 else 'T'
                circle = 's' + str(len(answer['steps']) + 1)
                answer['steps'].append({'id': circle, 'op': 'circle', 'refs': [center, 'T', qref]})
                point = 's' + str(len(answer['steps']) + 1)
                own = [f'2*({x})-({t})' if coefficient == 2 else f'2*({t})-({x})' for x, t in zip(coords, origin)]
                answer['steps'].append({'id': point, 'op': 'intersection', 'refs': [line, circle], 'point': own})
                answer['final']['point'] = point
                raw = json.dumps(answer)
                independent_graph(dict(task, answer=raw))
                unrestricted = copy.deepcopy(task['response'])
                unrestricted['given']['side'] = 0
                self.assertEqual(kernel.matches(raw, unrestricted), accepted)

    def test_reflected_valid_graph_fails_wrong_halfplane_and_side_zero_accepts_both(self):
        for family in bank.FAMILIES[bank.TOPIC_ID][2:]:
            task = family(0, 0)  # TU is horizontal; exact reflection y -> 2Ty-y.
            response = copy.deepcopy(task['response'])
            ty = response['source']['T'][1]
            for p in response['source'].values():
                p[1] = f'2*({ty})-({p[1]})'
            answer = json.loads(task['answer'])
            for step in answer['steps']:
                if 'point' in step:
                    step['point'][1] = f'2*({ty})-({step["point"][1]})'
            raw = json.dumps(answer)
            independent_graph(dict(task, answer=raw, response=response))
            self.assertFalse(kernel.matches(raw, response))
            response['given']['side'] = 0
            self.assertTrue(kernel.matches(raw, response))

    def test_missing_repeated_reordered_wrong_type_and_guessed_final_references(self):
        for family in bank.FAMILIES[bank.TOPIC_ID]:
            task = family(9, 8)
            original = json.loads(task['answer'])
            variants = []
            if 'points' in original['final']:
                refs = original['final']['points']
                variants.extend([{'points': refs[:-1]}, {'points': refs[::-1]}, {'points': [refs[0]] * len(refs)}, {'points': ['A'] * len(refs)}])
            else:
                key = 'point'
                for ref in ('T', 's1', 's999', {}, None):
                    variants.append(dict(original['final'], **{key: ref}))
                if 'line' in original['final']:
                    variants.append(dict(original['final'], line='s1'))
                variants.append(dict(original['final'], extra='s1'))
            for final in variants:
                answer = copy.deepcopy(original)
                answer['final'] = final
                self.reject(answer, task['response'])
            answer = copy.deepcopy(original)
            answer['steps'][-1]['refs'] = ['s999', 's1']
            self.reject(answer, task['response'])
            answer = copy.deepcopy(original)
            index = next(k for k, step in enumerate(answer['steps']) if step['op'] == 'intersection')
            answer['steps'][index]['point'][0] = '1234'
            self.reject(answer, task['response'])

    def test_invalid_source_bounds_degeneracy_and_trig_domain(self):
        for family in bank.FAMILIES[bank.TOPIC_ID]:
            task = family(0, 0)
            response = task['response']
            invalid = []
            bad = copy.deepcopy(response); bad['given']['side'] = True; invalid.append(bad)
            bad = copy.deepcopy(response); bad['source']['free'] = ['0', '0']; invalid.append(bad)
            bad = copy.deepcopy(response); bad['source'][next(iter(bad['source']))][0] = '10001'; invalid.append(bad)
            if family is bank.divide_segment:
                for n in (1, 8, True, '2'):
                    bad = copy.deepcopy(response); bad['given']['n'] = n; invalid.append(bad)
                for name in ('B', 'U'):
                    bad = copy.deepcopy(response); bad['source'][name] = bad['source']['A'][:]; invalid.append(bad)
                bad = copy.deepcopy(response); bad['source']['U'] = bad['source']['B'][:]; invalid.append(bad)
            else:
                for a, b in (('T', 'U'), ('M', 'N'), ('R', 'S')):
                    bad = copy.deepcopy(response); bad['source'][b] = bad['source'][a][:]; invalid.append(bad)
                if family is bank.proportional_length:
                    for a, b in (('A', 'B'), ('T', 'V')):
                        bad = copy.deepcopy(response); bad['source'][b] = bad['source'][a][:]; invalid.append(bad)
                    bad = copy.deepcopy(response); bad['source']['V'] = bad['source']['U'][:]; invalid.append(bad)
                if family in (bank.angle_sine, bank.angle_cosine):
                    for delta in (0, 1):
                        bad = copy.deepcopy(response)
                        bad['source']['M'] = ['0', '0']; bad['source']['N'] = [str(14 + delta), '0']
                        invalid.append(bad)
            for bad in invalid:
                with self.assertRaises(AnswerError):
                    kernel.matches(task['answer'], bad)
            other = family(9, 9)
            self.reject(json.loads(task['answer']), other['response'])

    def test_boundary_ratios_near_one_and_tangent_cotangent_over_one(self):
        task = bank.proportional_length(0, 8)  # The constructed Q coincides with given U.
        answer = json.loads(task['answer'])
        answer['final']['point'] = 'U'
        with self.assertRaises(AnswerError):
            kernel.matches(json.dumps(answer), task['response'])
        for family in (bank.angle_sine, bank.angle_cosine):
            task = family(11, 0)  # 13/14, still a strictly acute valid ratio.
            self.oracle(task)
            self.assertTrue(kernel.matches(task['answer'], task['response']))
        for family in (bank.angle_tangent, bank.angle_cotangent):
            for i in (12, 20):  # 14/14 and 22/14 are valid for tan and cot.
                task = family(i, 0)
                self.oracle(task)
                self.assertTrue(kernel.matches(task['answer'], task['response']))


if __name__ == '__main__':
    unittest.main()
