"""Exact identities and rejection boundaries of the isolated octagon field."""
import unittest
from fractions import Fraction as Q

from backend import exact_radicals as E
from backend import octagon_exact as O
from backend.grading import AnswerError


class OctagonExactTests(unittest.TestCase):
    def test_special_roots_are_exact_conjugates_not_decimal_approximations(self):
        z=O.parse('sqrt(2+sqrt(2))');w=O.parse('sqrt(2-sqrt(2))')
        self.assertEqual(z*z,O.parse('2+sqrt(2)'))
        self.assertEqual(w*w,O.parse('2-sqrt(2)'))
        self.assertEqual(z*w,O.parse('sqrt(2)'))
        self.assertEqual(w/z,O.parse('sqrt(2)-1'))
        self.assertEqual((z/2)**2+(w/2)**2,1)
        self.assertEqual(O.parse('√(2+√2)'),z)
        self.assertEqual(O.parse('sqrt(4+2sqrt(2))'),O.parse('sqrt(2)')*z)
        self.assertEqual(O.parse('sqrt((2-sqrt(2))/4)'),w/2)
        self.assertNotEqual(z,O.parse('1.8477590650225735'))
        with self.assertRaises(AnswerError):E.parse('sqrt(2+sqrt(2))')

    def test_arithmetic_inverse_and_exact_sign_are_consistent(self):
        z=O.Z
        values=[O.coerce(0),O.coerce(3),z,-z,1+z,1-z,2-z,O.parse('sqrt(3)')+Q(3,2)*z]
        for value in values:
            self.assertEqual(O.parse(O.format(value)),value)
            self.assertEqual(value+(-value),0)
            if value:self.assertEqual(value*(1/value),1)
        self.assertGreater(z,Q(9,5));self.assertLess(z,Q(19,10))
        self.assertGreater(2-z,0);self.assertLess(1-z,0)
        self.assertEqual(O.sign(z-z),0)
        self.assertEqual(O.parse('1,25+2sqrt(2+sqrt(2))'),Q(5,4)+2*z)

    def test_bounded_numeric_parser_rejects_unsupported_roots_and_code(self):
        for raw in ('','x','NaN','Infinity',"__import__('os')",'sqrt(2+sqrt(3))',
                    'sqrt(sqrt(2+sqrt(2)))','sqrt(-1)','1/0','0^0','0^-1','2^9',
                    '2^(1/2)','9'*33,'1'*161,'('*22+'1'+')'*22):
            with self.subTest(raw=raw[:40]),self.assertRaises(AnswerError):O.parse(raw)
        with self.assertRaises(AnswerError):O.parse(None)
        with self.assertRaises(AnswerError):O.coerce(1.5)


if __name__=='__main__':unittest.main()
