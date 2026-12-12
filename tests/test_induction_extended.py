import json
import unittest

from backend import induction_extended as proof
from backend import induction_extended_curriculum as course
from backend.grading import AnswerError


class InductionExtended(unittest.TestCase):
    def test_algebraically_equivalent_authored_divisibility_steps(self):
        item=course.power_difference(1,2);data=json.loads(item['answer'])
        self.assertTrue(proof.matches(item['answer'],item['response']))
        # a=5,b=3,m=2. Equivalent hypothesis and non-expanded substitution.
        data['hypothesis']='-2*u+2*v=-4*k'
        data['substitution']='2*(5*k+v)';data['nextWitness']='v+5*k'
        self.assertTrue(proof.matches(json.dumps(data),item['response']))
        for field,value in [('hypothesis','0=0'),('nextWitness','5*k+v+1'),('substitution','10*k+3*v'),
                            ('integerReason','samples'),('scope','some'),('baseQuotient','0')]:
            altered={**data,field:value}
            self.assertFalse(proof.matches(json.dumps(altered),item['response']),field)

    def test_odd_power_witness_may_have_negative_coefficient(self):
        item=course.odd_power_sum(7,0)
        self.assertIn('(-8)*v',json.loads(item['answer'])['nextWitness'])
        self.assertTrue(proof.matches(item['answer'],item['response']))
        altered=json.loads(item['answer']);altered['nextWitness']=altered['nextWitness'].replace('(-8)','(8)')
        self.assertFalse(proof.matches(json.dumps(altered),item['response']))

    def test_inequality_proves_nonnegative_not_zero_difference(self):
        item=course.exponential_square(0,0)
        self.assertTrue(proof.matches(item['answer'],item['response']))
        data=json.loads(item['answer'])
        self.assertNotEqual(data['gap'],'0');self.assertNotEqual(data['shiftedGap'],'0')
        for field,value in [('multiplier','-2'),('gap','0'),('shiftedGap','0'),('scope','some'),('rule','automatic'),('lowerBound','2*(x*x)')]:
            self.assertFalse(proof.matches(json.dumps({**data,field:value}),item['response']),field)
        # Perturbation vanishes at x=0,1,2,3,4; symbolic coefficients still reject it.
        bad=data['shiftedGap']+'+x*(x-1)*(x-2)*(x-3)*(x-4)'
        self.assertFalse(proof.matches(json.dumps({**data,'shiftedGap':bad}),item['response']))

    def test_wrong_early_number_does_not_mask_late_format_error(self):
        item=course.exponential_linear(0,0);data=json.loads(item['answer'])
        data['baseLeft']='0';data['shiftedGap']='x+'
        with self.assertRaises(AnswerError):proof.matches(json.dumps(data),item['response'])

    def test_malformed_excessive_and_domain_losing_steps(self):
        item=course.power_difference(0,0);data=json.loads(item['answer'])
        invalid=['{}','[]','null',1,{},item['answer']+' '*4097,'{"n0":"1","n0":"2"}']
        for raw in invalid:
            with self.subTest(raw=raw),self.assertRaises(AnswerError):proof.matches(raw,item['response'])
            self.assertEqual(proof.describe(raw,item['response']),'—')
        for value in ('u/u*(u-v)=1*k','u-v==k','__import__(u)=k','u^0-v=k','u/v=k'):
            with self.subTest(value=value),self.assertRaises(AnswerError):
                proof.matches(json.dumps({**data,'hypothesis':value}),item['response'])
        self.assertFalse(proof.matches(None,item['response']))
        self.assertEqual(proof.describe(None,item['response']),'—')


if __name__=='__main__':unittest.main()
