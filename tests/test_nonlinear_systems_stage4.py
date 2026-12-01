"""Whole solution sets checked against public original equations and counts."""
import re
import unittest
from fractions import Fraction as Q
from backend import nonlinear_systems_stage4 as bank,exact_radicals as exact
from backend.algebraic_pairs import parse,matches
from backend.grading import AnswerError


def integers(task):
    return list(map(int,re.findall(r'(?<![A-Za-z])[-]?\d+',task['ru'].split(' Найди')[0])))


class NonlinearTests(unittest.TestCase):
    def test_all_500_solution_sets_satisfy_original_equations_and_are_complete(self):
        seen=set()
        for family in bank.FAMILIES[bank.TOPIC_ID]:
            for i in range(10):
                for j in range(10):
                    task=family(i,j);kind,result=parse(task['answer']);p=task['ru'];seen.add((family.__name__,p))
                    self.assertTrue(matches(task['answer'],{},task['answer']))
                    with self.subTest(family=family.__name__,i=i,j=j):
                        if family==bank.parabola_line:
                            a,h,k,m,h2,c=map(int,re.search(r'y=(\d+)\*\(x-\(([-\d]+)\)\)\^2\+\(([-\d]+)\); y=([-\d]+)\*\(x-\(([-\d]+)\)\)\+\(([-\d]+)\)',p).groups())
                            delta=m*m-4*a*(k-c);count=0 if delta<0 else 1 if delta==0 else 2
                            for x,y in result:self.assertEqual(y,a*(x-h)**2+k);self.assertEqual(y,m*(x-h2)+c)
                        elif family==bank.circle_horizontal:
                            h,k,r2,y0=map(int,re.search(r'\(x-\(([-\d]+)\)\)\^2\+\(y-\(([-\d]+)\)\)\^2=(\d+); y=([-\d]+)',p).groups())
                            rest=r2-(y0-k)**2;count=0 if rest<0 else 1 if rest==0 else 2
                            for x,y in result:self.assertEqual((x-h)**2+(y-k)**2,r2);self.assertEqual(y,y0)
                        elif family==bank.two_quadratics:
                            h,k,s,h2,k2,product=map(int,re.search(r'\(x-\(([-\d]+)\)\)\^2\+\(y-\(([-\d]+)\)\)\^2=(\d+); \(x-\(([-\d]+)\)\)\*\(y-\(([-\d]+)\)\)=([-\d]+)',p).groups())
                            u2,v2=s+2*product,s-2*product;count=0 if min(u2,v2)<0 else (1 if u2==0 else 2)*(1 if v2==0 else 2)
                            for x,y in result:self.assertEqual((x-h)**2+(y-k)**2,s);self.assertEqual((x-h2)*(y-k2),product)
                        elif family==bank.rational_domain:
                            d,e,total=map(int,re.search(r'x\^2-\(([-\d]+)\)\)/\(x-\(([-\d]+)\)\); x\+y=([-\d]+)',p).groups())
                            b=-total-e;c=total*e-d;delta=b*b-8*c;count=0 if delta<0 else 1 if delta==0 else 2
                            # The pole is a candidate iff it satisfies the
                            # cleared quadratic; one DISTINCT root is removed.
                            if count and 2*e*e+b*e+c==0:count-=1
                            for x,y in result:self.assertNotEqual(x,e);self.assertEqual(y,(x*x-d)/(x-e));self.assertEqual(x+y,total)
                        else:
                            a,h,k,b,ab,h2,c=map(int,re.search(r'y=(\d+)\*\(x-\(([-\d]+)\)\)\^2\+\(([-\d]+)\); (\d+)\*y=(\d+)\*\(x-\(([-\d]+)\)\)\^2\+\(([-\d]+)\)',p).groups())
                            delta=c-b*k;count=0
                            if delta==0:
                                self.assertEqual(kind,'curve');self.assertEqual(h,h2);self.assertEqual(ab,a*b)
                                for x in (-3,Q(1,2),7):
                                    y=a*(x-h)**2+k
                                    self.assertEqual(b*y,ab*(x-h2)**2+c)
                                    self.assertFalse(sum(value*x**power[0]*y**power[1] for power,value in result.items()))
                                continue
                        self.assertEqual(kind,'finite');self.assertEqual(len(result),count)
                        if count:
                            # Removing any pair must be rejected, even if
                            # each remaining pair individually solves it.
                            missing=bank.format_pairs(list(result)[1:])
                            self.assertFalse(matches(missing,{},task['answer']))
        self.assertEqual(len(seen),500)

    def test_equivalence_order_and_nonfinite_curve(self):
        self.assertTrue(matches('(sqrt(8)/2;1) | (-sqrt(2);1)',{},'-sqrt(2);1 | sqrt(2);1'))
        self.assertTrue(matches('(1+sqrt(2));(1-sqrt(2))',{},'1+sqrt(2);1-sqrt(2)'))
        self.assertTrue(matches('∞: 2*y-2*x^2=2',{},'∞: y=x^2+1'))
        self.assertFalse(matches('∞: y=x^2',{},'∞: y=x^2+1'))
        self.assertFalse(matches('∞: x*y=x^3+x',{},'∞: y=x^2+1'))
        self.assertFalse(matches('0;1',{},'∞: y=x^2+1'))
        self.assertFalse(matches('1;2',{},'2;1'))

    def test_invalid_duplicate_and_unsupported_inputs(self):
        for raw in ('','1;2|1;2','sqrt(2);1 | sqrt(8)/2;1','1;2;3','∞:0=0','∞:y=x+0/(x-1)','1;nan','1;2|'*9,'∞:y=__import__(x)', '1;'+'9'*161):
            with self.subTest(raw=raw),self.assertRaises(AnswerError):parse(raw)


if __name__=='__main__':unittest.main()
