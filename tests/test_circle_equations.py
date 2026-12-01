"""Independent geometric examples for exact whole-circle-equation answers."""
import unittest
from fractions import Fraction

from backend.circle_equations import matches, describe
from backend.grading import AnswerError


SPEC = {"kind": "circle_equation"}


class CircleEquations(unittest.TestCase):
    def test_equivalent_canonical_expanded_scaled_and_reversed(self):
        target = "(x-2)^2+(y+3)^2=25"
        answers = [
            target, "x²+y²-4x+6y-12=0", "25=(y+3)^2+(x-2)^2",
            "2x^2+2y^2-8x+12y=24", "-3x^2-3y^2+12x-18y=-36",
            "x^2+y^2=4x-6y+12", "(x-2)^2/2+(y+3)^2/2=25/2",
            "0,5x^2+0,5y^2-2x+3y=6", "(x−2)²+(y+3)²=25",
            "(1/2)*(x-2)^2+(1/2)*(y+3)^2=25/2",
            "(x-2)^2/(1/(1/2))+(y+3)^2/(1/(1/2))=25/2",
            "2^-1*((x-2)^2+(y+3)^2)=25/2",
            "(x-2)^2+(y+3)^2+x^3=25+x^3",
        ]
        for answer in answers:
            with self.subTest(answer=answer):
                self.assertTrue(matches(answer, SPEC, target))

    def test_independent_centers_radii_and_signs(self):
        # Circle coefficients come from h,k,r rather than from the parser.
        # Independently verify four geometric points before checking the
        # expanded equation against canonical/scaled forms.
        for h in (Fraction(-3), Fraction(0), Fraction(2, 3)):
            for k in (Fraction(-5, 2), Fraction(0), Fraction(4)):
                for radius in (Fraction(1, 2), Fraction(2), Fraction(7, 3)):
                    constant = h*h + k*k - radius*radius
                    for px, py in ((h+radius,k),(h-radius,k),(h,k+radius),(h,k-radius)):
                        self.assertEqual(px*px+py*py-2*h*px-2*k*py+constant, 0)
                    expanded = f"x^2+y^2+({-2*h})*x+({-2*k})*y+({constant})=0"
                    canonical = f"(x-({h}))^2+(y-({k}))^2={radius*radius}"
                    self.assertTrue(matches(expanded,SPEC,canonical))
                    self.assertTrue(matches(f"0=-7*({expanded.split('=')[0]})",SPEC,canonical))

    def test_different_circle_and_non_circle_loci(self):
        target = "x^2+y^2=1"
        for answer in (
            "x^2+y^2=2", "(x-1)^2+y^2=1", "x^2+(y+1)^2=1",
            "x^2+2y^2=1", "x^2-y^2=1", "x^2+y^2+xy=1",
            "x^2+y^2+0.0000000001xy=1", "y=x^2", "x+y=1",
            "x^2+y^2=0", "x^2+y^2=-1", "x^2+y^2+2x+2y+2=0",
            "0=0", "1=0", "x=x", "(x^2+y^2-1)*x=0",
            "(x^2+y^2-1)*(x^2+y^2+1)=0", "(x^2+y^2-1)^2=0",
        ):
            with self.subTest(answer=answer):
                self.assertFalse(matches(answer,SPEC,target))
        # Algebraically equivalent non-circles are never accepted as targets.
        self.assertFalse(matches("x^2+y^2=0",SPEC,"x^2+y^2=0"))

    def test_no_lost_domain_in_denominators_or_powers(self):
        target = "x^2+y^2=1"
        for answer in (
            "(x^2+y^2)/x=1/x", "x/x*(x^2+y^2)=1",
            "x^2+y^2+(x/x-1)=1", "(x^2+y^2)/(x-x+1)=1",
            "(x^2+y^2)*(x^-1*x)=1", "(x^2+y^2)*(y^-2*y^2)=1",
            "(x^2+y^2)*x^0=1", "x^2+y^2+(1/x)^0=1+1",
            "x^(x-x+2)+y^2=1", "(x^2+y^2)*(x/x)^-1=1",
        ):
            with self.subTest(answer=answer):
                self.assertFalse(matches(answer,SPEC,target))
        # Constant fractions and cancellation do not create forbidden points.
        self.assertTrue(matches("(x^2+y^2)/(3-2)=1",SPEC,target))
        self.assertTrue(matches("(x^2+y^2)*((2-1)^-2)=1",SPEC,target))

    def test_malformed_or_excessive_input_is_bounded(self):
        target="x^2+y^2=1"
        for answer in (
            "x^2+y^2==1", "x=y=1", "x^2+y^2", "=1", "x^2+y^2=",
            "x^2+y^2=1/0", "x^2+y^2=0^0", "x^2+y^2=__import__('os')",
            "x^2+y^2=print(1)", "z^2+y^2=1", "x^2+y^2=1;1",
            "("*40+"x"+")"*40+"+y^2=1", "x^999999+y^2=1",
            "9"*100+"x^2+y^2=1", "x"*1001+"=1", 12, {}, [],
        ):
            with self.subTest(answer=answer), self.assertRaises(AnswerError):
                matches(answer,SPEC,target)

    def test_none_and_plain_description(self):
        self.assertFalse(matches(None,SPEC,"x^2+y^2=1"))
        self.assertEqual(describe("  (x-2)^2+y^2=9  "),"(x-2)^2+y^2=9")
        self.assertEqual(describe(None),"")


if __name__ == "__main__":
    unittest.main()
