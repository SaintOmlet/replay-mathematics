"""Real-grader regressions for legacy polynomial tasks and their full domain."""
import unittest

from backend import complete_grade7 as C7,complete_grade8 as C8
from backend.grading import AnswerError,structured_matches


POLYNOMIAL_FAMILIES=(C7.monomial_product,C7.polynomial_add,C7.polynomial_subtract,C7.polynomial_multiply,
                     C7.factor_common,C7.factor_group,C7.factor_cube,C7.binomial_cube,C7.parallel_axiom,
                     C8.factor_full_quadratic,C8.area_model,C8.general_line)


class LegacyPolynomialDomains(unittest.TestCase):
    def test_all_1200_unchanged_keys_and_polynomial_metadata(self):
        for family in POLYNOMIAL_FAMILIES:
            for i in range(10):
                for j in range(10):
                    q=family(i,j)
                    self.assertTrue(q['response'].get('polynomialOnly'),family.__name__)
                    self.assertTrue(structured_matches(q['answer'],q['response'],q['answer']),(family.__name__,i,j))

    def test_canceled_denominators_and_nonpositive_variable_powers_rejected(self):
        for family in POLYNOMIAL_FAMILIES:
            q=family(0,0)
            for tail in ('*(x-100)/(x-100)','*x^0','*x^(-1)*x','*(x+1)^(x-x)',
                         '*(x-x+1)/(x-x+1)'):
                with self.subTest(family=family.__name__,tail=tail),self.assertRaises(AnswerError):
                    structured_matches('('+q['answer']+')'+tail,q['response'],q['answer'])

    def test_equivalent_polynomial_factors_and_constant_fractions_still_work(self):
        examples=[(C7.factor_common,'x*(2*x+6)'),
                  (C7.factor_group,'(2+x)*(3+x^2)'),
                  (C7.factor_cube,'(4*x^2+1+2*x)*(2*x-1)'),
                  (C8.factor_full_quadratic,'(2*x-2)*(x-3)')]
        for family,value in examples:
            q=family(0,0)
            self.assertTrue(structured_matches(value,q['response'],q['answer']))
            self.assertTrue(structured_matches('('+value+')/(1/2)*1/2',q['response'],q['answer']))
        q=C7.polynomial_add(0,0)
        self.assertTrue(structured_matches('2+1*x+5*x^2',q['response'],q['answer']))
        q=C7.monomial_product(0,0)
        self.assertTrue(structured_matches('6*y^2*x^3',q['response'],q['answer']))

    def test_intentionally_rational_and_laurent_lessons_keep_their_format(self):
        for family in (C7.monomial_quotient,C7.rational_add,C7.rational_multiply,C7.rational_divide):
            for i,j in ((0,0),(3,7),(9,9)):
                q=family(i,j)
                self.assertNotIn('polynomialOnly',q['response'])
                self.assertTrue(structured_matches(q['answer'],q['response'],q['answer']))

    def test_rational_original_domains_reject_new_poles_and_keep_inherited_holes(self):
        for family in (C7.rational_add,C7.rational_multiply,C7.rational_divide):
            for i in range(10):
                for j in range(10):
                    q=family(i,j);raw=q['answer'];response=q['response']
                    self.assertIn('originalExcluded',response)
                    self.assertTrue(structured_matches(raw,response,raw))
                    self.assertFalse(structured_matches('('+raw+')*(x-100)/(x-100)',response,raw))
                    self.assertFalse(structured_matches('('+raw+')*(x-100)^0',response,raw))
                    # A canceled factor at an already excluded point creates
                    # no NEW hole: the given domain remains in force.
                    excluded=response['originalExcluded'][0]
                    self.assertTrue(structured_matches('('+raw+')*(x-('+excluded+'))/(x-('+excluded+'))',response,raw))
        q=C7.rational_divide(0,0)
        self.assertFalse(structured_matches('('+q['answer']+')*x^0',q['response'],q['answer']))
        for metadata in (None,'0',[1],[''],['0','0'],['0','1/0']):
            with self.subTest(metadata=metadata),self.assertRaises(AnswerError):
                structured_matches(q['answer'],{**q['response'],'originalExcluded':metadata},q['answer'])

    def test_horizontal_line_legacy_key_and_constant_expression(self):
        q=C8.general_line(2,0)
        self.assertTrue(structured_matches(q['answer'],q['response'],q['answer']))
        self.assertTrue(structured_matches('-3',q['response'],q['answer']))


if __name__=='__main__':unittest.main()
