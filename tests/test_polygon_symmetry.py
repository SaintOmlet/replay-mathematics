"""Independent dihedral-group and geometry checks for complete symmetry sets."""
import itertools
import json
import math
import unittest

from backend import polygon_symmetry as bank
from backend.grading import AnswerError


def index(name):return 2*int(name[1:])+(name[0]=='M')


def independent_axes(n):
    names=[f'{kind}{i}' for kind in ('V','M') for i in range(n)]
    # An axis through the centre meets two opposite labelled rays. The 2n
    # alternating vertex/midpoint directions each differ by pi/n.
    return {tuple(sorted((a,b))) for a,b in itertools.combinations(names,2) if (index(a)-index(b))%(2*n)==n}


class PolygonSymmetryTests(unittest.TestCase):
    def test_every_variant_matches_all_and_only_dihedral_reflections(self):
        prompts=set();seen=set()
        for i in range(10):
            for j in range(10):
                task=bank.classify_all(i,j);spec=task['response'];n=spec['n'];seen.add(n);prompts.add(task['ru']);value=json.loads(task['answer'])
                expected=independent_axes(n)
                self.assertEqual({tuple(sorted(axis)) for axis in value['axes']},expected)
                self.assertEqual(len(expected),n)
                self.assertEqual(value['turns'],[str(k) for k in range(1,n)])
                self.assertEqual(value['central'],'yes' if n%2==0 else 'no')
                self.assertTrue(bank.matches(task['answer'],spec))
                shuffled={**value,'axes':[axis[::-1] for axis in value['axes'][::-1]],'turns':value['turns'][::-1]}
                self.assertTrue(bank.matches(json.dumps(shuffled),spec,task['answer']))
                self.assertLess(len(task['answer']),512);self.assertGreaterEqual(len(task['solution']),3)
                # Every reflected vertex must coincide with exactly another
                # vertex; compute actual point reflections independently.
                points=bank.landmark_points(spec)
                vertices=[points[f'V{k}'] for k in range(n)]
                for a,b in value['axes']:
                    ax,ay=points[a];bx,by=points[b];dx,dy=bx-ax,by-ay;norm=dx*dx+dy*dy
                    for x,y in vertices:
                        t=((x-ax)*dx+(y-ay)*dy)/norm
                        reflected=(2*(ax+t*dx)-x,2*(ay+t*dy)-y)
                        self.assertTrue(any(math.dist(reflected,p)<1e-8 for p in vertices))
                # The M labels are side midpoints, never points on the circle.
                for k in range(n):
                    midpoint=points[f'M{k}'];self.assertLess(math.dist(midpoint,(spec['cx'],spec['cy'])),spec['radius'])
                    expected_mid=tuple((vertices[k][axis]+vertices[(k+1)%n][axis])/2 for axis in (0,1))
                    self.assertEqual(midpoint,expected_mid)
        self.assertEqual(len(prompts),100);self.assertEqual(seen,set(range(3,11)))

    def test_missing_axis_wrong_full_count_turns_and_central_are_rejected(self):
        for i in range(8):
            task=bank.classify_all(i,0);spec=task['response'];value=json.loads(task['answer'])
            variants=[{**value,'axes':value['axes'][:-1]}, {**value,'turns':value['turns'][:-1]}, {**value,'central':'no' if value['central']=='yes' else 'yes'}]
            invalid=next(pair for pair in itertools.combinations([f'V{k}' for k in range(spec['n'])]+[f'M{k}' for k in range(spec['n'])],2) if tuple(sorted(pair)) not in independent_axes(spec['n']))
            variants.append({**value,'axes':[list(invalid),*value['axes'][1:]]})
            for wrong in variants:self.assertFalse(bank.matches(json.dumps(wrong),spec))

    def test_malformed_inputs_cannot_become_complete_default_answers(self):
        task=bank.classify_all(1,0);spec=task['response'];value=json.loads(task['answer'])
        wrong_values=[[],None,{}, {**value,'extra':1},{**value,'axes':'4'},{**value,'axes':[['V0','V0']]},
                      {**value,'axes':[['V0','M99']]},{**value,'axes':[['V0',1]]},
                      {**value,'axes':[value['axes'][0],value['axes'][0][::-1]]},
                      {**value,'turns':['0']},{**value,'turns':['1','1']},{**value,'turns':[1]},
                      {**value,'central':''},{**value,'central':True}]
        for wrong in wrong_values:
            with self.subTest(wrong=wrong),self.assertRaises(AnswerError):bank.matches(json.dumps(wrong),spec)
        self.assertEqual(bank.describe('broken',spec),'—');self.assertFalse(bank.matches(None,spec))
        for wrong in ('', 'not JSON','x'*513,'{"axes":[],"turns":[],"central":"yes","central":"no"}','['*240+'0'+']'*240):
            with self.assertRaises(AnswerError):bank.matches(wrong,spec)
        self.assertIn('V0',bank.describe(task['answer'],spec))


if __name__=='__main__':unittest.main()
