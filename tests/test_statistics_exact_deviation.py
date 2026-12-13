"""Independent mean-square oracles and unchanged legacy seed contracts."""
from fractions import Fraction as Q
from math import isqrt
import re
import unittest

from backend import complete_grade8 as C,exact_radicals as E
from backend.grading import AnswerError,structured_matches


class ExactStandardDeviation(unittest.TestCase):
    def test_all_200_new_keys_from_visible_observations_and_frequency_tables(self):
        counts={'irrational':0,'zero':0};seen=set()
        for family in (C.standard_deviation_raw,C.standard_deviation_weighted):
            for i in range(10):
                for j in range(10):
                    q=family(i,j);self.assertNotIn(q['ru'],seen);seen.add(q['ru'])
                    if family==C.standard_deviation_raw:
                        text=q['ru'].split(': ',1)[1].split('. Найди',1)[0]
                        observations=list(map(int,text.split(', ')))
                    else:
                        text=q['ru'].split('»: ',1)[1].split('. Найди',1)[0]
                        rows=[tuple(map(int,row.split(': '))) for row in text.split(', ')]
                        observations=[x for x,frequency in rows for _ in range(frequency)]
                    total=len(observations);mean=Q(sum(observations),total)
                    # Independent second-moment identity, rather than the
                    # production centered sum-of-squares implementation.
                    variance=Q(sum(x*x for x in observations),total)-mean*mean
                    sigma=E.parse(q['answer']);self.assertGreaterEqual(sigma,0);self.assertEqual(sigma*sigma,E.rational(variance))
                    self.assertTrue(structured_matches(q['answer'],q['response'],q['answer']))
                    self.assertLessEqual(len(q['answer']),512)
                    if not variance:
                        counts['zero']+=1;self.assertFalse(structured_matches('1',q['response'],q['answer']))
                    else:
                        self.assertFalse(structured_matches('-('+q['answer']+')',q['response'],q['answer']))
                        # Unbiased sample deviation has a different divisor.
                        wrong=E.format(E.sqrt(variance*total/(total-1)))
                        self.assertFalse(structured_matches(wrong,q['response'],q['answer']))
                        if isqrt(variance.numerator)**2!=variance.numerator or isqrt(variance.denominator)**2!=variance.denominator:
                            counts['irrational']+=1
                            self.assertFalse(structured_matches('1.23456789',q['response'],q['answer']))
        self.assertEqual(len(seen),200);self.assertEqual(counts['zero'],40);self.assertGreater(counts['irrational'],100)

    def test_old_family_indices_and_all_300_existing_keys_are_preserved(self):
        families=C.FAMILIES['g8-course-statistics']
        self.assertEqual(families[:3],(C.histogram_heights,C.cumulative_counts,C.variance_deviation))
        self.assertEqual(families[3:],(C.standard_deviation_raw,C.standard_deviation_weighted))
        self.assertEqual(C.LEVELS_BY_TOPIC['g8-course-statistics'][:3],('easy','medium','medium'))
        for family in families[:3]:
            for i in range(10):
                for j in range(10):
                    q=family(i,j);self.assertTrue(structured_matches(str(q['answer']),q['response'],q['answer']))
        q=C.variance_deviation(0,0);self.assertEqual(q['answer'],'4/9;2/3')

    def test_equivalent_exact_forms_and_malformed_input(self):
        q=C.standard_deviation_raw(0,1)
        sigma=E.parse(q['answer']);variance=(sigma*sigma).as_fraction()
        self.assertTrue(structured_matches(f'sqrt({variance})',q['response'],q['answer']))
        for raw in ('__import__(1)','sqrt(-1)','1/0','sqrt(', 'x','1'*513):
            with self.assertRaises(AnswerError):structured_matches(raw,q['response'],q['answer'])


if __name__=='__main__':unittest.main()
