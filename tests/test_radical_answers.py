import unittest

from backend import radical_answers as grader
from backend.grading import AnswerError


class RadicalAnswers(unittest.TestCase):
    def test_any_uses_exact_values(self):
        self.assertTrue(grader.matches("sqrt(8)/2", {"form":"any"}, "sqrt2"))
        self.assertTrue(grader.matches("1/(sqrt2+sqrt3)", {"form":"any"}, "sqrt3-sqrt2"))
        self.assertFalse(grader.matches("1.4142135623730951", {"form":"any"}, "sqrt2"))
        self.assertFalse(grader.matches(None, {"form":"any"}, "sqrt2"))

    def test_outside_requires_extraction_and_collection(self):
        spec={"kind":"radical","form":"outside"}
        for value in ("2sqrt2", "sqrt2*2", "4sqrt2/2", "(2/3)*sqrt2", "-sqrt2+sqrt3", "2"):
            self.assertTrue(grader.matches(value,spec,value),value)
        for value in ("sqrt8", "sqrt(2*4)", "sqrt(8/4)", "sqrt2*sqrt3", "sqrt2+sqrt2", "2*(sqrt2+sqrt3)",
                      "sqrt1", "sqrt4", "(sqrt2)^3", "sqrt2/(sqrt3)", "0*sqrt2+1"):
            self.assertFalse(grader.matches(value,spec,value),value)
        self.assertFalse(grader.matches("sqrt8",spec,"2sqrt2"))
        self.assertTrue(grader.matches("2sqrt2",spec,"sqrt8"))
        self.assertFalse(grader.matches("sqrt2+sqrt8",spec,"3sqrt2"))

    def test_inside_requires_one_root_and_preserves_negative_sign(self):
        spec={"form":"inside"}
        self.assertTrue(grader.matches("sqrt18",spec,"3sqrt2"))
        self.assertTrue(grader.matches("-sqrt(8/9)",spec,"-2sqrt2/3"))
        self.assertFalse(grader.matches("sqrt18",spec,"-3sqrt2"))
        self.assertFalse(grader.matches("3sqrt2",spec,"sqrt18"))
        self.assertFalse(grader.matches("sqrt2+sqrt8",spec,"sqrt18"))
        self.assertFalse(grader.matches("sqrt(9*2)",spec,"sqrt18"))
        self.assertFalse(grader.matches("2",spec,"sqrt4"))
        with self.assertRaises(AnswerError):grader.matches("sqrt(-18)",spec,"-3sqrt2")

    def test_rationalized_removes_every_radical_denominator(self):
        spec={"form":"rationalized"}
        for value,target in (("sqrt2/2","1/sqrt2"),("(sqrt5+2)/3","1/(3*(sqrt5-2))"),
                             ("3*(sqrt5+2)","3/(sqrt5-2)"),("-sqrt2+sqrt3","1/(sqrt2+sqrt3)")):
            self.assertTrue(grader.matches(value,spec,target),(value,target))
        for value in ("1/sqrt2", "1/(sqrt2+sqrt3)", "sqrt2^-1", "(1+sqrt2)^-1",
                      "sqrt2/(sqrt3-sqrt3+1)", "1/(sqrt4)"):
            self.assertFalse(grader.matches(value,spec,value),value)

    def test_bad_format_and_nonreal_fail_without_feedback_crashes(self):
        for raw in ("__import__('os')", "sqrt(-1)", "1/0", "", "sqrt(2+sqrt3)"):
            with self.subTest(raw=raw),self.assertRaises(AnswerError):
                grader.matches(raw,{"form":"any"},"1")
            self.assertEqual(grader.describe(raw),"—")
        for form in ("unknown",None,[],{}):
            with self.subTest(form=form),self.assertRaises(AnswerError):
                grader.matches("1",{"form":form},"1")
        self.assertEqual(grader.describe(None),"—")
        self.assertEqual(grader.describe(" sqrt8 "),"sqrt8")


if __name__ == "__main__":unittest.main()
