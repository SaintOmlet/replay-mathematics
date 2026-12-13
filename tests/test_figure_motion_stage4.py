"""Independent rational bounds and high-precision affine-matrix oracle.

The numerical oracle cross-checks the bank; it does not establish grading
correctness. Production rounding is established by the rational enclosure.
"""
from decimal import Decimal as D,localcontext,ROUND_HALF_UP,ROUND_FLOOR
from fractions import Fraction as Q
from functools import lru_cache
import copy
import json
import unittest

from backend import figure_motion_stage4 as M,exact_radicals as E
from backend.grading import AnswerError


def independent_pi_bounds():
    # atan(1/2)+atan(1/3)=pi/4, since tan addition gives exactly 1 and
    # the sum is acute. This uses neither Machin's arguments nor its code.
    lower=Q(0);upper=Q(0);terms=230
    for d in (2,3):
        partial=sum((Q((-1)**n,(2*n+1)*d**(2*n+1)) for n in range(terms)),Q(0))
        next_term=Q(1,(2*terms+1)*d**(2*terms+1))
        lower+=4*partial;upper+=4*(partial+next_term)
    return lower,upper


def decimal(value):
    value=Q(value);return D(value.numerator)/D(value.denominator)


@lru_cache(maxsize=360)
def reference_trig(degrees):
    with localcontext() as ctx:
        ctx.prec=120
        degrees%=360
        if degrees%90==0:
            sine,cosine=((0,1),(1,0),(0,-1),(-1,0))[degrees//90]
            return D(sine),D(cosine)
        lo,hi=independent_pi_bounds();pi=decimal((lo+hi)/2);theta=pi*D(degrees)/180
        sine=st=theta;cosine=ct=D(1);square=theta*theta
        # Independent full-angle Decimal series, without the production
        # quarter-turn reduction, dyadic clipping or interval operations.
        for n in range(1,160):
            st=-st*square/D((2*n)*(2*n+1));ct=-ct*square/D((2*n-1)*(2*n))
            sine+=st;cosine+=ct
        return +sine,+cosine


def reference_images(response):
    with localcontext() as ctx:
        ctx.prec=120
        matrix=((D(1),D(0)),(D(0),D(1)));offset=(D(0),D(0));area=Q(1);reflections=0
        for step in response['motionSteps']:
            kind=step['type']
            if kind=='rotate':
                sine,cosine=reference_trig(step['degrees']);center=tuple(map(decimal,step['center']))
                own=((cosine,-sine),(sine,cosine))
                translation=tuple(center[row]-sum(own[row][col]*center[col] for col in range(2)) for row in range(2))
            elif kind=='reflect':
                a,b,c=map(decimal,step['axis']);normal=(a,b);den=a*a+b*b
                own=tuple(tuple(D(row==col)-2*normal[row]*normal[col]/den for col in range(2)) for row in range(2))
                translation=tuple(-2*c*v/den for v in normal);reflections+=1
            elif kind=='translate':
                own=((D(1),D(0)),(D(0),D(1)));translation=tuple(map(decimal,step['vector']))
            else:
                factor=decimal(step['factor']);area*=Q(step['factor'])**2
                own=((factor,D(0)),(D(0),factor));translation=tuple((1-factor)*decimal(v) for v in step['center'])
            offset=tuple(sum(own[row][k]*offset[k] for k in range(2))+translation[row] for row in range(2))
            matrix=tuple(tuple(sum(own[row][k]*matrix[k][col] for k in range(2)) for col in range(2)) for row in range(2))
        points=[tuple(map(decimal,response['source'][name])) for name in 'ABCD']
        image=[tuple(sum(matrix[row][k]*point[k] for k in range(2))+offset[row] for row in range(2)) for point in points]
        return image,area,'collapsed' if area==0 else 'reversed' if reflections%2 else 'same'


class FigureMotionTests(unittest.TestCase):
    def test_pi_remainders_and_exact_special_angle_enclosures(self):
        lo,hi=independent_pi_bounds();pi=M.pi_bounds()
        self.assertLessEqual(pi.lo,lo);self.assertGreaterEqual(pi.hi,hi)
        self.assertLess(pi.hi-pi.lo,Q(1,10**75))
        # Algebraic constants give exact independent anchors for Taylor
        # enclosures in every quadrant, not just decimal comparisons.
        special={0:('0','1'),30:('1/2','sqrt(3)/2'),45:('sqrt(2)/2','sqrt(2)/2'),60:('sqrt(3)/2','1/2'),90:('1','0')}
        for angle,(s,c) in special.items():
            for signed in (angle,-angle):
                actual=M.sin_cos_degrees(signed)
                expected=(E.parse(s)*(1 if signed>=0 else -1),E.parse(c))
                for enclosure,number in zip(actual,expected):
                    low,high=E.bounds(number,340)
                    self.assertLessEqual(enclosure.lo,low);self.assertGreaterEqual(enclosure.hi,high)
        for angle in range(-720,721,90):
            self.assertTrue(all(v.lo==v.hi for v in M.sin_cos_degrees(angle)))

    def test_all_700_keys_with_independent_affine_matrix_oracle(self):
        seen=set();orientation_counts={'same':0,'reversed':0,'collapsed':0};nonquarter=0
        with localcontext() as ctx:
            ctx.prec=120
            for family in M.FAMILIES[M.TOPIC_ID]:
                for i in range(10):
                    for j in range(10):
                        q=family(i,j);r=q['response'];answer=json.loads(q['answer'])
                        fingerprint=json.dumps(r,sort_keys=True);self.assertNotIn(fingerprint,seen);seen.add(fingerprint)
                        self.assertLessEqual(len(q['answer']),512);self.assertEqual(len(r['fields']),10)
                        reference,area,orientation=reference_images(r);orientation_counts[orientation]+=1
                        nonquarter+=sum(s['type']=='rotate' and s['degrees']%90!=0 for s in r['motionSteps'])
                        enclosures,_,_=M.certified_images(r)
                        self.assertTrue(M.matches(q['answer'],r,'unused'))
                        self.assertEqual(answer['orientation'],orientation);self.assertEqual(Q(answer['areaFactor']),area)
                        for index,name in enumerate('ABCD'):
                            self.assertEqual(tuple(map(Q,r['source'][name])),tuple(map(Q,r['given']['segments'][index]['from'])))
                            for axis,number,bound in zip(('x','y'),reference[index],enclosures[index]):
                                key=axis+name
                                self.assertEqual(Q(answer[key]),Q(number.quantize(D('.001'),rounding=ROUND_HALF_UP)),(family.__name__,i,j,key))
                                self.assertLess(bound.hi-bound.lo,Q(1,10**60))
                                if bound.lo==bound.hi:self.assertLess(abs(decimal(bound.lo)-number),D('1e-105'))
                                else:
                                    self.assertLessEqual(bound.lo,Q(number));self.assertGreaterEqual(bound.hi,Q(number))
                        # The affine oracle also confirms true, unrounded
                        # edge ratios, independently of the supplied keys.
                        for n in range(4):
                            p,z=reference[n],reference[(n+1)%4]
                            original=[tuple(map(decimal,r['source'][name])) for name in 'ABCD']
                            old=sum((original[n][k]-original[(n+1)%4][k])**2 for k in range(2))
                            new=sum((p[k]-z[k])**2 for k in range(2))
                            self.assertLess(abs(new-decimal(area)*old),D('1e-100'))
                        wrong={**answer,'xD':str(Q(answer['xD'])+Q(1,1000))}
                        self.assertFalse(M.matches(json.dumps(wrong),r),'Fourth vertex cannot be ignored')
        self.assertEqual(len(seen),700);self.assertEqual(orientation_counts,{'same':490,'reversed':190,'collapsed':20})
        self.assertGreater(nonquarter,500)

    def test_rounding_cells_ties_and_explicit_insufficient_precision(self):
        for value,wanted in ((Q(1,2000),Q(1,1000)),(Q(-1,2000),Q(-1,1000)),(Q(999,2000),Q(1,2))):
            self.assertEqual(M.certified_round(M.interval(value)),wanted)
        for lo,hi in ((Q(499,10**6),Q(501,10**6)),(Q(-501,10**6),Q(-499,10**6))):
            with self.assertRaises(AnswerError):M.certified_round(M.Interval(lo,hi))
        base=M.translation_only(0,0)['response'];response=copy.deepcopy(base)
        response['source']={name:[str(x),str(y)] for name,(x,y) in zip('ABCD',((Q(1,2000),0),(Q(2001,2000),0),(Q(2001,2000),1),(Q(1,2000),1)))}
        response['motionSteps']=[M.rotation((0,0),90)]
        self.assertEqual(M.calculate(response)['yA'],Q(1,1000))
        # cos(60)/1000 is exactly a half-thousandth. The general Taylor
        # interval cannot resolve this equality and must NOT invent a key.
        response['source']={name:[str(x),str(y)] for name,(x,y) in zip('ABCD',((Q(1,1000),0),(Q(1001,1000),0),(Q(1001,1000),1),(Q(1,1000),1)))}
        response['motionSteps']=[M.rotation((0,0),60)]
        with self.assertRaises(AnswerError):M.calculate(response)

    def test_every_field_axis_scaling_and_composition_order(self):
        for family in M.FAMILIES[M.TOPIC_ID]:
            q=family(2,7);r=q['response'];data=json.loads(q['answer'])
            for field in r['fields']:
                key=field['key'];wrong=dict(data)
                wrong[key]=next(o['value'] for o in field['options'] if o['value']!=data[key]) if field['kind']=='choice' else str(Q(data[key])+Q(1,1000))
                self.assertFalse(M.matches(json.dumps(wrong),r),(family.__name__,key))
        q=M.rotation_reflection(4,3);response=copy.deepcopy(q['response'])
        axis=response['motionSteps'][1]['axis'];response['motionSteps'][1]['axis']=[str(-5*Q(v)) for v in axis]
        self.assertTrue(M.matches(q['answer'],response))
        q=M.two_centers(2,7);response=copy.deepcopy(q['response']);response['motionSteps'].reverse()
        self.assertFalse(M.matches(q['answer'],response))

    def test_negative_homothety_preserves_orientation_zero_collapses(self):
        q=M.homothety_rotation(3,1);data=json.loads(q['answer'])
        self.assertEqual(data['orientation'],'same');self.assertEqual(Q(data['areaFactor']),Q(9,4))
        q=M.full_composition(3,1);data=json.loads(q['answer'])
        self.assertEqual(data['orientation'],'reversed');self.assertEqual(Q(data['areaFactor']),Q(9,4))
        q=M.full_composition(3,4);data=json.loads(q['answer'])
        self.assertEqual(data['orientation'],'collapsed');self.assertEqual(data['areaFactor'],'0')
        self.assertEqual(len({(data['x'+n],data['y'+n]) for n in 'ABCD'}),1)

    def test_bounded_input_parameters_and_safe_feedback(self):
        q=M.arbitrary_rotation(1,3);data=json.loads(q['answer']);response=q['response']
        for raw in ('{}','[]','null',q['answer']+' '*513,'{"xA":"1","xA":"2"}',
                    json.dumps({**data,'xA':{'nested':'1'}}),json.dumps({**data,'xA':'sin(30)'}),json.dumps({**data,'extra':'1'})):
            with self.subTest(raw=raw[:40]),self.assertRaises(AnswerError):M.matches(raw,response)
            self.assertEqual(M.describe(raw,response),'—')
        self.assertFalse(M.matches(None,response));self.assertEqual(M.describe(None,response),'—')
        changed={**data,'xA':'0','areaFactor':'not-a-number'}
        with self.assertRaises(AnswerError):M.matches(json.dumps(changed),response)
        for angle in (True,1.5,36001,'30'):
            with self.assertRaises(AnswerError):M.sin_cos_degrees(angle)
        malformed=[[],[{'type':'unknown'}],[M.reflection((0,0,1))], [M.rotation((0,0),30)]*7]
        for steps in malformed:
            with self.assertRaises(AnswerError):M.calculate({**response,'motionSteps':steps})
        with self.assertRaises(AnswerError):M.calculate({**response,'source':{name:[str(i),str(i)] for i,name in enumerate('ABCD')}})


if __name__=='__main__':unittest.main()
