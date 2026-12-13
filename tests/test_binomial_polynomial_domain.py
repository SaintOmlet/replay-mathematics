"""Newton expansions remain polynomials on all real x, including x=0."""
import unittest

from backend import complete_grade9 as legacy, numeric_stage4 as current
from backend.grading import AnswerError, structured_matches


class BinomialPolynomialDomain(unittest.TestCase):
    def test_all_two_hundred_keys_and_constant_term_poles(self):
        for family in (legacy.binomial_full,current.binomial_expansion):
            for i in range(10):
                for j in range(10):
                    q=family(i,j)
                    with self.subTest(family=family.__name__,i=i,j=j):
                        self.assertTrue(q['response']['polynomialOnly'])
                        self.assertTrue(structured_matches(q['answer'],q['response'],q['answer']))
                        # Existing expanded-form checks already reject a
                        # factor around the entire sum. This attacks the
                        # constant term, whose syntax was previously accepted.
                        head,separator,constant=q['answer'].rpartition('+')
                        raw=(head+separator if separator else '')+constant+'*x^0'
                        with self.assertRaises(AnswerError):
                            structured_matches(raw,q['response'],q['answer'])

    def test_original_seed_dispatch_and_polynomial_equivalents(self):
        from backend.curriculum import generate
        for topic,index,family in [('g9-course-count-sequences',2,legacy.binomial_full),('g9-binomial-complete',0,current.binomial_expansion)]:
            for i,j in ((0,0),(1,6),(6,4),(9,9)):
                q=family(i,j);registered=generate(topic,index*100+i*10+j)
                self.assertEqual(registered['answer'],q['answer'])
                self.assertEqual(registered['response'],q['response'])
                reordered='+'.join(reversed(q['answer'].split('+')))
                self.assertTrue(structured_matches(reordered,q['response'],q['answer']))


if __name__=='__main__':unittest.main()
