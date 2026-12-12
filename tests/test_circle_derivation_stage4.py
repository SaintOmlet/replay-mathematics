"""Independent exact oracles and counter-certificates for circle formulas."""
import copy
import json
import unittest
from fractions import Fraction as Q

from backend import circle_derivation_stage4 as M
from backend.expressions import Expression
from backend.grading import AnswerError


def coefficient(raw,names):
    value=Expression(raw,names);numerator,denominator=value.value;zero=(0,)*len(names)
    return {p:c/denominator[zero] for p,c in numerator.items() if c}


def evaluate(raw,names,values):
    return sum(c*__import__('functools').reduce(lambda a,b:a*b,(values[name]**degree for name,degree in zip(names,p)),Q(1)) for p,c in coefficient(raw,names).items())


class CircleDerivationTests(unittest.TestCase):
    def test_all_seven_hundred_keys_and_independent_relations(self):
        prompts=set();largest=0
        for family in M.FAMILIES[M.TOPIC_ID]:
            for i in range(10):
                for j in range(10):
                    task=family(i,j);r=task['response'];mode,a,b=r['given']['mode'],i+1,j+1;data=json.loads(task['answer']);names=M.variables(mode)
                    self.assertTrue(M.matches(task['answer'],r),(family.__name__,i,j));self.assertEqual(task,family(i,j));self.assertNotIn(task['ru'],prompts);prompts.add(task['ru'])
                    self.assertLessEqual(len(r['fields']),12);largest=max(largest,len(task['answer']));self.assertNotIn('answer',json.dumps(r));self.assertTrue(all(len(v)<=160 for v in data.values()))
                    # Source-derived expanded coefficient oracle. It does not
                    # call formulas(), matches() internals, or reuse its keys.
                    if mode.startswith('rational'):
                        power=2 if mode.endswith('area') else 1;factor=a*a if power==2 else 2*a
                        expected={'piece':f'{b}*n*x-{factor}*r^{power}','joined':f'y-{b}*m*x','conclusion':f'n*y-{factor}*m*r^{power}'}
                        for key,formula in expected.items():self.assertEqual(coefficient(data[key],names),coefficient(formula,names))
                        for n,m in ((1,0),(1,1),(7,3),(9,9)):
                            radius=Q(7,3);F=(a*radius)**2 if power==2 else 2*a*radius
                            sample={'r':radius,'n':Q(n),'m':Q(m),'x':F/(b*n),'y':F*m/n}
                            self.assertEqual(evaluate(data['piece'],names,sample),0);self.assertEqual(evaluate(data['joined'],names,sample),0);self.assertEqual(evaluate(data['conclusion'],names,sample),0)
                    elif mode.startswith('real'):
                        factor=f'{a*a}*r^2' if mode.endswith('area') else f'{2*a}*r'
                        # Expand both error estimates independently.
                        expected={'errorLower':f'{b}*n*x-{b}*n*t*({factor})+({factor})','errorUpper':f'({factor})-{b}*n*x+{b}*n*t*({factor})','meshDenominator':f'{b}*n','conclusion':f'x-t*({factor})'}
                        for key,formula in expected.items():self.assertEqual(coefficient(data[key],names),coefficient(formula,names))
                        self.assertEqual(data['limit'],'0');self.assertEqual(data['extension'],'all_n_squeeze')
                        # The elementary bound uses only rational sectors and
                        # inclusion, including exact mesh boundaries.
                        for n,t in ((1,Q(1,7)),(3,Q(1,3)),(10,Q(29,30)),(23,Q(97,101))):
                            N=b*n;k=(N*t).__floor__();rad=Q(5,2);F=(a*rad)**2 if mode.endswith('area') else 2*a*rad
                            self.assertLessEqual(Q(k,N),t);self.assertLess(t,Q(k+1,N));self.assertGreater(F,0)
                            for x in (F*Q(k,N),F*Q(k+1,N),F*t):
                                v={'r':rad,'k':Q(k),'n':Q(n),'t':t,'x':x}
                                self.assertGreaterEqual(evaluate(data['errorLower'],names,v),0);self.assertGreaterEqual(evaluate(data['errorUpper'],names,v),0)
                    elif mode.endswith('segment'):
                        sign=1 if mode=='minor_segment' else -1
                        expected={'triangle':f'2*y-{sign*a*a}*r^2*s','joined':f'z-{a*a}/{b}*r^2*t*p+{sign}*y','conclusion':f'z-{a*a}/{b}*r^2*t*p+{a*a}/2*r^2*s'}
                        for key,formula in expected.items():self.assertEqual(coefficient(data[key],names),coefficient(formula,names))
                        self.assertEqual(data['sineSign'],'positive' if sign==1 else 'negative');self.assertEqual(data['direction'],'selected')
                    else:
                        expected={'halfArea':f'{a*a}/2*r^2+{a*b}*r*u+{b*b}/2*u^2','fullArea':f'{a*a}*r^2+{2*a*b}*r*u+{b*b}*u^2','halfArc':f'{a}*r+{b}*u','fullArc':f'{2*a}*r+{2*b}*u'}
                        for key,formula in expected.items():self.assertEqual(coefficient(data[key],names),coefficient(formula,names))
                        for key in ('emptyArc','emptyArea','triangle'):self.assertEqual(coefficient(data[key],names),{})
        self.assertEqual(len(prompts),700);self.assertLess(largest,1024)

    def test_rescaled_equalities_and_genuinely_authored_elimination(self):
        for family in (M.rational_area,M.rational_arc,M.minor_segment,M.reflex_segment):
            task=family(2,4);data=json.loads(task['answer']);first='piece' if family in (M.rational_area,M.rational_arc) else 'triangle';w='pieceWeight' if first=='piece' else 'triangleWeight'
            for scale in (Q(2,5),Q(-7)):
                changed=dict(data);changed[first]=f'({scale})*({data[first]})';changed[w]=f'({data[w]})/({scale})'
                self.assertTrue(M.matches(json.dumps(changed),task['response']))
                changed['conclusion']=f'-3*({data["conclusion"]})';changed[w]=f'-3*({changed[w]})';changed['joinedWeight']=f'-3*({data["joinedWeight"]})'
                self.assertTrue(M.matches(json.dumps(changed),task['response']))
            changed=dict(data);changed[w]='0';changed['joinedWeight']='0'
            self.assertFalse(M.matches(json.dumps(changed),task['response']),'Correct conclusion without actual elimination is not a proof')

    def test_each_missing_or_false_step_and_circular_reason_rejected(self):
        for family in M.FAMILIES[M.TOPIC_ID]:
            task=family(3,7);r=task['response'];data=json.loads(task['answer'])
            for field in r['fields']:
                key=field['key'];wrong=dict(data)
                wrong[key]=next(o['value'] for o in field['options'] if o['value']!=data[key]) if field['kind']=='choice' else f'({data[key]})+1'
                self.assertFalse(M.matches(json.dumps(wrong),r),(family.__name__,key))
                missing=dict(data);missing.pop(key)
                with self.assertRaises(AnswerError):M.matches(json.dumps(missing),r)
            if 'basis' in data and family!=M.boundaries:
                wrong=dict(data,basis='target_formula');self.assertFalse(M.matches(json.dumps(wrong),r))
            if 'extension' in data:
                self.assertFalse(M.matches(json.dumps(dict(data,extension='finite_grid')),r))
                self.assertFalse(M.matches(json.dumps(dict(data,extension='target_formula')),r))

    def test_segment_sign_direction_and_complements(self):
        small=M.minor_segment(2,5);large=M.reflex_segment(2,5);names=M.variables('minor_segment')
        for task,sine,t in ((small,Q(1,2),Q(1,2)),(large,Q(-1,2),Q(11,2))):
            data=json.loads(task['answer']);R=Q(21,4);p=Q(355,113);sector=R*R*t*p/6;triangle=R*R*abs(sine)/2;segment=sector-triangle if sine>0 else sector+triangle
            values={'r':R/3,'t':t,'s':sine,'p':p,'y':triangle,'z':segment}
            for key in ('triangle','joined','conclusion'):self.assertEqual(evaluate(data[key],names,values),0)
            wrong=dict(data);wrong['triangle']=json.loads((large if task is small else small)['answer'])['triangle']
            self.assertFalse(M.matches(json.dumps(wrong),task['response']))
        # Algebraic complementary-segment identity, independent of the
        # generator's angular units and source coefficient choices.
        for r,t,s,p in ((Q(7,3),Q(1,6),Q(1,2),Q(355,113)),(Q(2),Q(1,4),Q(1),Q(22,7))):
            lower=r*r*t*p-r*r*s/2;upper=r*r*(1-t)*p+r*r*s/2
            self.assertEqual(lower+upper,r*r*p)

    def test_bounded_polynomial_domain_and_schema(self):
        task=M.real_area(2,4);r=task['response'];data=json.loads(task['answer'])
        for value in ('x/x','x^0','1/(r-r)','r^6','unknown','1=1','__import__(os)',None,{},True):
            wrong=dict(data,conclusion=value)
            with self.assertRaises(AnswerError):M.matches(json.dumps(wrong),r)
        for raw in ('null','[]','{}',' '*4097,'{"lower":"1","lower":"2"}',json.dumps(dict(data,extra='0'))):
            with self.assertRaises(AnswerError):M.matches(raw,r)
        broken=copy.deepcopy(r);broken['given']['b']=True
        with self.assertRaises(AnswerError):M.matches(task['answer'],broken)
        self.assertFalse(M.matches(None,r));self.assertEqual(M.describe('bad',r),'—');self.assertIn('граница',M.describe(task['answer'],r))
        malformed=dict(data,lower='0',limit='not_a_symbol')
        with self.assertRaises(AnswerError):M.matches(json.dumps(malformed),r)


if __name__=='__main__':unittest.main()
