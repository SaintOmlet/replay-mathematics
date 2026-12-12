"""All regular polygon graphs: independent exact incidence and Euclidean checks."""
import copy
import json
import unittest
from fractions import Fraction as Q

from backend import compass_polygons as bank, compass_construction as kernel
from backend.grading import AnswerError
from tests.test_compass_construction import (
    independent_graph, radd, rsub, rscale, rmul, rconstant, rsqrt,
    psub, rdot, rcross, rdistance, rsign,
)
LEGACY_FAMILIES=tuple(f for f in bank.FAMILIES[bank.TOPIC_ID] if f is not bank.regular5)


class CompassPolygonTests(unittest.TestCase):
    def reject(self, answer, response):
        try:
            accepted = kernel.matches(json.dumps(answer), response)
        except AnswerError:
            return
        self.assertFalse(accepted)

    def oracle(self, task, i=None, j=None, side=1):
        objects, on, final = independent_graph(task)
        response = task['response']
        steps = {step['id']: step for step in json.loads(task['answer'])['steps']}
        for ref in final['vertices'][1:]:
            self.assertIn(ref, steps)
            self.assertEqual(steps[ref]['op'], 'intersection')
        for ref in final['sides']:
            self.assertIn(ref, steps)
            self.assertEqual(steps[ref]['op'], 'line')
        n = int(response['given']['mode'][7:])
        o, a = objects['O'][1], objects['A'][1]
        r2 = rdistance(o, a)
        self.assertGreater(rsign(r2), 0)
        if i is not None:
            self.assertEqual(r2, rconstant((2 + i % 4) ** 2))
            self.assertEqual(o, (rconstant(i - 5), rconstant(j - 5)))
        cosine = {3: rconstant(Q(-1, 2)), 4: {}, 6: rconstant(Q(1, 2)), 8: rscale(rsqrt(Q(2)), Q(1, 2))}[n]
        self.assertEqual(len(final['vertices']), n)
        self.assertEqual(len(final['sides']), n)
        self.assertEqual(final['vertices'][0], 'A')
        vertices = [objects[ref][1] for ref in final['vertices']]
        self.assertEqual(len({tuple(tuple(sorted(v.items())) for v in point) for point in vertices}), n)
        edge2 = rscale(rmul(r2, rsub(rconstant(1), cosine)), 2)
        for k, current in enumerate(vertices):
            previous, following = vertices[(k - 1) % n], vertices[(k + 1) % n]
            u, v = psub(current, o), psub(following, o)
            self.assertEqual(rdot(u, u), r2)
            self.assertEqual(rdot(u, v), rmul(r2, cosine))
            self.assertEqual(rsign(rcross(u, v)), side)
            self.assertEqual(rdistance(current, following), edge2)
            left, right = psub(previous, current), psub(following, current)
            self.assertEqual(rdot(left, right), rscale(rmul(edge2, cosine), -1))
            self.assertEqual(rsign(rcross(psub(current, previous), right)), side)
            line = objects[final['sides'][k]]
            self.assertEqual(line[0], 'line')
            self.assertTrue(on(line, current))
            self.assertTrue(on(line, following))
        if n in (4, 6, 8):
            for k in range(n // 2):
                for x, y, center in zip(vertices[k], vertices[k + n // 2], o):
                    self.assertEqual(radd(x, y), rscale(center, 2))
        if n in (4, 8):
            cardinal = vertices[::n // 4]
            self.assertEqual(rdot(psub(cardinal[2], cardinal[0]), psub(cardinal[3], cardinal[1])), {})
        return objects, final

    def test_all_400_graphs_all_radii_edges_interior_central_angles_and_orientation(self):
        prompts, modes, max_steps, max_raw = set(), set(), {}, 0
        for family in LEGACY_FAMILIES:
            for i in range(10):
                for j in range(10):
                    task = family(i, j)
                    self.oracle(task, i, j)
                    self.assertTrue(kernel.matches(task['answer'], task['response'], 'not the rubric'))
                    self.assertNotIn(task['ru'], prompts)
                    prompts.add(task['ru'])
                    mode = task['response']['given']['mode']
                    modes.add(mode)
                    max_steps[mode] = max(max_steps.get(mode, 0), len(json.loads(task['answer'])['steps']))
                    max_raw = max(max_raw, len(task['answer']))
                    self.assertNotIn('answer', task['response'])
                    self.assertGreaterEqual(len(task['hints']), 2)
                    self.assertGreaterEqual(len(task['solution']), 2)
        self.assertEqual(len(prompts), 400)
        self.assertEqual(modes, {'regular3', 'regular4', 'regular6', 'regular8'})
        self.assertTrue(all(count <= 32 for count in max_steps.values()))
        self.assertEqual(max_steps['regular8'], 31)
        self.assertLessEqual(max_raw, 8192)
        for key in ('theory', 'examples', 'mistakes', 'checks'):
            self.assertGreaterEqual(len(bank.BODY[key]), 2)
        self.assertEqual(bank.GOAL_EVIDENCE[0]['status'], 'F')
        self.assertEqual({f.__name__ for f in bank.FAMILIES[bank.TOPIC_ID]},
                         {'regular3', 'regular4', 'regular5', 'regular6', 'regular8'})
        self.assertEqual(bank.GOAL_EVIDENCE[0]['code'], '9.1.2.3')

    def test_alternative_parent_orders_and_other_auxiliary_intersection_branches(self):
        for family in LEGACY_FAMILIES:
            task = family(7, 6)
            answer = json.loads(task['answer'])
            for step in answer['steps']:
                if step['op'] == 'circle':
                    step['refs'][1:] = reversed(step['refs'][1:])
                else:
                    step['refs'].reverse()
            raw = json.dumps(answer)
            self.oracle(dict(task, answer=raw))
            self.assertTrue(kernel.matches(raw, task['response']))
        for family in (bank.regular4, bank.regular8):
            task = family(3, 2)
            answer = json.loads(task['answer'])
            steps = {step['id']: step for step in answer['steps']}
            coordinates = dict(task['response']['source'])
            for step in answer['steps']:
                if step['op'] != 'intersection':
                    continue
                if all(steps[ref]['op'] == 'circle' for ref in step['refs']) and step['id'] not in answer['final']['vertices']:
                    centers = [coordinates[steps[ref]['refs'][0]] for ref in step['refs']]
                    step['point'] = [f'({a})+({b})-({w})' for a, b, w in zip(*centers, step['point'])]
                coordinates[step['id']] = step['point']
            raw = json.dumps(answer)
            self.oracle(dict(task, answer=raw))
            self.assertTrue(kernel.matches(raw, task['response']))

    def test_independent_alternative_square_graph_using_two_auxiliary_points(self):
        response = {'kind': 'compass_construction', 'given': {'mode': 'regular4', 'side': 1}, 'source': {'O': ['0', '0'], 'A': ['1', '0']}, 'paths': [['O', 'A']]}
        steps = []
        def put(op, refs, point=None):
            ref = 's' + str(len(steps) + 1)
            step = {'id': ref, 'op': op, 'refs': refs}
            if point is not None:
                step['point'] = point
            steps.append(step)
            return ref
        circle = put('circle', ['O', 'O', 'A'])
        diameter = put('line', ['O', 'A'])
        opposite = put('intersection', [circle, diameter], ['-1', '0'])
        c1 = put('circle', ['A', 'A', opposite])
        c2 = put('circle', [opposite, 'A', opposite])
        high = put('intersection', [c1, c2], ['0', 'sqrt(3)'])
        low = put('intersection', [c1, c2], ['0', '-sqrt(3)'])
        perpendicular = put('line', [high, low])
        north = put('intersection', [circle, perpendicular], ['0', '1'])
        south = put('intersection', [circle, perpendicular], ['0', '-1'])
        vertices = ['A', north, opposite, south]
        sides = [put('line', [vertices[k], vertices[(k + 1) % 4]]) for k in range(4)]
        raw = json.dumps({'steps': steps, 'final': {'vertices': vertices, 'sides': sides}})
        self.oracle({'response': response, 'answer': raw})
        self.assertTrue(kernel.matches(raw, response))

    def reorder(self, task, indices):
        answer = json.loads(task['answer'])
        vertices = [answer['final']['vertices'][k] for k in indices]
        answer['final']['vertices'] = vertices
        for k, ref in enumerate(answer['final']['sides']):
            answer['steps'][int(ref[1:]) - 1]['refs'] = [vertices[k], vertices[(k + 1) % len(vertices)]]
        return answer

    def test_clockwise_graphs_are_valid_only_for_allowed_orientation(self):
        for family in LEGACY_FAMILIES:
            task = family(0, 0)
            n = len(json.loads(task['answer'])['final']['vertices'])
            answer = self.reorder(task, [0] + list(range(n - 1, 0, -1)))
            raw = json.dumps(answer)
            self.oracle(dict(task, answer=raw), side=-1)
            self.assertFalse(kernel.matches(raw, task['response']))
            for side in (0, -1):
                response = copy.deepcopy(task['response'])
                response['given']['side'] = side
                self.assertTrue(kernel.matches(raw, response))

    def test_fully_incident_star_wrong_radius_and_noncyclic_sides_are_rejected(self):
        task = bank.regular8(0, 0)
        star = self.reorder(task, [(3 * k) % 8 for k in range(8)])
        independent_graph(dict(task, answer=json.dumps(star)))
        self.reject(star, task['response'])
        task = bank.regular6(2, 3)
        crossing = self.reorder(task, [0, 2, 1, 3, 4, 5])
        independent_graph(dict(task, answer=json.dumps(crossing)))
        self.reject(crossing, task['response'])
        for family in (bank.regular4, bank.regular8):
            task = family(0, 0)
            answer = json.loads(task['answer'])
            auxiliary = next(step['id'] for step in answer['steps'] if step['op'] == 'intersection' and step['id'] not in answer['final']['vertices'])
            answer['final']['vertices'][1] = auxiliary
            vertices = answer['final']['vertices']
            for k, ref in enumerate(answer['final']['sides']):
                answer['steps'][int(ref[1:]) - 1]['refs'] = [vertices[k], vertices[(k + 1) % len(vertices)]]
            independent_graph(dict(task, answer=json.dumps(answer)))
            self.reject(answer, task['response'])
            answer = json.loads(task['answer'])
            answer['final']['sides'] = answer['final']['sides'][1:] + answer['final']['sides'][:1]
            self.reject(answer, task['response'])

    def test_missing_duplicate_source_wrong_type_and_forward_final_references(self):
        for family in LEGACY_FAMILIES:
            task = family(9, 9)
            original = json.loads(task['answer'])
            for key in ('vertices', 'sides'):
                for refs in (original['final'][key][:-1], [original['final'][key][0]] * len(original['final'][key]), ['s999'] * len(original['final'][key]), [{}] * len(original['final'][key])):
                    answer = copy.deepcopy(original)
                    answer['final'][key] = refs
                    self.reject(answer, task['response'])
            for ref in ('O', 's1'):
                answer = copy.deepcopy(original)
                answer['final']['vertices'][1] = ref
                self.reject(answer, task['response'])
            answer = copy.deepcopy(original)
            answer['final']['vertices'][0] = 'O'
            self.reject(answer, task['response'])
            answer = copy.deepcopy(original)
            answer['final']['extra'] = 'A'
            self.reject(answer, task['response'])
            answer = copy.deepcopy(original)
            answer['steps'][0]['refs'] = ['s2', 'O', 'A']
            self.reject(answer, task['response'])

    def test_invalid_source_mode_radius_side_and_cross_source_graphs(self):
        for family in LEGACY_FAMILIES:
            task = family(0, 0)
            invalid = []
            bad = copy.deepcopy(task['response']); bad['source']['A'] = bad['source']['O'][:]; invalid.append(bad)
            bad = copy.deepcopy(task['response']); bad['given']['mode'] = 'regular5'; invalid.append(bad)
            bad = copy.deepcopy(task['response']); bad['given']['side'] = True; invalid.append(bad)
            bad = copy.deepcopy(task['response']); bad['source']['Q'] = ['0', '0']; invalid.append(bad)
            bad = copy.deepcopy(task['response']); bad['source']['O'][0] = 'sqrt(2+sqrt(2))'; invalid.append(bad)
            for response in invalid:
                with self.assertRaises(AnswerError):
                    kernel.matches(task['answer'], response)
            self.reject(json.loads(task['answer']), family(9, 9)['response'])


if __name__ == '__main__':
    unittest.main()
