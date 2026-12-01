"""Independent evaluation of all authored induction certificates and mutations."""
import ast
import json
import unittest
from fractions import Fraction as Q
from backend import proof_and_models as course
from backend.induction_answers import matches
from backend.grading import AnswerError,structured_matches


def calculate(raw,x):
    def visit(node):
        if isinstance(node,ast.Constant) and type(node.value) is int:return Q(node.value)
        if isinstance(node,ast.Name) and node.id=='x':return Q(x)
        if isinstance(node,ast.UnaryOp) and isinstance(node.op,(ast.USub,ast.UAdd)):
            return (-1 if isinstance(node.op,ast.USub) else 1)*visit(node.operand)
        if isinstance(node,ast.BinOp):
            a,b=visit(node.left),visit(node.right)
            if isinstance(node.op,ast.Add):return a+b
            if isinstance(node.op,ast.Sub):return a-b
            if isinstance(node.op,ast.Mult):return a*b
            if isinstance(node.op,ast.Div):return a/b
            if isinstance(node.op,ast.Pow) and b.denominator==1:return a**int(b)
        raise AssertionError(ast.dump(node))
    return visit(ast.parse(raw.replace('^','**'),mode='eval').body)


class InductionTests(unittest.TestCase):
    def test_all_400_certificates_from_original_sum_or_recurrence(self):
        for family in course.FAMILIES[course.ID]:
            for i in range(10):
                for j in range(10):
                    task=family(i,j);response=task['response'];given=response['given'];a=json.loads(task['answer']);start=int(given['start'])
                    with self.subTest(family=family.__name__,i=i,j=j):
                        self.assertTrue(structured_matches(task['answer'],response,'deliberately unused target'))
                        self.assertEqual(Q(a['n0']),start)
                        left=calculate(given['term'],start) if given['mode']=='sum' else Q(given['baseValue'])
                        self.assertEqual(Q(a['baseLeft']),left);self.assertEqual(Q(a['baseRight']),left)
                        running=Q(0) if given['mode']=='sum' else Q(given['baseValue'])
                        for n in range(start,start+9):
                            if given['mode']=='sum':running+=calculate(given['term'],n)
                            elif n>start:running+=calculate(given['term'],n-1)
                            self.assertEqual(calculate(given['closed'],n),running)
                            self.assertEqual(calculate(a['hypothesis'],n),running)
                            next_term=calculate(given['term'],n+1 if given['mode']=='sum' else n)
                            self.assertEqual(calculate(a['nextTerm'],n),next_term)
                            self.assertEqual(calculate(a['unfolded'],n),running+next_term)
                            self.assertEqual(calculate(a['nextClaim'],n),calculate(given['closed'],n+1))
                            self.assertEqual(calculate(a['difference'],n),0)
                        # Every independently authored field is required.
                        for key in a:
                            changed=dict(a)
                            changed[key]=str(Q(a[key])+1) if key in ('n0','baseLeft','baseRight') else {'scope':'sample','principle':'examples'}.get(key,'('+a[key]+')+1')
                            self.assertFalse(matches(json.dumps(changed),response),key)

    def test_equivalent_forms_and_expansion_are_distinguished(self):
        task=course.linear_sum(0,4);a=json.loads(task['answer']);response=task['response']
        a['hypothesis']='('+a['hypothesis']+')+0';a['nextClaim']='('+a['nextClaim']+')*1'
        self.assertTrue(matches(json.dumps(a),response))
        a['unfolded']='('+a['hypothesis']+')+('+a['nextTerm']+')'
        self.assertFalse(matches(json.dumps(a),response))
        a['unfolded']=json.loads(task['answer'])['unfolded']
        a['hypothesis']='('+a['hypothesis']+')+0/(x-2)'
        with self.assertRaises(AnswerError):matches(json.dumps(a),response)

    def test_malformed_and_false_public_claim_cannot_pass(self):
        task=course.square_sum(2,3);a=json.loads(task['answer']);response=task['response']
        for raw in ('{}','[]','{"n0":"1","n0":"1"}',task['answer'][:-1],task['answer']+' '*513):
            with self.assertRaises(AnswerError):matches(raw,response)
        # Even a fully consistent student claim cannot override the actual
        # source statement: its own base and polynomial identity must hold.
        response={**response,'given':{**response['given'],'closed':'x'}}
        self.assertFalse(matches(json.dumps(a),response))


if __name__=='__main__':unittest.main()
