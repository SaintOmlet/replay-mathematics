"""Order certificates, independent Euclidean oracle and scoped-case attacks."""
import copy
import json
import math
import unittest

from backend import geometry_order_proofs as bank, geometry_proof as kernel
from backend.grading import AnswerError
from tests.test_geometry_metric_proof import geometric_claim, value


class OrderProofTests(unittest.TestCase):
    def reject(self, proof, response):
        try:
            valid = kernel.matches(json.dumps(proof), response)
        except AnswerError:
            return
        self.assertFalse(valid)

    def direct_oracle(self, task, points):
        proof = json.loads(task['answer'])
        a, b, c = list(task['response']['geometryDiagram']['points'])
        d = task['response']['freshPoints'][0]
        ratio = math.dist(points[a], points[c]) / math.dist(points[a], points[b])
        self.assertGreater(ratio, 0)
        self.assertLess(ratio, 1)
        points[d] = [points[a][k] + ratio * (points[b][k] - points[a][k]) for k in (0, 1)]
        self.assertAlmostEqual(math.dist(points[a], points[d]), math.dist(points[a], points[c]))
        for claim in [g['fact'] for g in task['response']['givens']] + [s['claim'] for s in proof['steps']] + task['response']['goals']:
            if not claim.startswith('side_cut('):
                geometric_claim(self, claim, points)

    def test_all_200_general_certificates_contracts_and_geometry(self):
        seen = set()
        for family in bank.FAMILIES[bank.TOPIC_ID]:
            for i in range(10):
                for j in range(10):
                    task = family(i, j)
                    response = task['response']
                    proof = json.loads(task['answer'])
                    self.assertTrue(kernel.matches(task['answer'], response, 'unused target'))
                    self.assertNotIn(task['ru'], seen)
                    seen.add(task['ru'])
                    self.assertLessEqual(len(task['answer']), 8192)
                    self.assertLessEqual(len(proof['steps']), 32)
                    self.assertEqual(response['kind'], 'geometry_proof')
                    self.assertEqual(response['mode'], 'metric')
                    self.assertEqual(response['proofDomain'], 'side_angle_order')
                    self.assertEqual(set(response['allowedRules']), set(response['ruleHelp']))
                    self.assertGreaterEqual(len(task['hints']), 2)
                    self.assertGreaterEqual(len(task['solution']), 3)
                    self.assertNotIn(response['goals'][0], [g['fact'] for g in response['givens']])
                    if family is bank.direct:
                        self.assertNotIn('side_order_direct', response['allowedRules'])
                        self.assertNotIn('triangle_sum', response['allowedRules'])
                        self.assertIn('construct_side_cut', [s['rule'] for s in proof['steps']])
                        self.direct_oracle(task, copy.deepcopy(response['geometryDiagram']['points']))
                    else:
                        for rule in ('case_equal', 'case_less', 'case_greater'):
                            self.assertEqual(sum(s['rule'] == rule for s in proof['steps']), 1)
                        self.assertEqual(proof['steps'][-1]['rule'], 'order_cases_join')
                        for claim in [g['fact'] for g in response['givens']] + response['goals']:
                            geometric_claim(self, claim, response['geometryDiagram']['points'])
        self.assertEqual(len(seen), 200)
        for key in ('theory', 'examples', 'mistakes', 'checks'):
            self.assertGreaterEqual(len(bank.BODY[key]), 2, key)
        self.assertEqual(bank.GOAL_EVIDENCE[0]['code'], '7.1.1.20')
        self.assertEqual(bank.GOAL_EVIDENCE[0]['status'], 'F')
        from backend import geometry_parallel_proofs, geometry_triangle_properties
        for prerequisite in (geometry_parallel_proofs, geometry_triangle_properties):
            self.assertIn(prerequisite.TOPIC_ID, bank.TOPICS[0]['prerequisites'])
            self.assertLess(prerequisite.TOPICS[0]['order'], bank.TOPICS[0]['order'])

    def test_general_construction_under_rotations_reflections_scales_and_obtuse_angles(self):
        task = bank.direct(0, 0)
        a, b, c = task['response']['geometryDiagram']['points']
        for theta in (7, 35, 89, 120, 172):
            for scale in (.2, 7):
                for mirror in (-1, 1):
                    rotation = .63
                    p = {a: [0, 0], b: [5, 0], c: [3 * math.cos(math.radians(theta)), 3 * math.sin(math.radians(theta))]}
                    p = {name: [scale * (x * math.cos(rotation) - mirror * y * math.sin(rotation)) + 4,
                                scale * (x * math.sin(rotation) + mirror * y * math.cos(rotation)) - 2]
                         for name, (x, y) in p.items()}
                    self.direct_oracle(task, p)

    def test_equal_and_less_cases_have_independent_models_and_conflict_with_given_angle(self):
        task = bank.converse(0, 0)
        a, b, c = task['response']['geometryDiagram']['points']
        proof = json.loads(task['answer'])
        for radius, indices in ((5, (1, 2)), (7, (4, 5))):
            points = {a: [0, 0], b: [5, 0], c: [radius * math.cos(.8), radius * math.sin(.8)]}
            for index in indices:
                geometric_claim(self, proof['steps'][index]['claim'], points)
            given = task['response']['givens'][1]['fact']
            left, right = given.split('>')
            self.assertLessEqual(value(left, points), value(right, points) + 1e-10)

    def test_every_dependency_is_needed_and_target_shortcut_is_forbidden(self):
        for family in (bank.direct, bank.converse):
            task = family(1, 2)
            proof = json.loads(task['answer'])
            for index, step in enumerate(proof['steps']):
                for ref in step['refs']:
                    bad = copy.deepcopy(proof)
                    bad['steps'][index]['refs'].remove(ref)
                    self.reject(bad, task['response'])
        task = bank.direct(0, 0)
        self.reject({'steps': [{'rule': 'side_order_direct', 'refs': ['g1', 'g2'], 'claim': task['response']['goals'][0]}], 'final': ['s1']}, task['response'])

    def test_wrong_fresh_point_and_missing_positive_strict_part(self):
        task = bank.direct(0, 0)
        original = json.loads(task['answer'])
        a, b, c = task['response']['geometryDiagram']['points']
        for claim in (f'side_cut({a},{b},{c},{a})', f'side_cut({a},{c},{b},{task["response"]["freshPoints"][0]})'):
            bad = copy.deepcopy(original)
            bad['steps'][0]['claim'] = claim
            self.reject(bad, task['response'])
        for weights in (['1'] * 4, ['1', '1', '1', '1', '-1'], ['1', '1', '1', '1', '0'], ['1', '1', '1', '1', 'len(A0,B0)'], ['1', '1', '1', '1', '1/0']):
            bad = copy.deepcopy(original)
            bad['steps'][-1]['weights'] = weights
            self.reject(bad, task['response'])
        bad = copy.deepcopy(original)
        bad['steps'][-1]['refs'] = bad['steps'][-1]['refs'][:-1]
        bad['steps'][-1]['weights'] = ['1'] * 4
        self.reject(bad, task['response'])

    def test_three_cases_cannot_be_omitted_mixed_duplicated_or_leaked(self):
        task = bank.converse(0, 0)
        original = json.loads(task['answer'])
        response = task['response']
        for final in ('s2', 's5', 's8', 's4', 's7'):
            bad = copy.deepcopy(original)
            bad['final'] = [final]
            self.reject(bad, response)
        for refs in (['s1', 's4', 's4', 's8'], ['s1', 's7', 's4', 's8'], ['s1', 's4', 's7'], ['g1', 's4', 's7', 's8']):
            bad = copy.deepcopy(original)
            bad['steps'][-1]['refs'] = refs
            self.reject(bad, response)
        bad = copy.deepcopy(original)
        bad['steps'][6] = {'rule': 'strict_contradiction', 'refs': ['s2', 's5'], 'claim': 'false'}
        self.reject(bad, response)
        bad = copy.deepcopy(original)
        bad['steps'][6] = {'rule': 'copy', 'refs': ['s4'], 'claim': 'false'}
        self.reject(bad, response)
        bad = copy.deepcopy(original)
        bad['steps'][1]['claim'] = bad['steps'][4]['claim']
        self.reject(bad, response)
        bad = copy.deepcopy(original)
        bad['steps'][0]['claim'] = 'side_trichotomy(B0,A0,C0)'
        self.reject(bad, response)

    def test_ref_validation_and_alternative_scaled_valid_proofs(self):
        for family in (bank.direct, bank.converse):
            task = family(0, 0)
            original = json.loads(task['answer'])
            for refs in ([{}], [[]], [3], ['s1'], ['s99'], ['g1', 'g1']):
                bad = copy.deepcopy(original)
                bad['steps'][0]['refs'] = refs
                with self.assertRaises(AnswerError):
                    kernel.matches(json.dumps(bad), task['response'])
        task = bank.converse(0, 0)
        proof = json.loads(task['answer'])
        left, right = proof['steps'][5]['claim'].split('>')
        proof['steps'][5]['claim'] = '2*' + left + '>2*' + right
        self.assertTrue(kernel.matches(json.dumps(proof), task['response']))
        task = bank.direct(0, 0)
        proof = json.loads(task['answer'])
        proof['steps'][-1]['weights'] = ['3/2'] * 5
        self.assertTrue(kernel.matches(json.dumps(proof), task['response']))


if __name__ == '__main__':
    unittest.main()
