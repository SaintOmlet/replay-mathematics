"""Exact composite function answers, malformed fields, and domain preservation."""
import json
import unittest

from backend.function_answers import matches, describe
from backend.grading import AnswerError


def response(*fields):
    return {"kind": "function", "fields": list(fields)}


def field(key, kind, label=None, **extra):
    return {"key": key, "kind": kind, "label": label or key, **extra}


def answer(**values):
    return json.dumps(values, ensure_ascii=False)


class FunctionAnswers(unittest.TestCase):
    def test_full_domains_ranges_and_equivalent_unions(self):
        spec = response(field("domain", "interval_set", "D"), field("range", "interval_set", "E"))
        target = answer(domain="[-2;1) U (1;4]", range="(-inf;-1/3] U [1/3;+inf)")
        equivalent = answer(domain="(1;4] U [-2;0] U (0;1)", range="[1/3;+inf) U (-inf;-1/3]")
        self.assertTrue(matches(equivalent,spec,target))
        self.assertFalse(matches(answer(domain="[-2;4]",range="(-inf;-1/3] U [1/3;+inf)"),spec,target))
        self.assertFalse(matches(answer(domain="[-2;1) U (1;4]",range="(-inf;-1/3) U [1/3;+inf)"),spec,target))
        self.assertIn("D:",describe(target,spec)); self.assertIn("E:",describe(target,spec))

    def test_numbers_roots_and_choices_are_exact(self):
        spec = response(field("n","number"), field("roots","roots"),
                        field("type","choice","Вид",options=[{"value":"yes","label":"Функция"},{"value":"no","label":"Не функция"}]))
        target = answer(n="2/3", roots="-2;0;2", type="yes")
        self.assertTrue(matches(answer(n="4/6", roots="{2;−2;0}", type="yes"),spec,target))
        self.assertFalse(matches(answer(n="0.6666666667", roots="-2;0;2", type="yes"),spec,target))
        self.assertFalse(matches(answer(n="2/3", roots="-2;0", type="yes"),spec,target))
        self.assertFalse(matches(answer(n="2/3", roots="-2;0;2", type="no"),spec,target))
        self.assertIn("Вид: Функция",describe(target,spec))
        self.assertTrue(matches(answer(n="0"),response(field("n","number")),answer(n="0.0")))

    def test_empty_singleton_and_constant_ranges(self):
        spec=response(field("domain","interval_set"),field("range","interval_set"))
        self.assertTrue(matches(answer(domain="R",range="{3}"),spec,answer(domain="(-inf;+inf)",range="[3;3]")))
        self.assertTrue(matches(answer(domain="∅",range="∅"),spec,answer(domain="нет решений",range="{}")))
        self.assertFalse(matches(answer(domain="R",range="[3;4]"),spec,answer(domain="R",range="{3}")))

    def test_polynomials_accept_exact_equivalence(self):
        spec=response(field("formula","expression","Формула"))
        for actual,expected in [("2(x+1)-3", "2x-1"),("(x+1)^2","x^2+2x+1"),
                                ("x/(1/(1/2))","x/2"),("0,5x+1/3","x/2+2/6"),
                                ("2^-2*x","x/4"),("x^3-x^3+3x","3*x")]:
            with self.subTest(actual=actual):
                self.assertTrue(matches(answer(formula=actual),spec,answer(formula=expected)))
        self.assertFalse(matches(answer(formula="2x+1"),spec,answer(formula="2x-1")))
        self.assertFalse(matches(answer(formula="x^2"),spec,answer(formula="x")))

    def test_hidden_domain_holes_are_rejected(self):
        spec=response(field("formula","expression"))
        for value in ("x/x", "(x^2-1)/(x-1)", "x/(x-x+1)", "x^-1*x",
                      "x^0", "(x+1)^0", "(1/x)^0", "x^(x-x+1)", "x^(-1+1)"):
            with self.subTest(value=value),self.assertRaises(AnswerError):
                matches(answer(formula=value),spec,answer(formula="1"))

    def test_invalid_later_field_is_not_masked_by_wrong_first_answer(self):
        spec=response(field("first","number"),field("later","interval_set"))
        target=answer(first="1",later="[0;1]")
        self.assertFalse(matches(answer(first="2",later="[0;1]"),spec,target))
        with self.assertRaises(AnswerError):
            matches(answer(first="2",later="[not;a set]"),spec,target)
        with self.assertRaises(AnswerError):
            matches(answer(first="2",later="[0;1]"),spec,answer(first="1",later="oops"))

    def test_strict_json_shape_types_duplicates_and_lengths(self):
        spec=response(field("n","number"))
        target=answer(n="1")
        malformed=["", "not JSON", '[]', 'null', '1', '{}', '{"n":"1","n":"2"}',
                   '{"n":"1","extra":"2"}', '{"n":1}', '{"n":true}', '{"n":null}',
                   '{"n":NaN}', '{"n":Infinity}', '{"n":[]}', '{"n":{"inner":"1"}}',
                   '{"n":{"a":"1","a":"2"}}', answer(n=" "), answer(n="1"*161),
                   ' '*513+target, 1, {}, []]
        for value in malformed:
            with self.subTest(value=value),self.assertRaises(AnswerError):
                matches(value,spec,target)
        wide=response(field("a","number"),field("b","number"),field("c","number"),field("d","number"))
        too_large=answer(a="1"*150,b="1"*150,c="1"*150,d="1"*150)
        self.assertGreater(len(too_large),512)
        with self.assertRaises(AnswerError): matches(too_large,wide,too_large)

    def test_field_parsing_rejects_nonfinite_unknown_and_malicious_inputs(self):
        cases=[("number","NaN"),("number","inf"),("number","1/0"),("number","hello"),
               ("roots","1;1"),("interval_set","[-inf;1]"),("interval_set","[2;1]"),
               ("expression","__import__('os')"),("expression","x^1000000"),
               ("expression","y+1"),("expression","x^1.5"),("expression","0^0")]
        for kind,value in cases:
            spec=response(field("v",kind))
            with self.subTest(kind=kind,value=value),self.assertRaises(AnswerError):
                matches(answer(v=value),spec,answer(v="1"))
        spec=response(field("v","choice",options=[{"value":"a","label":"A"}]))
        with self.assertRaises(AnswerError): matches(answer(v="other"),spec,answer(v="a"))

    def test_feedback_is_safe_for_missing_or_damaged_saved_answers(self):
        spec=response(field("n","number","Число"))
        self.assertFalse(matches(None,spec,answer(n="1")))
        for value in (None,"oops",'{}',answer(n="NaN"),{"n":"1"}):
            self.assertEqual(describe(value,spec),"—")
        self.assertEqual(describe(answer(n="4/6"),spec),"Число: 2/3")
        self.assertEqual(describe(answer(n="1"),{"fields":"invalid"}),"—")

    def test_invalid_response_schema_is_rejected(self):
        for spec in ({},response(),response(field("n","unknown")),response(field("n","number"),field("n","number")),
                     response(field("v","choice",options=[])),
                     response(field("v","choice",options=[{"value":"a","label":"A"},{"value":"a","label":"B"}]))):
            with self.subTest(spec=spec),self.assertRaises(AnswerError):
                matches(answer(n="1"),spec,answer(n="1"))


if __name__ == "__main__":
    unittest.main()
