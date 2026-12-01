"""Independent exact identities, rational square oracles, and bounded failures."""
from dataclasses import FrozenInstanceError
from fractions import Fraction as Q
from math import isqrt
from unittest import TestCase, main
from unittest.mock import patch

from backend import exact_radicals as er
from backend.grading import AnswerError


class ExactRadicals(TestCase):
    def test_normalization_rational_roots_and_exact_cancellation(self):
        cases = [
            ("sqrt(8)", "2sqrt(2)"), ("sqrt(8/9)", "2/3*sqrt2"),
            ("sqrt(2/3)", "sqrt6/3"), ("sqrt(8/18)", "2/3"),
            ("sqrt(0)", "0"), ("sqrt(81/100)", "9/10"),
            ("sqrt(72)-sqrt(32)-sqrt(8)", "0"),
            ("3√2/2+√8/4", "2sqrt2"), ("0,5×√8", "√2"),
            ("sqrt(2)*sqrt(3)*sqrt(6)", "6"),
            ("sqrt(2/5)*sqrt(5/8)", "1/2"),
            ("sqrt(sqrt(16))", "2"),
        ]
        for actual, expected in cases:
            with self.subTest(actual=actual):
                self.assertTrue(er.equals(actual, expected))
        self.assertFalse(er.equals("sqrt2+sqrt3", "sqrt5"))
        self.assertFalse(er.equals("sqrt2", "1.4142135623730951"))
        self.assertEqual(er.parse("2/3").as_fraction(), Q(2, 3))
        self.assertEqual(er.parse("sqrt2-sqrt2").as_fraction(), Q(0))

    def test_canonical_representation_is_immutable_and_hash_consistent(self):
        value = er.parse("3sqrt(8)/2+1/3")
        self.assertEqual(value.terms, (((), Q(1,3)), ((2,), Q(3))))
        with self.assertRaises(FrozenInstanceError):
            value.terms = ()
        with self.assertRaises(TypeError):
            er.ExactRadical()
        self.assertEqual(hash(er.parse("1")), hash(1))
        self.assertEqual(hash(er.parse("4/6")), hash(Q(2,3)))
        self.assertEqual(len({er.parse("sqrt8"), er.parse("2sqrt2")}), 1)
        self.assertTrue(value)
        self.assertFalse(er.parse("0"))
        self.assertTrue(er.parse("sqrt9").is_rational)
        self.assertFalse(er.parse("sqrt3").is_rational)
        with self.assertRaises(AnswerError):
            er.parse("sqrt2").as_fraction()

    def test_multiplication_and_squaring_against_integer_oracles(self):
        for numerator in range(0, 25):
            for denominator in range(1, 14):
                value = er.sqrt(Q(numerator, denominator))
                self.assertEqual((value*value).as_fraction(), Q(numerator, denominator))
        for a in range(1, 18):
            for b in range(1, 18):
                product = er.sqrt(a)*er.sqrt(b)
                self.assertEqual(product, er.sqrt(a*b))
        self.assertEqual(er.parse("(1+sqrt2+sqrt3)^2"), er.parse("6+2sqrt2+2sqrt3+2sqrt6"))
        self.assertEqual(er.parse("(sqrt2-sqrt3)(sqrt2+sqrt3)"), -1)
        self.assertEqual((2 + er.sqrt(3)) * (2 - er.sqrt(3)), 1)

    def test_inversion_and_rationalization_of_whole_sums(self):
        for actual, expected in [
            ("1/(sqrt2+sqrt3)", "sqrt3-sqrt2"),
            ("1/(2+sqrt3)", "2-sqrt3"),
            ("1/(sqrt2+sqrt8)", "sqrt2/6"),
            ("1/(1+sqrt2+sqrt3)", "(2+sqrt2-sqrt6)/4"),
            ("(sqrt2+1)/(sqrt2-1)", "3+2sqrt2"),
            ("1/(1/2)", "2"), ("1/(-sqrt2)", "-sqrt2/2"),
        ]:
            with self.subTest(actual=actual):
                self.assertTrue(er.equals(actual,expected))
        for raw in ("1+sqrt2+sqrt3+sqrt5", "2+sqrt2+sqrt3+sqrt5+sqrt7", "sqrt6+sqrt10+sqrt15",
                    "1+sqrt2+sqrt3+sqrt5+sqrt7+sqrt11+sqrt13"):
            value = er.parse(raw)
            self.assertEqual(value*er.inverse(value), 1)
            self.assertEqual(er.inverse(er.inverse(value)), value)
        self.assertEqual(1/er.sqrt(2), er.sqrt(2)/2)
        self.assertEqual(len(er.inverse("1+sqrt2+sqrt3+sqrt5+sqrt7+sqrt11+sqrt13").terms),64)

    def test_precedence_integer_powers_and_domain_before_cancellation(self):
        for raw, wanted in (("-2^2", -4), ("(-2)^2", 4), ("2^3^2",512),
                            ("sqrt2^2",2), ("sqrt2^-2",Q(1,2)), ("0^2",0),
                            ("(sqrt2-sqrt3)^0",1)):
            self.assertEqual(er.parse(raw),wanted)
        for raw in ("0^0", "0^-1", "1/(sqrt8-2sqrt2)", "0/(sqrt8-2sqrt2)",
                    "sqrt(-2)^2", "sqrt(-2)*sqrt(-2)", "sqrt(1-2)",
                    "sqrt(2+sqrt3)", "(sqrt2)^sqrt2", "2^(1/2)"):
            with self.subTest(raw=raw), self.assertRaises(AnswerError):
                er.parse(raw)
        self.assertEqual(er.parse("(sqrt2)^3"),er.parse("2sqrt2"))

    def test_exact_sign_with_independent_rational_square_comparisons(self):
        def oracle(a,b,d):
            if not b:
                return (a>0)-(a<0)
            if not a:
                return (b>0)-(b<0)
            if a>0 and b>0:
                return 1
            if a<0 and b<0:
                return -1
            difference = a*a-b*b*d if a>0 else b*b*d-a*a
            return (difference>0)-(difference<0)
        for d in range(2, 32):
            for numerator in range(-3,4):
                for coefficient in range(-3,4):
                    a,b=Q(numerator,3),Q(coefficient,2)
                    raw=f"({a})+({b})*sqrt({d})"
                    expected=oracle(a,b,d)
                    self.assertEqual(er.sign(raw),expected,(raw,expected))
        self.assertEqual(er.compare("sqrt2+sqrt3","sqrt5"),1)
        self.assertEqual(er.compare("-sqrt2-sqrt3","-sqrt5"),-1)
        self.assertTrue(er.sqrt(2) < Q(3,2))
        self.assertTrue(er.sqrt(2) >= Q(7,5))
        self.assertTrue(er.sqrt(2) == er.parse("sqrt8/2"))

    def test_near_cancellations_refine_certificates_without_float(self):
        scale=10**30
        floor=isqrt(2*scale*scale)
        self.assertLess(floor*floor,2*scale*scale)
        self.assertGreater((floor+1)*(floor+1),2*scale*scale)
        positive=er.parse(f"sqrt2-{floor}/{scale}")
        negative=er.parse(f"sqrt2-{floor+1}/{scale}")
        self.assertEqual(er.sign(positive),1)
        self.assertEqual(er.sign(negative),-1)
        self.assertEqual(er.sign(-positive),-1)
        with self.assertRaises(AnswerError):
            er.sign("sqrt2-7/5",max_bits=1)
        self.assertEqual(er.sign("sqrt2-7/5"),1)
        for wrong in (0,-1,er.MAX_SIGN_BITS+1,1.5,True):
            with self.subTest(wrong=wrong), self.assertRaises(AnswerError):
                er.sign(positive,max_bits=wrong)

    def test_certified_sqrt_bounds_are_rational_and_shrink(self):
        for d in range(1,65):
            previous=None
            for bits in (1,2,8,32):
                lower,upper=er.bounds(er.sqrt(d),bits)
                self.assertIsInstance(lower,Q); self.assertIsInstance(upper,Q)
                self.assertGreaterEqual(lower,0)
                self.assertLessEqual(lower*lower,d)
                self.assertGreaterEqual(upper*upper,d)
                if isqrt(d)**2==d:
                    self.assertEqual(lower,upper)
                else:
                    self.assertLess(lower*lower,d)
                    self.assertGreater(upper*upper,d)
                if previous is not None:
                    self.assertGreaterEqual(lower,previous[0]); self.assertLessEqual(upper,previous[1])
                previous=(lower,upper)
        lower,upper=er.bounds("3sqrt2-5sqrt3/2+7/3",32)
        self.assertLess(lower,upper)
        self.assertLess(upper,3)

    def test_exact_format_round_trips_reasonable_results(self):
        for raw in ("0","-1/3","sqrt(8/9)","1/(sqrt2+sqrt3)","(1+sqrt2+sqrt3)^2",
                    "-sqrt2+sqrt3-sqrt5", "sqrt(999983)*sqrt2"):
            value=er.parse(raw)
            self.assertEqual(er.parse(er.format(value)),value)
            self.assertEqual(str(value),er.format(value))
        self.assertEqual(er.format(er.parse("1/(sqrt2+sqrt3)")),"-sqrt(2) + sqrt(3)")
        self.assertEqual(er.format(er.parse("-1")),"-1")

    def test_malformed_malicious_nonreal_and_excessive_inputs_are_bounded(self):
        invalid=(None,12,{},"", "x+1", "__import__('os')", "sqrt(open(1))", "NaN", "Infinity", "1e3", "1;2", "1..2",
                 "1 2", "sqrt()", "sqrt", "1/0", "2+", "(2", "2)", "2**3", "sqrt(-1)",
                 "2^13", "2^-13", "sqrt(1000001)", "sqrt(1/1000001)", "9"*33,
                 "("*30+"1"+")"*30, "sqrt"*30+"2", "1+"*101+"1", "1"*513,
                 "sqrt2+sqrt3+sqrt5+sqrt7+sqrt11+sqrt13+sqrt17", "(99999999999999999999999999999999)^12")
        for raw in invalid:
            with self.subTest(raw=raw),self.assertRaises(AnswerError):
                er.parse(raw)
        with self.assertRaises(AnswerError):er.rational(0.5)
        with self.assertRaises(AnswerError):er.sqrt(Q(-1))
        with self.assertRaises(AnswerError):er.inverse(0)
        with self.assertRaises(AnswerError):er.rational(1<<513)
        with patch.object(er,"MAX_WORK",1), self.assertRaises(AnswerError):
            er.parse("sqrt2+sqrt3")


if __name__ == "__main__":
    main()
