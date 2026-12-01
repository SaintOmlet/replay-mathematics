"""Independent public-inequality oracle for boundaries and all x projections."""
import json
import re
import unittest
from fractions import Fraction as Q
from backend import plane_regions_stage4 as bank,algebraic_sets as sets,exact_radicals as exact
from backend.grading import AnswerError
from tests.test_text_models_stage4 import evaluate

OP={'lt':lambda v:v<0,'le':lambda v:v<=0,'gt':lambda v:v>0,'ge':lambda v:v>=0}
SIGNS={'<':'lt','≤':'le','>':'gt','≥':'ge'}

def equations(prompt):
    text=prompt.split(' Самостоятельно')[0].replace('Изобрази ВСЁ решение системы ','').replace('Изобрази всю область ','').rstrip('.')
    result=[]
    for part in text.split('; '):
        left,sign,right=re.fullmatch(r'(.+?) ([<≤>≥]) (.+)',part).groups()
        result.append((left+'-('+right+')',SIGNS[sign]))
    return result


class PlaneRegionTests(unittest.TestCase):
    def test_all_500_boundaries_and_projection_endpoints_from_original_inequalities(self):
        cases=set();count=0
        for family in bank.FAMILIES[bank.TOPIC_ID]:
            for i in range(10):
                for j in range(10):
                    task=family(i,j);r=task['response'];a=json.loads(task['answer']);source=equations(task['ru']);projection=sets.parse_intervals(a['projection']);count+=1
                    with self.subTest(family=family.__name__,i=i,j=j):
                        self.assertTrue(bank.matches(task['answer'],r,task['answer']));self.assertLessEqual(len(task['answer']),512)
                        for k,(expr,op) in enumerate(source,1):
                            self.assertEqual(a['sign'+str(k)],op)
                            for x,y in ((Q(-3),Q(2)),(Q(5,3),Q(-7,2)),(Q(0),Q(0))):
                                self.assertEqual(evaluate(a['boundary'+str(k)],x,y),evaluate(expr,x,y))
                        # Source at y=0,1,2 determines each quadratic in y
                        # independently; its discriminant/minimum gives the
                        # exact condition that a vertical section exists.
                        def feasible(x):
                            if family==bank.single_parabola:return True
                            if family in (bank.single_circle,bank.disk_halfplane):
                                expr,op=source[0]
                                if op in ('gt','ge'):return True
                                # Center k is independently recovered from
                                # original y quadratic at rational x=0.
                                z0,z1,z2=(evaluate(expr,0,y) for y in (0,1,2));ay=(z2-2*z1+z0)/2;by=z1-z0-ay;k=-by/(2*ay)
                                f=exact.rational(0)
                                # x may be an exact radical. Evaluate public
                                # circle through coordinates read from text.
                                h,ky,r2=map(Q,re.search(r'\(x-\(([-\d]+)\)\)\^2\+\(y-\(([-\d]+)\)\)\^2 ([<≤>≥]) ([\d]+)',task['ru']).groups()[:2]+(re.search(r'\^2 ([<≤>≥]) ([\d]+)',task['ru'])[2],))
                                f=(x-h)**2-r2
                                ok=OP[op](f)
                                if len(source)>1:
                                    _,secondop=source[1];cut=Q(re.search(r'; x [<≤>≥] ([-\d]+)',task['ru'])[1]);ok=ok and OP[secondop](x-cut)
                                return ok
                            # Both inequalities are y minus a polynomial;
                            # independently extract their x-polynomials by
                            # evaluating the public source at y=0.
                            def xpart(expr):
                                c=evaluate(expr,0,0);p=evaluate(expr,1,0);m=evaluate(expr,-1,0)
                                return exact.rational(c)+(p-m)/2*x+((p+m)/2-c)*x*x
                            lower=-xpart(source[0][0]);upper=-xpart(source[1][0]);gap=upper-lower
                            return gap>0 or gap==0 and source[0][1]=='ge' and source[1][1]=='le'
                        candidates={exact.rational(k) for k in range(-12,13)}
                        finite=[]
                        for left,right,cl,cr in projection:
                            for endpoint in (left,right):
                                if not isinstance(endpoint,sets.Infinity):candidates.add(endpoint);finite.append(endpoint)
                        # Include every exact intersection x obtained from
                        # public boundary polynomials, even when excluded.
                        if family in (bank.parabola_line,bank.between_parabolas):
                            def gap(x):return evaluate(source[0][0],x,0)-evaluate(source[1][0],x,0)
                            c=gap(0);p=gap(1);m=gap(-1);aa=(p+m)/2-c;bb=(p-m)/2;delta=bb*bb-4*aa*c
                            if delta>=0:
                                for value in ((-exact.rational(bb)+exact.sqrt(delta))/(2*aa),(-exact.rational(bb)-exact.sqrt(delta))/(2*aa)):candidates.add(value)
                        for x in sorted(candidates):
                            self.assertEqual(sets.contains(projection,x),feasible(x),(task['ru'],str(x)))
                        cases.add('empty' if not projection else 'point' if len(projection)==1 and projection[0][0]==projection[0][1] else 'area')
                        wrong={**a,'sign1':bank.REVERSE[a['sign1']]};self.assertFalse(bank.matches(json.dumps(wrong),r,task['answer']))
                        if len(source)==2:self.assertFalse(bank.matches(json.dumps({**a,'combine':'or'}),r,task['answer']))
        self.assertEqual(count,500);self.assertEqual(cases,{'empty','point','area'})

    def test_swapped_scaled_equivalent_boundaries_and_no_hidden_holes(self):
        task=bank.disk_halfplane(2,3);a=json.loads(task['answer']);r=task['response']
        actual={**a,'boundary1':'-2*('+a['boundary2']+')','sign1':bank.REVERSE[a['sign2']],
                'boundary2':'3*('+a['boundary1']+')','sign2':a['sign1']}
        self.assertTrue(bank.matches(json.dumps(actual),r,task['answer']))
        for expr in ('('+a['boundary1']+')+0/(x-1)','('+a['boundary1']+')*(x-1)/(x-1)'):
            with self.assertRaises(AnswerError):bank.matches(json.dumps({**a,'boundary1':expr}),r,task['answer'])
        for raw in ('{}','[]',task['answer'][:-1]):
            with self.assertRaises(AnswerError):bank.matches(raw,r,task['answer'])


if __name__=='__main__':unittest.main()
