"""Independent incidence/angle oracles for all exact special-line constructions."""
import ast
import json
import math
import unittest

from backend import exact_radicals as E
from backend import triangle_constructions as bank
from backend.grading import AnswerError


def approximate(raw):
    def visit(node):
        if isinstance(node,ast.Constant) and type(node.value) in (int,float):return node.value
        if isinstance(node,ast.UnaryOp):return -visit(node.operand) if isinstance(node.op,ast.USub) else visit(node.operand)
        if isinstance(node,ast.BinOp):
            a,b=visit(node.left),visit(node.right)
            if isinstance(node.op,ast.Add):return a+b
            if isinstance(node.op,ast.Sub):return a-b
            if isinstance(node.op,ast.Mult):return a*b
            if isinstance(node.op,ast.Div):return a/b
            if isinstance(node.op,ast.Pow):return a**b
        if isinstance(node,ast.Call) and isinstance(node.func,ast.Name) and node.func.id=='sqrt' and len(node.args)==1:return math.sqrt(visit(node.args[0]))
        raise AssertionError(ast.dump(node))
    return visit(ast.parse(raw,mode='eval').body)
def sub(a,b):return (a[0]-b[0],a[1]-b[1])
def dot(a,b):return sum(x*y for x,y in zip(a,b))
def cross(a,b):return a[0]*b[1]-a[1]*b[0]
def cosine(a,b):return dot(a,b)/math.hypot(*a)/math.hypot(*b)
def location(t):return 'at_B' if abs(t)<1e-8 else 'at_C' if abs(t-1)<1e-8 else 'before_B' if t<0 else 'after_C' if t>1 else 'inside'
def relation(a,b):return 'eq' if abs(a-b)<1e-8 else 'lt' if a<b else 'gt'


class TriangleConstructionTests(unittest.TestCase):
    def close_point(self,a,b):
        for x,y in zip(a,b):self.assertAlmostEqual(x,y,places=8)

    def check_perpendicular(self,vertex,first,second,foot):
        u=sub(second,first);w=sub(foot,first)
        self.assertAlmostEqual(cross(u,w),0,places=7)
        self.assertAlmostEqual(dot(sub(vertex,foot),u),0,places=7)
        return location(dot(w,u)/dot(u,u))

    def test_all_600_constructions_by_independent_geometry(self):
        count=0;types=set();locations=set();coincidences=set();radicals=False
        for family in bank.FAMILIES[bank.TOPIC_ID]:
            prompts=set()
            for i in range(10):
                for j in range(10):
                    task=family(i,j);count+=1;prompts.add(task['ru']);spec=task['response'];key=json.loads(task['answer']);source={name:tuple(map(approximate,p)) for name,p in spec['source'].items()};a,b,c=(source[name] for name in 'ABC');kind=spec['construction'];radicals|='sqrt' in task['answer']
                    self.assertTrue(bank.matches(task['answer'],spec));self.assertLessEqual(len(task['answer']),512);self.assertLessEqual(len(spec['fields']),12);self.assertGreaterEqual(len(task['solution']),3)
                    def p(name):return (approximate(key['x'+name]),approximate(key['y'+name]))
                    sides=sorted(math.dist(x,y)**2 for x,y in ((a,b),(b,c),(c,a)));gap=sides[2]-sides[1]-sides[0];types.add('right' if abs(gap)<1e-8 else 'obtuse' if gap>0 else 'acute')
                    if kind=='median':
                        self.close_point(p('P'),tuple((x+y)/2 for x,y in zip(b,c)));same=abs(math.dist(a,b)-math.dist(a,c))<1e-8;self.assertEqual(key['coincide'],'yes' if same else 'no');coincidences.add(key['coincide'])
                    elif kind=='altitude':
                        loc=self.check_perpendicular(a,b,c,p('P'));self.assertEqual(key['location'],loc);locations.add(loc)
                    elif kind=='bisector':
                        v=p('P');u=sub(c,b);t=dot(sub(v,b),u)/dot(u,u);self.assertGreater(t,0);self.assertLess(t,1);self.assertAlmostEqual(cross(sub(v,b),u),0,places=7)
                        self.assertAlmostEqual(cosine(sub(b,a),sub(v,a)),cosine(sub(v,a),sub(c,a)),places=8,msg='Both actual angles, not a prefilled expected coordinate, must be equal')
                        self.assertAlmostEqual(approximate(key['ratio']),math.dist(v,b)/math.dist(v,c),places=8)
                    elif kind=='perp_bisector':
                        v,w=p('P'),p('Q');self.assertGreater(math.dist(v,w),1e-8)
                        for point in (v,w):self.assertAlmostEqual(math.dist(point,b),math.dist(point,c),places=8)
                        self.assertAlmostEqual(dot(sub(v,w),sub(b,c)),0,places=7);self.assertEqual(key['hasVertex'],'yes' if abs(math.dist(a,b)-math.dist(a,c))<1e-8 else 'no')
                    elif kind=='midline':
                        v,w=p('P'),p('Q');self.close_point(v,tuple((x+y)/2 for x,y in zip(a,b)));self.close_point(w,tuple((x+y)/2 for x,y in zip(a,c)))
                        self.assertAlmostEqual(cross(sub(v,w),sub(b,c)),0,places=7);self.assertAlmostEqual(math.dist(v,w)/math.dist(b,c),.5);self.assertEqual(key['parallel'],'yes');self.assertEqual(approximate(key['ratio']),.5)
                    else:
                        heights=[]
                        for vertex,first,second,name in [('A','B','C','H'),('B','C','A','I'),('C','A','B','J')]:
                            foot=p(name);loc=self.check_perpendicular(source[vertex],source[first],source[second],foot);self.assertEqual(key['location'+vertex],loc);locations.add(loc);heights.append(math.dist(source[vertex],foot))
                        for keyname,left,right in [('ab',0,1),('bc',1,2),('ac',0,2)]:self.assertEqual(key[keyname],relation(heights[left],heights[right]))
            self.assertEqual(len(prompts),100)
        self.assertEqual(count,600);self.assertEqual(types,{'acute','right','obtuse'});self.assertEqual(locations,{'inside','at_B','at_C','before_B','after_C'});self.assertEqual(coincidences,{'yes','no'});self.assertTrue(radicals)

    def test_perturbed_points_and_each_property_fail_without_tolerance(self):
        for family in bank.FAMILIES[bank.TOPIC_ID]:
            if family==bank.perp_bisector:continue
            task=family(0,1);target=json.loads(task['answer'])
            for field in task['response']['fields']:
                key=field['key'];wrong=dict(target)
                wrong[key]='('+target[key]+')+1/100000000000000000000' if field['kind']=='number' else next(option['value'] for option in field['options'] if option['value']!=target[key])
                self.assertFalse(bank.matches(json.dumps(wrong),task['response']),(family.__name__,key))

    def test_any_two_distinct_points_on_the_perpendicular_bisector_are_accepted(self):
        for i in range(3):
            task=bank.perp_bisector(i,2);target=json.loads(task['answer']);p=tuple(E.parse(target['xP'] if axis==0 else target['yP']) for axis in range(2));q=tuple(E.parse(target['xQ'] if axis==0 else target['yQ']) for axis in range(2));direction=tuple(y-x for x,y in zip(p,q))
            other={**target,**{'xP':E.format(p[0]+2*direction[0]),'yP':E.format(p[1]+2*direction[1]),'xQ':E.format(p[0]-3*direction[0]),'yQ':E.format(p[1]-3*direction[1])}}
            self.assertNotEqual(other,target);self.assertTrue(bank.matches(json.dumps(other),task['response'],task['answer']))
            identical={**target,'xQ':target['xP'],'yQ':target['yP']};self.assertFalse(bank.matches(json.dumps(identical),task['response']))
            source={name:tuple(map(E.parse,p)) for name,p in task['response']['source'].items()};u=tuple(c-b for b,c in zip(source['B'],source['C']));off={**target,'xP':E.format(p[0]+u[0]/1000000),'yP':E.format(p[1]+u[1]/1000000)};self.assertFalse(bank.matches(json.dumps(off),task['response']))

    def test_bisector_rejects_external_and_negative_ratio(self):
        task=bank.bisector(0,1);target=json.loads(task['answer']);source=task['response']['source'];wrong={**target,'xP':source['B'][0],'yP':source['B'][1]};self.assertFalse(bank.matches(json.dumps(wrong),task['response']))
        negative={**target,'ratio':'-('+target['ratio']+')'};self.assertFalse(bank.matches(json.dumps(negative),task['response']))

    def test_malformed_shapes_and_radical_inputs_are_rejected(self):
        task=bank.median(0,0);spec=task['response'];target=json.loads(task['answer'])
        for wrong in ({},[],{**target,'extra':'0'},{**target,'xP':0},{**target,'xP':''},{**target,'xP':'sqrt(-1)'},{**target,'xP':'1/0'},{**target,'xP':'10001'}):
            with self.subTest(wrong=wrong),self.assertRaises(AnswerError):bank.matches(json.dumps(wrong),spec)
        for raw in ('broken','x'*513,'{"xP":"0","xP":"1"}', '['*240+'0'+']'*240):
            with self.assertRaises(AnswerError):bank.matches(raw,spec)
        self.assertFalse(bank.matches(None,spec));self.assertEqual(bank.describe('broken',spec),'—');self.assertIn('координата',bank.describe(task['answer'],spec))


if __name__=='__main__':unittest.main()
