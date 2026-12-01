"""Boundary and canonical-set regressions independent of the content bank."""
import unittest
from fractions import Fraction as Q
from backend import algebraic_sets as sets,exact_radicals as exact
from backend.grading import AnswerError

class AlgebraicSets(unittest.TestCase):
    def test_equivalent_roots_and_forbidden_duplicates(self):
        self.assertTrue(sets.match('-sqrt(8)/2;sqrt(2)',{'kind':'algebraic_roots'},'-sqrt(2);sqrt(2)'))
        for raw in ('sqrt(8);2*sqrt(2)','sqrt(-1)','1/0','__import__(os)'):
            with self.subTest(raw=raw),self.assertRaises(AnswerError):sets.parse_roots(raw)
    def test_open_holes_singletons_and_exact_endpoint_order(self):
        raw='(-inf;sqrt(2)) U (sqrt(8)/2;+inf)'
        value=sets.parse_intervals(raw)
        self.assertEqual(len(value),2)
        self.assertFalse(sets.contains(value,exact.parse('sqrt(2)')))
        self.assertTrue(sets.contains(value,Q(0)))
        self.assertTrue(sets.match(raw,{'kind':'algebraic_intervals'},'R U {sqrt(2)}') is False)
        self.assertTrue(sets.match('[sqrt(2);sqrt(8)/2]',{'kind':'algebraic_intervals'},'{sqrt(2)}'))
        self.assertTrue(sets.match('(-inf;sqrt(2)] U (sqrt(2);+inf)',{'kind':'algebraic_intervals'},'R'))
        for raw in ('[-inf;1]','[sqrt(3);sqrt(2)]','(1;+inf]','[NaN;1]'):
            with self.subTest(raw=raw),self.assertRaises(AnswerError):sets.parse_intervals(raw)
    def test_intersection_union_and_removing_irrational_points(self):
        first=sets.parse_intervals('[-sqrt(3);sqrt(3)]')
        second=sets.parse_intervals('(sqrt(2);+inf)')
        self.assertEqual(sets.intersect(first,second),sets.parse_intervals('(sqrt(2);sqrt(3)]'))
        removed=sets.subtract_points(first,[exact.parse('sqrt(2)')])
        self.assertFalse(sets.contains(removed,exact.parse('sqrt(2)')))
        self.assertTrue(sets.contains(removed,Q(0)))
        with self.assertRaises(AnswerError):sets.finite(1.5)

if __name__=='__main__':unittest.main()
