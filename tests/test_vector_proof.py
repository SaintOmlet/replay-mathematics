import json
import unittest

from backend import vector_proof as proof, vector_proof_curriculum as course
from backend.grading import AnswerError


class VectorProof(unittest.TestCase):
    def test_general_coordinate_identities_and_typed_operations(self):
        E=proof.expression
        self.assertTrue(proof.equal(E('dot(2u+3v,w)'),E('2*dot(u,w)+3*dot(v,w)')))
        self.assertTrue(proof.equal(E('dot(u,v)'),E('p*r+q*s')))
        self.assertTrue(proof.equal(E('u/2+v/2'),E('(u+v)/2')))
        self.assertTrue(proof.equal(E('0*u'),E('0')))
        self.assertTrue(proof.equal(E('dot(u,v)','orthogonal'),E('0','orthogonal')))
        self.assertFalse(proof.equal(E('dot(u,v)'),E('0')))
        for source in ('u*v','dot(p,u)','u+1','u^2','u/p','u/(p-p+1)',
                       'p/p','p^0','p^(-1)','p^(q-q+2)','0^0','1/0',
                       '__import__(p)','dot(u,v,w)','dot(u)','w','9'*25):
            with self.subTest(source=source),self.assertRaises(AnswerError):
                E(source,'parameter')
        self.assertTrue(proof.equal(E('2^(-2)'),E('1/4')))

    def test_forms_domain_and_false_early_do_not_hide_late_format(self):
        task=course.distributive(0,0);data=json.loads(task['answer']);response=task['response']
        data['left']='dot(u+v,w)'
        with self.assertRaises(AnswerError):proof.matches(json.dumps(data),response)
        for bad in ('p/p*(p*t+r*t+q*z+s*z)','p^(r-r+1)','p^0','p*(p-1)*(p-2)*(p-3)*(p-4)'):
            changed={**json.loads(task['answer']),'left':bad}
            if bad.startswith('p*('):self.assertFalse(proof.matches(json.dumps(changed),response))
            else:
                with self.assertRaises(AnswerError):proof.matches(json.dumps(changed),response)
        changed={**json.loads(task['answer']),'left':'1','difference':'p+'}
        with self.assertRaises(AnswerError):proof.matches(json.dumps(changed),response)

    def test_given_norm_equality_requires_nontrivial_symbolic_residual(self):
        for family in (course.rhombus,course.isosceles,course.thales):
            task=family(2,4);data=json.loads(task['answer']);response=task['response']
            self.assertTrue(proof.matches(task['answer'],response,'unused target'))
            # The dot is zero on the premise variety, not identically zero
            # over arbitrary coordinate tuples. Replacing its derivation by
            # the word/numeral zero discards the essential hypothesis step.
            self.assertFalse(proof.matches(json.dumps({**data,'residual':'0'}),response))
            self.assertFalse(proof.matches(json.dumps({**data,'premise':'0'}),response))
            self.assertFalse(proof.matches(json.dumps({**data,'witness':'0'}),response))
            self.assertFalse(proof.matches(json.dumps({**data,'reason':'numeric_trials'}),response))
        task=course.rhombus(1,2);data=json.loads(task['answer'])
        data['first']='2*(u+3*v/2)';data['second']='-3*v+2*u';data['witness']='2/2'
        self.assertTrue(proof.matches(json.dumps(data),task['response']))

    def test_zero_case_is_not_only_zero_input_vectors(self):
        task=course.positive(0,0);data=json.loads(task['answer'])
        self.assertTrue(proof.matches(task['answer'],task['response']))
        self.assertFalse(proof.matches(json.dumps({**data,'zero':'u_and_v_zero'}),task['response']))
        # Nonzero opposite vectors also make u+v zero.
        self.assertTrue(proof.equal(proof.expression('dot(u-u,u-u)'),proof.expression('0')))

    def test_bounded_strict_json_and_safe_feedback(self):
        task=course.midline(0,0);data=json.loads(task['answer']);response=task['response']
        for raw in ('{}','[]','null',1,{},task['answer']+' '*4097,'{"first":"u","first":"u"}',
                    json.dumps({**data,'first':{'nested':'u'}}),json.dumps({**data,'extra':'0'}),
                    json.dumps({**data,'first':'x'*241}),json.dumps({**data,'first':'('*30+'u'+')'*30})):
            with self.subTest(raw=str(raw)[:50]),self.assertRaises(AnswerError):proof.matches(raw,response)
            self.assertEqual(proof.describe(raw,response),'—')
        self.assertFalse(proof.matches(None,response));self.assertEqual(proof.describe(None,response),'—')
        self.assertIn('параллельны',proof.describe(task['answer'],response))


if __name__=='__main__':unittest.main()
