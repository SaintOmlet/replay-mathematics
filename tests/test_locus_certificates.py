import copy
import json
import unittest
from fractions import Fraction as Q

from backend import locus_certificates as M
from backend.expressions import Expression
from backend.grading import AnswerError


def coefficients(raw,variables):
    value=Expression(raw,variables);numerator,denominator=value.value;zero=(0,)*len(variables)
    return {powers:coefficient/denominator[zero] for powers,coefficient in numerator.items() if coefficient}
def product(first,second):
    result={}
    for p,a in first.items():
        for q,b in second.items():
            powers=tuple(x+y for x,y in zip(p,q));result[powers]=result.get(powers,0)+a*b
    return {powers:value for powers,value in result.items() if value}


class LocusCertificateTests(unittest.TestCase):
    def test_five_hundred_against_independent_expanded_coefficients(self):
        prompts=set();largest=0
        for family in M.FAMILIES[M.TOPIC_ID]:
            for i in range(10):
                for j in range(10):
                    task=family(i,j);response=task['response'];g=response['given'];mode=g['mode'];p,q=g['p'],g['q'];variables=M.VARIABLES[mode];answer=json.loads(task['answer'])
                    self.assertEqual(task,family(i,j));self.assertNotIn(task['ru'],prompts);prompts.add(task['ru']);self.assertTrue(M.matches(task['answer'],response));largest=max(largest,len(task['answer']))
                    self.assertNotIn('answer',json.dumps(response));self.assertGreaterEqual(len(task['solution']),4);self.assertLessEqual(len(response['fields']),12)
                    if mode=='bisector':
                        left=f'x^2+y^2-{2*p}*a*x-{2*p}*b*y+{p*p}*a^2+{p*p}*b^2'
                        right=f'x^2+y^2-{2*q}*c*x-{2*q}*d*y+{q*q}*c^2+{q*q}*d^2'
                        expected={'midX':f'{p}/2*a+{q}/2*c','midY':f'{p}/2*b+{q}/2*d','normalX':f'{q}*c-{p}*a','normalY':f'{q}*d-{p}*b'}
                        self.assertNotEqual(coefficients(answer['normalX'],variables),{});self.assertNotEqual(coefficients(answer['normalY'],variables),{})
                    elif mode=='circle':
                        left=f'x^2+y^2-{2*p}*a*x-{2*q}*b*y+{p*p}*a^2+{q*q}*b^2';right=f'{p*p}*r^2';expected={};self.assertEqual(answer['boundary'],'eq')
                    elif mode=='chord_bisect':
                        left=f't^2-{2*p}*a*t+{p*p}*a^2+h^2';right=f't^2-{2*q}*b*t+{q*q}*b^2+h^2';expected={};self.assertEqual(answer['nonzero'],'distinct_endpoints')
                    elif mode=='chord_perpendicular':
                        left=f'u^2+{2*p}*t*u+{p*p}*t^2+{q*q}*v^2';right=f'u^2-{2*p}*t*u+{p*p}*t^2+{q*q}*v^2';expected={'dot':f'{2*p}*t*u'};self.assertEqual(answer['nonzero'],'positive_half_chord')
                    else:
                        left=f'{q*q}*y^2-{2*p*q}*k*x*y+{p*p}*k^2*x^2';right=f'{q*q}*y^2+{2*p*q}*k*x*y+{p*p}*k^2*x^2';expected={'denominator':f'{p*p}*k^2+{q*q}'};self.assertEqual(answer['nonzero'],'positive_interior')
                    expected.update(leftSquared=left,rightSquared=right,difference=f'({left})-({right})')
                    for key,formula in expected.items():self.assertEqual(coefficients(answer[key],variables),coefficients(formula,variables))
                    D=coefficients(answer['difference'],variables);L=coefficients(answer['locus'],variables);w=coefficients(answer['witness'],variables)
                    self.assertTrue(D);self.assertTrue(L);self.assertTrue(w);self.assertEqual(product(w,L),D)
                    self.assertEqual(answer['scope'],'all');self.assertNotEqual(answer['forward'],answer['reverse'])
        self.assertEqual(len(prompts),500);self.assertLess(largest,512)

    def test_any_nonzero_constant_rescaling_and_equivalent_form(self):
        for family in M.FAMILIES[M.TOPIC_ID]:
            for i,j in ((0,0),(3,7),(9,9)):
                task=family(i,j);answer=json.loads(task['answer'])
                for scale in (3,-7,Q(2,5)):
                    changed=dict(answer);changed['locus']='('+str(scale)+')*('+answer['locus']+')';changed['witness']='('+answer['witness']+')/('+str(scale)+')'
                    self.assertTrue(M.matches(json.dumps(changed),task['response']))
                changed=dict(answer);changed['difference']='('+answer['leftSquared']+')-('+answer['rightSquared']+')'
                self.assertTrue(M.matches(json.dumps(changed),task['response']))

    def test_numeric_surrogates_and_missing_implications_rejected(self):
        for family in M.FAMILIES[M.TOPIC_ID]:
            task=family(2,4);r=task['response'];answer=json.loads(task['answer'])
            for key,value in answer.items():
                wrong=dict(answer)
                if key in ('forward','reverse'):wrong[key]='numeric_trials'
                elif key=='scope':wrong[key]='grid'
                elif key=='nonzero':wrong[key]='always'
                elif key=='boundary':wrong[key]='le'
                else:wrong[key]='0'
                self.assertFalse(M.matches(json.dumps(wrong),r),(family.__name__,key))
            wrong=dict(answer);wrong.pop('reverse')
            with self.assertRaises(AnswerError):M.matches(json.dumps(wrong),r)

    def test_hidden_domain_restrictions_and_false_witness(self):
        for family in M.FAMILIES[M.TOPIC_ID]:
            task=family(1,2);r=task['response'];answer=json.loads(task['answer']);variable=M.VARIABLES[r['given']['mode']][0]
            for bad in ('('+answer['locus']+')*'+variable+'/'+variable,'('+answer['locus']+')*'+variable+'^0','1/('+variable+'-'+variable+')'):
                wrong=dict(answer);wrong['locus']=bad
                with self.assertRaises(AnswerError):M.matches(json.dumps(wrong),r)
            wrong=dict(answer);wrong['witness']='('+answer['witness']+')*'+variable;self.assertFalse(M.matches(json.dumps(wrong),r))
            wrong=dict(answer);wrong['witness']='0';self.assertFalse(M.matches(json.dumps(wrong),r))

    def test_bounded_schema_and_unknown_formal_symbols(self):
        task=M.bisector(2,3);r=task['response'];answer=json.loads(task['answer']);bad=['null','[]','{}','x'*4097,json.dumps(dict(answer,extra='1')),'{"locus":"x","locus":"y"}']
        for value in ('z',True,None,{},[],'a^9','__import__(os)'):
            wrong=dict(answer);wrong['locus']=value;bad.append(json.dumps(wrong))
        for raw in bad:
            with self.assertRaises(AnswerError):M.matches(raw,r)
        broken=copy.deepcopy(r);broken['given']['p']=0
        with self.assertRaises(AnswerError):M.matches(task['answer'],broken)
        self.assertFalse(M.matches(None,r));self.assertEqual(M.describe('bad',r),'—');self.assertIn('прямую импликацию',M.describe(task['answer'],r))

    def test_external_bisector_cannot_replace_internal_locus(self):
        task=M.angle_bisector(1,2);r=task['response'];answer=json.loads(task['answer'])
        # D = -24*k*x*y can also be factored with L=x, but its remaining
        # factor y may vanish inside the angle. It cannot be cancelled there.
        answer['locus']='x';answer['witness']='-24*k*y'
        self.assertFalse(M.matches(json.dumps(answer),r))
        answer['locus']='x*y';answer['witness']='-24*k'
        self.assertFalse(M.matches(json.dumps(answer),r),'The full union of both line bisectors is not the requested internal locus')


if __name__=='__main__':unittest.main()
