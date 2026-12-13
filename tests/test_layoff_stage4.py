import json
import math
import unittest
from fractions import Fraction as Q

from backend import exact_radicals as E, layoff_stage4 as M
from backend.grading import AnswerError


def numeric(text):
    low,high=E.bounds(E.parse(text),64);return float((low+high)/2)
def vec(a,b):return b[0]-a[0],b[1]-a[1]
def length(v):return math.hypot(*v)
def angle(u,v):return math.degrees(math.atan2(abs(u[0]*v[1]-u[1]*v[0]),u[0]*v[0]+u[1]*v[1]))


class LayoffTests(unittest.TestCase):
    def test_600_conditions_against_independent_geometry(self):
        seen=set()
        for family in M.FAMILIES[M.TOPIC_ID]:
            for i in range(10):
                for j in range(10):
                    q=family(i,j);s=q['response'];v=json.loads(q['answer']);source={n:tuple(map(numeric,p)) for n,p in s['source'].items()}
                    self.assertNotIn(q['ru'],seen);seen.add(q['ru']);self.assertTrue(M.matches(q['answer'],s));self.assertLessEqual(len(q['answer']),512)
                    a,b,p=source['A'],source['B'],(numeric(v['xP']),numeric(v['yP']));ab,ap=vec(a,b),vec(a,p)
                    if s['mode'] in ('length','measure_lengths'):
                        self.assertAlmostEqual(ab[0]*ap[1]-ab[1]*ap[0],0,places=8)
                        self.assertGreater(ab[0]*ap[0]+ab[1]*ap[1],0)
                        self.assertAlmostEqual(length(ap),numeric(s['given']['length']),places=8)
                        if s['mode']=='measure_lengths':
                            c=source['C'];self.assertAlmostEqual(numeric(v['AB']),math.dist(a,b),places=8)
                            self.assertAlmostEqual(numeric(v['AC']),math.dist(a,c),places=8);self.assertAlmostEqual(numeric(v['CB']),math.dist(c,b),places=8)
                    elif s['mode'] in ('angle','measure_angles'):
                        u,w=vec(source['V'],source['U']),vec(source['V'],source['W'])
                        expected=angle(u,w);self.assertAlmostEqual(angle(ab,ap),expected,places=8)
                        self.assertAlmostEqual(numeric(v['angle']),expected,delta=.00500001)
                        self.assertGreater((ab[0]*ap[1]-ab[1]*ap[0])*s['given']['side'],0)
                        if s['mode']=='measure_angles':
                            z=vec(source['V'],source['Z']);self.assertAlmostEqual(angle(u,z)+angle(z,w),expected,places=8)
                            self.assertAlmostEqual(numeric(v['first']),angle(u,z),delta=.00500001);self.assertAlmostEqual(numeric(v['second']),angle(z,w),delta=.00500001)
                    else:
                        u,v0,w=source['U'],source['V'],source['W']
                        self.assertAlmostEqual(math.dist(u,v0),math.dist(a,b),places=8)
                        self.assertAlmostEqual(math.dist(u,w),math.dist(a,p),places=8);self.assertAlmostEqual(math.dist(v0,w),math.dist(b,p),places=8)
                        if s['mode']=='isometry':
                            m11,m12,m21,m22,tx,ty=[numeric(v[key]) for key in ('m11','m12','m21','m22','tx','ty')]
                            for original,target in ((u,a),(v0,b),(w,p)):
                                actual=(m11*original[0]+m12*original[1]+tx,m21*original[0]+m22*original[1]+ty)
                                self.assertAlmostEqual(actual[0],target[0],places=8);self.assertAlmostEqual(actual[1],target[1],places=8)
                            self.assertAlmostEqual(abs(m11*m22-m12*m21),1,places=8)

    def test_angle_ray_has_many_valid_points_but_wrong_halfplane_is_rejected(self):
        for family in (M.angle,M.measure_angles):
            q=family(4,7);s=q['response'];v=json.loads(q['answer']);a=tuple(map(E.parse,s['source']['A']))
            p=(E.parse(v['xP']),E.parse(v['yP']));displacement=tuple(x-y for x,y in zip(p,a))
            for factor,valid in ((Q(3,2),True),(Q(-1),False),(Q(0),False)):
                altered={**v,'xP':E.format(a[0]+factor*displacement[0]),'yP':E.format(a[1]+factor*displacement[1])}
                self.assertEqual(M.matches(json.dumps(altered),s),valid)

    def test_full_isometry_certificate_and_length_direction(self):
        q=M.isometry(5,6);s=q['response'];v=json.loads(q['answer'])
        for key in ('xP','m11','m12','m21','m22','tx','ty'):
            changed={**v,key:E.format(E.parse(v[key])+1)};self.assertFalse(M.matches(json.dumps(changed),s),key)
        q=M.length(3,4);s=q['response'];v=json.loads(q['answer']);a=tuple(map(E.parse,s['source']['A']))
        v['xP']=E.format(2*a[0]-E.parse(v['xP']));v['yP']=E.format(2*a[1]-E.parse(v['yP']))
        self.assertFalse(M.matches(json.dumps(v),s),'The opposite ray has the right distance but wrong direction')

    def test_format_is_bounded_and_no_duplicate_fields(self):
        q=M.copy(2,3)
        for raw in ('{}','[]','{"xP":"1","xP":"2"}','__import__("os")','x'*513):
            with self.assertRaises(AnswerError):M.matches(raw,q['response'])
        self.assertEqual(M.describe('broken',q['response']),'—')

    def test_exact_supplement_sign_and_halfplane_for_all_200_angles(self):
        # Reflection in AB changes the half-plane but preserves the angle.
        # Reflection in the perpendicular to AB preserves the half-plane,
        # changes dot's sign and gives the supplementary angle. Thus a
        # squared-cosine-only checker would fail this independent oracle.
        counts={'acute':0,'right':0,'obtuse':0}
        for family in (M.angle,M.measure_angles):
            for i in range(10):
                for j in range(10):
                    q=family(i,j);s=q['response'];answer=json.loads(q['answer'])
                    source={n:tuple(map(E.parse,p)) for n,p in s['source'].items()}
                    a,b=source['A'],source['B'];base=tuple(y-x for x,y in zip(a,b));den=sum(x*x for x in base)
                    own=tuple(E.parse(answer[axis+'P'])-a[k] for k,axis in enumerate(('x','y')))
                    projection=sum(x*y for x,y in zip(base,own))/den
                    original_dot=sum((source['U'][k]-source['V'][k])*(source['W'][k]-source['V'][k]) for k in range(2))
                    counts['acute' if original_dot>0 else 'obtuse' if original_dot<0 else 'right']+=1
                    def submitted(displacement):
                        return json.dumps({**answer,**{axis+'P':E.format(a[k]+displacement[k]) for k,axis in enumerate(('x','y'))}})
                    self.assertTrue(M.matches(submitted(tuple(2*x for x in own)),s))
                    wrong_side=tuple(2*projection*base[k]-own[k] for k in range(2))
                    self.assertFalse(M.matches(submitted(wrong_side),s))
                    supplement=tuple(own[k]-2*projection*base[k] for k in range(2))
                    self.assertEqual(M.matches(submitted(supplement),s),original_dot==0)
                    self.assertFalse(M.matches(submitted((E.rational(0),E.rational(0))),s))
        self.assertEqual(counts,{'acute':80,'right':40,'obtuse':80})

    def test_exact_mirrored_copies_and_global_reflection_certificates(self):
        for family in (M.copy,M.isometry):
            for i in range(10):
                for j in range(10):
                    q=family(i,j);s=q['response'];answer=json.loads(q['answer'])
                    source={n:tuple(map(Q,p)) for n,p in s['source'].items()}
                    a,b=source['A'],source['B'];v=tuple(y-x for x,y in zip(a,b));den=sum(x*x for x in v)
                    # Exact affine reflection in the line through A,B.
                    matrix=tuple(tuple(2*v[row]*v[col]/den-(1 if row==col else 0) for col in range(2)) for row in range(2))
                    translation=tuple(a[row]-sum(matrix[row][k]*a[k] for k in range(2)) for row in range(2))
                    transform=lambda p:tuple(sum(matrix[row][k]*p[k] for k in range(2))+translation[row] for row in range(2))
                    own=tuple(E.parse(answer[axis+'P']) for axis in ('x','y'));mirror=transform(own)
                    changed={**answer,**{axis+'P':E.format(mirror[k]) for k,axis in enumerate(('x','y'))}}
                    changed['orientation']='same' if answer['orientation']=='reversed' else 'reversed'
                    # The other solution is a valid isometric copy, but only
                    # for the opposite explicitly chosen half-plane.
                    opposite={**s,'given':{**s['given'],'side':-s['given']['side']}}
                    if s['mode']=='isometry':
                        old=tuple(tuple(Q(answer[f'm{row+1}{col+1}']) for col in range(2)) for row in range(2))
                        composed=tuple(tuple(sum(matrix[row][k]*old[k][col] for k in range(2)) for col in range(2)) for row in range(2))
                        shift=transform(tuple(Q(answer[k]) for k in ('tx','ty')))
                        changed.update({f'm{row+1}{col+1}':str(composed[row][col]) for row in range(2) for col in range(2)})
                        changed.update(tx=str(shift[0]),ty=str(shift[1]))
                    self.assertFalse(M.matches(json.dumps(changed),s))
                    self.assertTrue(M.matches(json.dumps(changed),opposite))
                    original_cross=(source['V'][0]-source['U'][0])*(source['W'][1]-source['U'][1])-(source['V'][1]-source['U'][1])*(source['W'][0]-source['U'][0])
                    self.assertNotEqual(original_cross,0)
                    self.assertEqual(sum((source['V'][k]-source['U'][k])**2 for k in range(2)),den)


if __name__=='__main__':unittest.main()
