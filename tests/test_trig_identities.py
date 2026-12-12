import json
import unittest
from fractions import Fraction as Q

from backend import trig_identities as trig
from backend import exact_radicals as exact
from backend.grading import AnswerError


def answer(expression,restrictions='all'):
    return json.dumps({'expression':expression,'restrictions':restrictions})


def equivalent(source,target,domain='all',form='any',**extra):
    spec={'kind':'trig_identity','source':source,'form':form,**extra}
    return trig.matches(answer(target,domain),spec,answer(target,domain))


class TrigIdentities(unittest.TestCase):
    def test_exact_symbolic_universal_identities(self):
        cases=[('sin(x)^2+cos(x)^2','1'),
               ('sin(x+y)','sin(x)*cos(y)+cos(x)*sin(y)'),
               ('cos(x-y)','cos(x)*cos(y)+sin(x)*sin(y)'),
               ('sin(2*x)','2*sin(x)*cos(x)'),
               ('cos(2*x)','1-2*sin(x)^2'),
               ('sin(x/2)^2','(1-cos(x))/2'),
               ('2*sin(x)*sin(y)','cos(x-y)-cos(x+y)'),
               ('cos(x)-cos(y)','-2*sin((x+y)/2)*sin((x-y)/2)'),
               ('sin(x+pi/12)','sin(x)*(sqrt(6)+sqrt(2))/4+cos(x)*(sqrt(6)-sqrt(2))/4')]
        for source,target in cases:
            with self.subTest(source=source):self.assertTrue(equivalent(source,target))
        # These incorrect functions agree at many usual special points; finite
        # matching samples cannot establish an identity.
        spec={'source':'sin(x)','form':'any'}
        self.assertFalse(trig.matches(answer('sin(x)+sin(24*x)'),spec,answer('sin(x)')))
        self.assertFalse(trig.matches(answer('sin(x+y)'),{'source':'sin(x-y)'},answer('sin(x-y)')))

    def test_pi_twelfths_are_exact_and_quarter_rotations_hold(self):
        known={0:(1,0),2:(exact.sqrt(3)/2,Q(1,2)),3:(exact.sqrt(2)/2,exact.sqrt(2)/2),
               4:(Q(1,2),exact.sqrt(3)/2),6:(0,1),12:(-1,0),18:(0,-1)}
        for k,(cosine,sine) in known.items():
            self.assertEqual(trig.phase(Q(k,12)),(cosine,sine))
        for k in range(-48,49):
            c,s=trig.phase(Q(k,12));self.assertEqual(c*c+s*s,1)
            self.assertEqual(trig.phase(Q(k+6,12)),(-s,c))
            self.assertEqual(trig.phase(Q(-k,12)),(c,-s))
        self.assertEqual(trig.phase(Q(1,12)),((exact.sqrt(6)+exact.sqrt(2))/4,(exact.sqrt(6)-exact.sqrt(2))/4))

    def test_domains_preserve_cancellation_and_forbid_new_poles(self):
        source='(1-cos(x)^2)/sin(x)';target='sin(x)';spec={'source':source,'form':'polynomial'}
        self.assertTrue(trig.matches(answer(target,'sin(x)!=0'),spec,answer(target,'sin(x)!=0')))
        for restriction in ('all','cos(x)!=0','sin(2*x)!=0','sin(x)!=0;sin(y)!=0'):
            self.assertFalse(trig.matches(answer(target,restriction),spec,answer(target,'sin(x)!=0')))
        self.assertFalse(trig.matches(answer('sin(x)*cos(x)/cos(x)'),{'source':'sin(x)'},answer('sin(x)')))
        self.assertTrue(equivalent('tan(x)+cot(x)','1/(sin(x)*cos(x))','sin(x)!=0;cos(x)!=0'))
        self.assertTrue(equivalent('1/(sin(x)^2+cos(x)^2)','1'))
        self.assertTrue(equivalent('sin(x)^0','1','sin(x)!=0'))
        self.assertFalse(trig.matches(answer('1'),{'source':'sin(x)^0'},answer('1','sin(x)!=0')))

    def test_periodic_domain_union_semantics_and_two_variable_directions(self):
        parse=trig.parse_restrictions
        self.assertTrue(trig.domain_equal(parse('sin(2*x)!=0'),parse('sin(x)!=0;cos(x)!=0')))
        self.assertTrue(trig.domain_equal(parse('sin(x+y)!=0'),parse('cos(-x-y+pi/2)!=0')))
        self.assertTrue(trig.domain_equal(parse('sin(3*x/2+pi/3)!=0'),parse('sin(-3*x/2-pi/3)!=0')))
        self.assertFalse(trig.domain_equal(parse('sin(x)!=0'),parse('cos(x)!=0')))
        self.assertFalse(trig.domain_equal(parse('sin(x+y)!=0'),parse('sin(x-y)!=0')))
        self.assertTrue(trig.domain_subset(parse('sin(x)!=0'),parse('sin(2*x)!=0')))
        self.assertFalse(trig.domain_subset(parse('sin(2*x)!=0'),parse('sin(x)!=0')))

    def test_harmonic_denominator_recognition_is_exact_including_squares(self):
        cases=[('1/(sin(x)+cos(x))','cos(x-pi/4)!=0'),
               ('1/(sqrt(2)*sin(x)+sqrt(2)*cos(x))','cos(x-pi/4)!=0'),
               ('1/(2*sin(x)*cos(y)+2*cos(x)*sin(y))','sin(x+y)!=0'),
               ('1/(cos(x)*cos(y)-sin(x)*sin(y))','cos(x+y)!=0'),
               ('1/(1+cos(x))','cos(x/2)!=0'),
               ('1/(1-cos(2*x+pi/6))','sin(x+pi/12)!=0'),
               ('1/(1-cos(x))^2','sin(x/2)!=0'),
               ('1/(1-tan(x)*tan(y))','cos(x)!=0;cos(y)!=0;cos(x+y)!=0')]
        for source,restrictions in cases:
            with self.subTest(source=source):
                actual=trig.parse(source).excluded
                self.assertTrue(trig.domain_equal(actual,trig.parse_restrictions(restrictions)))
        # Support alone cannot determine zeros. Tiny exact perturbations,
        # unknown zero-free sums and squares with unmatched constants reject.
        for source in ('1/(sin(x)+cos(x)+1/100000000000000000000)',
                       '1/(sin(x)+cos(x)+sin(y)/100000000000000000000)',
                       '1/(2+cos(x))','1/(1+cos(x)+1/100000000000000000000)',
                       '1/(sin(x)-sin(x))','1/(1-cos(0))'):
            with self.subTest(source=source),self.assertRaises(AnswerError):trig.parse(source)

    def test_tangent_cotangent_formulas_and_explicit_common_domain(self):
        cases=[('(tan(x)+tan(y))/(1-tan(x)*tan(y))','tan(x+y)','cos(x)!=0;cos(y)!=0;cos(x+y)!=0'),
               ('(tan(x)-tan(y))/(1+tan(x)*tan(y))','tan(x-y)','cos(x)!=0;cos(y)!=0;cos(x-y)!=0'),
               ('(cot(x)*cot(y)-1)/(cot(y)+cot(x))','cot(x+y)','sin(x)!=0;sin(y)!=0;sin(x+y)!=0'),
               ('(cot(x)*cot(y)+1)/(cot(y)-cot(x))','cot(x-y)','sin(x)!=0;sin(y)!=0;sin(x-y)!=0'),
               ('2*tan(x)/(1-tan(x)^2)','tan(2*x)','cos(x)!=0;cos(2*x)!=0'),
               ('(cot(x)^2-1)/(2*cot(x))','cot(2*x)','sin(2*x)!=0'),
               ('sin(x)/(1+cos(x))','tan(x/2)','cos(x/2)!=0'),
               ('(1-cos(x))/sin(x)','tan(x/2)','sin(x)!=0'),
               ('sin(x)/(1-cos(x))','cot(x/2)','sin(x/2)!=0'),
               ('(1+cos(x))/sin(x)','cot(x/2)','sin(x)!=0')]
        for source,target,domain in cases:
            with self.subTest(source=source):self.assertTrue(equivalent(source,target,domain))
        source='tan(x+y)';target='(tan(x)+tan(y))/(1-tan(x)*tan(y))'
        base='cos(x)!=0;cos(y)!=0';all_poles=base+';cos(x+y)!=0'
        # The original tan(x+y) exists at x=pi/2,y=pi/4 while tan(x) does
        # not. Its expansion needs explicitly GIVEN extra assumptions.
        spec={'source':source,'form':'any'}
        self.assertFalse(trig.matches(answer(target,'cos(x+y)!=0'),spec,answer(source,'cos(x+y)!=0')))
        spec['assumptions']=base
        self.assertTrue(trig.matches(answer(target,all_poles),spec,answer(target,all_poles)))
        for lost in ('cos(x+y)!=0',base,'all'):
            self.assertFalse(trig.matches(answer(target,lost),spec,answer(target,all_poles)))
        self.assertFalse(trig.matches(answer(target,all_poles+';sin(x)!=0'),spec,answer(target,all_poles)))
        cancelled='(1-tan(x)*tan(y))/(1-tan(x)*tan(y))'
        self.assertTrue(equivalent(cancelled,'1',all_poles))

    def test_recognized_zero_hyperplanes_have_independent_exact_phases(self):
        # A cosine of 2x+3y+c*pi vanishes on 2x+3y=(1/2-c+k)*pi.
        # Assert the raw rational geometry, independently of family() and
        # parse_restrictions(). No numerical points establish the zero set.
        for k in range(-12,13):
            c=Q(k,12);a=f'2*x+({c})*pi'
            source=f'1/((sqrt(2)+sqrt(3))*(cos({a})*cos(3*y)-sin({a})*sin(3*y)))'
            self.assertEqual(trig.parse(source).excluded,frozenset(((2,3,(Q(1,2)-c)%1,Q(1)),)))
        for k in range(-6,7):
            c=Q(k,6)
            self.assertEqual(trig.parse(f'1/(1+cos(2*x+({c})*pi))').excluded,
                             frozenset(((1,0,(Q(1,2)-c/2)%1,Q(1)),)))
        spec={'source':'tan(x+y)'}
        with self.assertRaises(AnswerError):
            trig.matches(json.dumps({'expression':'tan(x+y)','restrictions':'cos(x+y)!=0','assumptions':'cos(x)!=0'}),spec,answer('tan(x+y)','cos(x+y)!=0'))

    def test_required_form_cannot_be_skipped(self):
        source='sin(x)+sin(y)';target='2*sin((x+y)/2)*cos((x-y)/2)'
        spec={'source':source,'form':'product'}
        self.assertTrue(trig.matches(answer(target),spec,answer(target)))
        self.assertFalse(trig.matches(answer(source),spec,answer(target)))
        source='2*sin(x)*cos(y)';target='sin(x+y)+sin(x-y)';spec={'source':source,'form':'sum'}
        self.assertTrue(trig.matches(answer(target),spec,answer(target)))
        self.assertFalse(trig.matches(answer(source),spec,answer(target)))
        source='cos(2*pi-x)';target='cos(x)';spec={'source':source,'form':'reduced'}
        self.assertTrue(trig.matches(answer(target),spec,answer(target)))
        self.assertFalse(trig.matches(answer(source),spec,answer(target)))
        self.assertTrue(equivalent('sin(2*x)','2*sin(x)*cos(x)',form='arguments',allowed_arguments=['x']))
        self.assertFalse(trig.matches(answer('sin(2*x)'),{'source':'sin(2*x)','form':'arguments','allowed_arguments':['x']},answer('2*sin(x)*cos(x)')))

    def test_input_and_complexity_are_bounded(self):
        invalid=('__import__(x)','sin(x+1)','sin(x^2)','sin(x/x)','sin(pi/5)','sqrt(sin(x))','sin(x)^9',
                 'tan(pi/2)','cot(0)','1/(sin(x)+cos(y))','1/(sin(x)-sin(x))','sin(0)^0',
                 'x+sin(x)','sin(z)','sin(x;2)','sin(x','9'*33,'sin(48*x)^8','('*30+'sin(x)'+')'*30)
        for source in invalid:
            with self.subTest(source=source),self.assertRaises(AnswerError):trig.parse(source)
        for restriction in ('sin(0)!=0','sin(x)=0','tan(x)!=0','sin(x)!=0;','cos(x)>0','all;sin(x)!=0'):
            with self.subTest(restriction=restriction),self.assertRaises(AnswerError):trig.parse_restrictions(restriction)
        malformed=('{}','[]','null','{"expression":"1","expression":"2","restrictions":"all"}',
                   '{"expression":1,"restrictions":"all"}',answer('1','all')+' '*513)
        for raw in malformed:
            with self.subTest(raw=raw),self.assertRaises(AnswerError):trig.matches(raw,{'source':'1'},answer('1'))
            self.assertEqual(trig.describe(raw),'—')
        self.assertFalse(trig.matches(None,{'source':'1'},answer('1')))


if __name__=='__main__':unittest.main()
