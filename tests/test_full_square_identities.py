"""Whole square/conjugate identities, independent source-derived coefficients."""
import re
import tempfile
import unittest
from fractions import Fraction as Q

from backend import algebra_stage4 as M
from backend.grading import AnswerError, structured_matches
from backend.curriculum import generate
from backend.storage import StudyStore
from tests.test_algebra_stage4 import rational,ONE


class FullSquareIdentities(unittest.TestCase):
    def test_two_hundred_full_polynomials_from_visible_coefficients(self):
        signs=set()
        for family in (M.square_expand,M.conjugate_product_expand):
            for i in range(10):
                for j in range(10):
                    q=family(i,j);a,b=map(int,re.search(r'\(\((-?\d+)\)\*x[+\-]\((-?\d+)\)\*y\)',q['ru']).groups())
                    expected={(2,0):Q(a*a),(0,2):Q(b*b if family is M.square_expand else -b*b)}
                    if family is M.square_expand:expected[(1,1)]=Q(2*a*b);signs.add(b>0)
                    numerator,denominator=rational(q['answer']);self.assertEqual(numerator,expected);self.assertEqual(denominator,ONE)
                    self.assertTrue(structured_matches(q['answer'],q['response'],q['answer']))
                    self.assertFalse(structured_matches(str(2*a*b),q['response'],q['answer']),'One mixed coefficient is not the whole expansion')
                    if family is M.square_expand:
                        missing=f'{a*a}*x^2+{b*b}*y^2';self.assertFalse(structured_matches(missing,q['response'],q['answer']))
                    with self.assertRaises(AnswerError):structured_matches('('+q['answer']+')*x^0',q['response'],q['answer'])
        self.assertEqual(signs,{False,True})

    def test_old_five_hundred_seeds_and_public_new_families(self):
        topic='g7-algebraic-identities-complete'
        old=(M.cube_expand,M.cubes_factor,M.nested_difference_squares,M.perfect_square_factor,M.identity_chain)
        self.assertEqual(M.FAMILIES[topic][:5],old)
        for index,family in enumerate(old):
            for i in range(10):
                for j in range(10):
                    q=generate(topic,index*100+i*10+j);original=family(i,j)
                    for key in ('answer','response','hints','solution'):self.assertEqual(q[key],original[key])
        with tempfile.TemporaryDirectory() as directory:
            for seed in (556,656):
                store=StudyStore(directory);q=generate(topic,seed)
                state=store.start({'mode':'practice','topics':[topic],'count':1,'problemId':f'{topic}:{seed}'})
                self.assertNotIn('answer',state['question']);self.assertNotIn('solution',state['question'])
                result=store.access(state['id'],'answer',{'index':0,'answer':q['answer']});self.assertTrue(result['feedback']['correct'])
                self.assertEqual(StudyStore(directory).access(state['id'])['feedback'],result['feedback'])


if __name__=='__main__':unittest.main()
