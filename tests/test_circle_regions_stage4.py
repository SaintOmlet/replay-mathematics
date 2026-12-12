import copy
import json
import math
import unittest
from fractions import Fraction as Q

from backend import circle_regions_stage4 as M
from backend import exact_radicals as E
from backend.grading import AnswerError


def approximate(value):
    low,high=E.bounds(value,bits=80);return float((low+high)/2)


class CircleRegionTests(unittest.TestCase):
    def test_six_hundred_from_selected_arc_and_coordinate_triangle(self):
        seen=set();angles=set();operations=set();units=set()
        for family in M.FAMILIES[M.TOPIC_ID]:
            for i in range(10):
                for j in range(10):
                    t=family(i,j);r=t['response'];g=r['given'];request=r['request'];answer=json.loads(t['answer'])
                    self.assertEqual(t,family(i,j));self.assertNotIn(t['ru'],seen);seen.add(t['ru']);self.assertTrue(M.matches(t['answer'],r));self.assertLess(len(t['answer']),512)
                    self.assertNotIn('answer',json.dumps(r));self.assertGreaterEqual(len(t['solution']),4)
                    radius=Q(g['radius']);alpha=Q(g['angle'])*(180 if g['unit']=='pi' else 1);angles.add(alpha);units.add(g['unit'])
                    if request=='minor_segment':ccw=alpha<=180;segment=True
                    elif request=='major_segment':ccw=alpha>=180;segment=True
                    else:ccw=request.startswith('ccw');segment=request.endswith('segment')
                    theta=alpha if ccw else 360-alpha;expected_region=('segment' if segment else 'sector')+('_ccw' if ccw else '_cw')
                    self.assertEqual(answer['region'],expected_region)
                    numbers={key:E.parse(answer[key]) for key in ('theta','arcPi','sectorPi','triangle','areaPi','areaConstant')}
                    self.assertEqual(numbers['theta'],E.rational(theta));self.assertEqual(numbers['arcPi'],E.rational(radius*theta/180));self.assertEqual(numbers['sectorPi'],E.rational(radius*radius*theta/360));self.assertEqual(numbers['areaPi'],numbers['sectorPi'])
                    phi=math.radians(float(theta));A=(float(radius),0);B=(float(radius)*math.cos(phi),float(radius)*math.sin(phi))
                    triangle=abs(A[0]*B[1]-A[1]*B[0])/2
                    self.assertAlmostEqual(approximate(numbers['triangle']),triangle,places=8)
                    sector=math.pi*float(radius*radius*theta/360);area=sector-(A[0]*B[1]-A[1]*B[0])/2 if segment else sector
                    self.assertAlmostEqual(approximate(numbers['areaPi'])*math.pi+approximate(numbers['areaConstant']),area,places=8)
                    operation='unchanged' if not segment or theta in (0,180,360) else 'subtract' if theta<180 else 'add';self.assertEqual(answer['operation'],operation);operations.add(operation)
                    self.assertGreaterEqual(area,-1e-9);self.assertLessEqual(area,math.pi*float(radius*radius)+1e-9)
        self.assertEqual(len(seen),600);self.assertTrue({0,180,360,225,330}<=angles);self.assertEqual(units,{'deg','pi'});self.assertEqual(operations,{'subtract','add','unchanged'})

    def test_complements_and_half_circles_without_answer_helper(self):
        for i in range(10):
            for j in range(10):
                minor=M.minor_segment(i,j);major=M.major_segment(i,j)
                a={k:E.parse(v) for k,v in json.loads(minor['answer']).items() if k not in ('region','operation')}
                b={k:E.parse(v) for k,v in json.loads(major['answer']).items() if k not in ('region','operation')}
                radius=E.parse(minor['response']['given']['radius'])
                self.assertEqual(a['areaPi']+b['areaPi'],radius*radius);self.assertEqual(a['areaConstant']+b['areaConstant'],0);self.assertEqual(a['theta']+b['theta'],360);self.assertEqual(a['arcPi']+b['arcPi'],2*radius)
                alpha=Q(minor['response']['given']['angle'])
                if alpha==180:
                    for task in (minor,major):
                        value=json.loads(task['answer']);value['region']='segment_cw' if value['region']=='segment_ccw' else 'segment_ccw'
                        self.assertTrue(M.matches(json.dumps(value),task['response']))

    def test_wrong_regions_decomposition_and_approximation_rejected(self):
        for family in M.FAMILIES[M.TOPIC_ID]:
            task=family(1,2);r=task['response'];answer=json.loads(task['answer'])
            for key,value in answer.items():
                bad=dict(answer)
                if key=='region':bad[key]='sector_ccw' if value.startswith('segment') else 'segment_ccw'
                elif key=='operation':bad[key]='subtract' if value!='subtract' else 'add'
                else:bad[key]=E.format(E.parse(value)+Q(1,10**7))
                self.assertFalse(M.matches(json.dumps(bad),r))
        task=M.minor_segment(0,2);answer=json.loads(task['answer']);answer['triangle']=str(round(approximate(E.parse(answer['triangle'])),6));self.assertFalse(M.matches(json.dumps(answer),task['response']))

    def test_strict_shape_resources_and_safe_description(self):
        task=M.minor_segment(2,3);r=task['response'];answer=json.loads(task['answer'])
        bad=['[]','null','{}','x'*1025,json.dumps(dict(answer,extra='π')),'{"region":"sector_ccw","region":"segment_ccw"}']
        for value in ('nan',True,None,[],{}) :
            clone=dict(answer);clone['triangle']=value;bad.append(json.dumps(clone))
        for value in bad:
            with self.assertRaises(AnswerError):M.matches(value,r)
        for given in ({'radius':'0','angle':'60','unit':'deg'},{'radius':'2','angle':'61','unit':'deg'},{'radius':'2','angle':'1/3','unit':'invalid'},{'radius':'2','angle':'60','unit':'deg','answer':'5'}):
            broken=copy.deepcopy(r);broken['given']=given
            with self.assertRaises(AnswerError):M.matches(task['answer'],broken)
        self.assertFalse(M.matches(None,r));self.assertEqual(M.describe('bad',r),'—');self.assertIn('площадь',M.describe(task['answer'],r));self.assertNotIn('areaPi',M.describe(task['answer'],r))


if __name__=='__main__':unittest.main()
