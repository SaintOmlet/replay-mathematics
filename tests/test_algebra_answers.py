"""Domain and form counterexamples for exact composite rational answers."""
import json
import unittest
from fractions import Fraction as Q

from backend.algebra_answers import matches,describe,restrictions,rational_zeros
from backend.grading import AnswerError


def spec(form='any'):
    return {'kind':'algebra','fields':[{'key':'expression','kind':'expression','label':'Выражение','variables':['x'],'form':form},
                                      {'key':'excluded','kind':'roots','label':'Запреты'}]}


def payload(expression,excluded='∅'):
    return json.dumps({'expression':expression,'excluded':excluded})


class AlgebraAnswersTests(unittest.TestCase):
    def test_equivalence_preserves_declared_original_domain_and_detects_new_holes(self):
        target=payload('x+1','{1}')
        self.assertTrue(matches(payload('(x^2-1)/(x-1)','1'),spec(),target))
        self.assertTrue(matches(payload('1+x','1'),spec(),target))
        self.assertFalse(matches(payload('x+1','∅'),spec(),target))
        self.assertFalse(matches(payload('x+1','1;2'),spec(),target))
        self.assertFalse(matches(payload('(x+1)*(x-2)/(x-2)','1'),spec(),target))
        self.assertFalse(matches(payload('x+1+0/(x-2)','1'),spec(),target))
        self.assertFalse(matches(payload('x+1+0*(x-2)^0','1'),spec(),target))
        self.assertFalse(matches(payload('x+1+0*(x-2)^(-1)','1'),spec(),target))
        self.assertTrue(matches(payload('(x+1)*(x-1)/(x-1)','1'),spec(),target))

    def test_nested_division_zero_and_negative_powers_keep_all_syntactic_restrictions(self):
        cases={
            '1/((x-1)/(x-2))':{1,2},
            '((x-1)/(x-2))^(-1)':{1,2},
            '((x-1)/(x-2))^0':{1,2},
            '((x-1)/(x-2))^2':{2},
            '(x-1)^0':{1},
            '(1/(x-1))^0':{1},
            '(x-1)^2':set(),
            '(x-1)/(x-1)':{1},
            '1/(x^2+1)':set(),
            '1/(2*x-1)':{Q(1,2)},
            '1/(x^2-3*x+2)':{1,2},
            '1/((x-1)^2*(x+2)^2)':{1,-2},
            '1/((x-1)*(2*x-1)*(x+2)*(x-3))':{1,Q(1,2),-2,3},
        }
        for expression,expected in cases.items():
            with self.subTest(expression=expression):self.assertEqual(restrictions(expression)[1],expected)
        target=payload('(x-2)/(x-1)','{1;2}')
        self.assertTrue(matches(payload('1/((x-1)/(x-2))','{2;1}'),spec('reduced'),target))

    def test_full_reduction_is_enforced_without_losing_original_exclusions(self):
        target=payload('x+1','{1}')
        self.assertFalse(matches(payload('(x^2-1)/(x-1)','1'),spec('reduced'),target))
        self.assertTrue(matches(payload('x+1','1'),spec('reduced'),target))
        self.assertTrue(matches(payload('(2*x+2)/2','1'),spec('reduced'),target))
        zero=payload('0','{1}')
        self.assertFalse(matches(payload('0/(x-1)','1'),spec('reduced'),zero))
        self.assertTrue(matches(payload('0','1'),spec('reduced'),zero))
        expanded=payload('x^2+2*x+1')
        self.assertFalse(matches(payload('(x+1)^2'),spec('expanded'),expanded))
        self.assertTrue(matches(expanded,spec('expanded'),expanded))

    def test_unsupported_domains_are_explicit_errors_instead_of_approximations(self):
        for expression in ('1/(x^2-2)','1/(x^3+x+1)','1/(x^5-1)','1/(x-1000001)^3'):
            with self.subTest(expression=expression),self.assertRaises(AnswerError):restrictions(expression)
        for expression in ('1/(x-x)','(x-x)^0','1/0','1/(y-1)','1/(x^2-2)+0'):
            with self.subTest(expression=expression),self.assertRaises(AnswerError):restrictions(expression)
        self.assertEqual(rational_zeros({(0,):Q(1)}),set())

    def test_all_fields_are_parsed_and_json_schema_is_strict(self):
        target=payload('x+1','1')
        malformed=(None,'[]','null','{}','{"expression":"x+1"}',
                   '{"expression":"x+1","excluded":"1","extra":"x"}',
                   '{"expression":"x+1","expression":"x+2","excluded":"1"}',
                   '{"expression":2,"excluded":"1"}',payload('x+1','1;1'),payload('x+','∅'),'x'*513)
        for raw in malformed:
            if raw is None:self.assertFalse(matches(raw,spec(),target));continue
            with self.subTest(raw=str(raw)[:50]),self.assertRaises(AnswerError):matches(raw,spec(),target)
        bad=spec();bad['fields'][0]['variables']=['x','y']
        with self.assertRaises(AnswerError):matches(target,bad,target)
        self.assertEqual(describe('<script>',spec()),'—')
        self.assertIn('Запреты: 1',describe(target,spec()))


if __name__=='__main__':unittest.main()
