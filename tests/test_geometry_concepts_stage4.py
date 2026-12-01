"""Public-condition oracles: exact classifications, ray topology and counterexamples."""
import json
import itertools
import math
import re
import unittest
from fractions import Fraction as Q

from backend import geometry_concepts_stage4 as bank
from backend.function_answers import matches as fixed_matches
from backend.grading import AnswerError
from backend.solution_sets import parse_roots


def relation(a,b):return 'lt' if a<b else 'gt' if a>b else 'eq'
def sides_valid(s):return all(value>0 for value in s) and all(s[k]<s[(k+1)%3]+s[(k+2)%3] for k in range(3))
def side_kind(values):return 'equilateral' if values[0]==values[1]==values[2] else 'isosceles' if any(values[k]==values[(k+1)%3] for k in range(3)) else 'scalene'
def det(a,b):return a[0]*b[1]-a[1]*b[0]
def sub(a,b):return (a[0]-b[0],a[1]-b[1])
def length2(a,b):return sum((x-y)**2 for x,y in zip(a,b))
def product(a,b):return sum(x*y for x,y in zip(a,b))

def ray_pair(diagram,first,second):
    """Classify from incidence and signed sides, independent of slot numbers."""
    points=diagram['points'];angles={a['label'].split(' =')[0]:a for a in diagram['angles']}
    selected=[angles[first],angles[second]]
    if selected[0]['vertex']==selected[1]['vertex']:return 'other'
    p,q=points['P'],points['Q'];t=sub(q,p);line=sub(points['B'],points['A'])
    def location(angle):
        vertex=points[angle['vertex']];u=sub(points[angle['from']],vertex);v=sub(points[angle['to']],vertex)
        u=tuple(x/math.hypot(*u) for x in u);v=tuple(x/math.hypot(*v) for x in v);w=tuple(a+b for a,b in zip(u,v))
        other=q if angle['vertex']=='P' else p
        interior=det(line,w)*det(line,sub(other,vertex))>0
        return interior,det(t,w)>0
    (inside_a,side_a),(inside_b,side_b)=map(location,selected)
    if inside_a!=inside_b:return 'corresponding' if side_a==side_b else 'other'
    if inside_a:return 'same' if side_a==side_b else 'alternate'
    return 'same_ext' if side_a==side_b else 'alternate_ext'


class GeometryConceptsTests(unittest.TestCase):
    def test_every_classification_pattern_includes_all_distinct_permutations(self):
        for family in (bank.side_classification,bank.angle_classification):
            patterns={}
            for i in range(10):
                for j in range(10):
                    prompt=family(i,j)['ru']
                    values=tuple(map(Q,re.findall(r'∠[ABC]=([-\d]+)°',prompt) if family==bank.angle_classification else re.findall(r'(?:BC=a|CA=b|AB=c)=([-\d/]+)',prompt)))
                    if family==bank.side_classification:
                        scale=max(values);values=tuple(value/scale for value in values)
                    patterns.setdefault(tuple(sorted(values)),set()).add(values)
            for pattern,seen in patterns.items():self.assertEqual(seen,set(itertools.permutations(pattern)))

    def test_all_1600_variants_and_independent_source_conditions(self):
        count=0;side_types=set();angle_types=set();circle_positions=set();pair_types=set();traps=set();criteria=set();trig_angles=set()
        for topic,families in bank.FAMILIES.items():
            for family in families:
                prompts=set()
                for i in range(10):
                    for j in range(10):
                        task=family(i,j);count+=1;prompts.add(task['ru']);answer=json.loads(task['answer']);spec=task['response'];prompt=task['ru'];diagram=spec.get('geometryDiagram')
                        self.assertGreaterEqual(len(task['solution']),3);self.assertGreaterEqual(len(task['hints']),2);self.assertLessEqual(len(task['answer']),512);self.assertLessEqual(len(spec['fields']),12)
                        if spec['kind']=='geometry_counterexample':self.assertTrue(bank.matches(task['answer'],spec));continue
                        self.assertTrue(fixed_matches(task['answer'],spec,task['answer']))
                        if family==bank.side_classification:
                            sides=[Q(value) for value in re.findall(r'(?:BC=a|CA=b|AB=c)=([-\d/]+)',prompt)];self.assertEqual(len(sides),3)
                            valid=sides_valid(sides);side_types.add(answer['sides']);angle_types.add(answer['angles'])
                            self.assertEqual(answer['exists'],'yes' if valid else 'no');self.assertEqual(answer['sides'],side_kind(sides) if valid else 'impossible')
                            if valid:
                                a,b,c=sorted(sides);kind='right' if a*a+b*b==c*c else 'acute' if a*a+b*b>c*c else 'obtuse'
                                self.assertEqual(answer['angles'],kind)
                            else:self.assertEqual(answer['angles'],'impossible')
                        elif family==bank.angle_classification:
                            angles=list(map(int,re.findall(r'∠[ABC]=([-\d]+)°',prompt)));valid=min(angles)>0 and sum(angles)==180
                            self.assertEqual(answer['exists'],'yes' if valid else 'no');self.assertEqual(answer['sides'],side_kind(angles) if valid else 'impossible')
                            self.assertEqual(answer['angles'],'impossible' if not valid else 'acute' if all(v<90 for v in angles) else 'right' if 90 in angles else 'obtuse')
                        elif family in (bank.order_from_sides,bank.order_from_angles):
                            data=list(map(Q,re.findall(r'∠[ABC]=([-\d]+)°',prompt) if family==bank.order_from_angles else re.findall(r'(?:BC=a|CA=b|AB=c)=([-\d]+)',prompt)))
                            self.assertEqual([answer[key] for key in ('ab','bc','ac')],[relation(data[0],data[1]),relation(data[1],data[2]),relation(data[0],data[2])]);self.assertEqual(answer['reason'],'opposite')
                        elif family==bank.circle_elements:
                            points=diagram['points'];circle=diagram['circles'][0];o=points[circle['center']];radius=circle['radius']
                            for key,segment in zip(('first','second','third'),diagram['segments']):
                                a,b=points[segment['from']],points[segment['to']];has_center=math.dist(a,o)<1e-8 or math.dist(b,o)<1e-8
                                is_diameter=math.dist([(a[k]+b[k])/2 for k in range(2)],o)<1e-8
                                expected='radius' if has_center else 'diameter' if is_diameter else 'chord';self.assertEqual(answer[key],expected)
                            self.assertLess(math.dist(points['P'],o),radius);self.assertEqual(answer['insideCircle'],'no');self.assertEqual(answer['insideDisk'],'yes');self.assertEqual(answer['curve'],'arc')
                        elif family==bank.central_inscribed:
                            arc=Q(re.search(r'AB=([\d]+)°',prompt)[1]);self.assertEqual(Q(answer['alpha']),arc);self.assertEqual(Q(answer['beta']),arc/2);self.assertEqual(answer['alphaType'],'central');self.assertEqual(answer['betaType'],'inscribed')
                            for name in 'ABC':self.assertAlmostEqual(math.dist(diagram['points'][name],diagram['points']['O']),diagram['circles'][0]['radius'])
                        elif family==bank.line_circle:
                            r=Q(re.search(r'r=([-\d/]+)',prompt)[1]);d=Q(re.search(r'd=([-\d/]+)',prompt)[1]);expected='secant' if d<r else 'tangent' if d==r else 'external'
                            self.assertEqual(answer['position'],expected);self.assertEqual(Q(answer['count']),2 if d<r else 1 if d==r else 0);self.assertEqual(answer['relation'],relation(d,r))
                        elif family==bank.two_circles:
                            r1=Q(re.search(r'R=([-\d/]+)',prompt)[1]);r2=Q(re.search(r'r=([-\d/]+)',prompt)[1]);d=Q(re.search(r'd=([-\d/]+)',prompt)[1])
                            expected='coincident' if d==0 and r1==r2 else 'concentric' if d==0 else 'outside' if d>r1+r2 else 'external_touch' if d==r1+r2 else 'inside' if d<abs(r1-r2) else 'internal_touch' if d==abs(r1-r2) else 'cross'
                            self.assertEqual(answer['position'],expected);circle_positions.add(expected)
                            self.assertEqual(answer['count'],'many' if expected=='coincident' else 'one' if expected.endswith('touch') else 'two' if expected=='cross' else 'zero')
                        elif family==bank.identify_pairs:
                            first=re.search(r'Для ∠(\d+)',prompt)[1]
                            for key in ('corresponding','alternate','same'):self.assertEqual(ray_pair(diagram,first,answer[key]),key)
                            a,b=re.search(r'пару ∠(\d+) и ∠(\d+)',prompt).groups();expected=ray_pair(diagram,a,b);self.assertEqual(answer['pair'],expected);pair_types.add(expected)
                        elif family in (bank.parallel_criterion,bank.parallel_property):
                            data=re.findall(r'∠(\d+)=(\d+)°',prompt);first,alpha=data[0];alpha=int(alpha)
                            if family==bank.parallel_criterion:second,beta=data[1];beta=int(beta)
                            else:second=re.search(r'с ∠(\d+)',prompt)[1];beta=int(answer['second'])
                            typ=ray_pair(diagram,first,second);self.assertEqual(answer['pair'],typ);criteria.add(typ)
                            if family==bank.parallel_criterion:
                                valid=alpha+beta==180 if typ=='same' else alpha==beta;self.assertEqual(answer['parallel'],'yes' if valid else 'no');self.assertEqual(Q(answer['check']),alpha+beta if typ=='same' else alpha-beta)
                            else:self.assertEqual(beta,180-alpha if typ=='same' else alpha);self.assertEqual(answer['rule'],'supplement' if typ=='same' else 'equal')
                        elif family==bank.common_perpendicular:
                            beta=int(re.findall(r'∠\d+=(\d+)°',prompt)[1]);expected='yes' if beta==90 else 'no';self.assertEqual(answer['perpendicular'],expected);self.assertEqual(answer['parallel'],expected);self.assertEqual(answer['reason'],'both' if beta==90 else 'onlyone')
                        elif family==bank.quadrilateral_classification:
                            p=[tuple(map(Q,re.search(name+r'\(([-\d/]+);([-\d/]+)\)',prompt).groups())) for name in 'ABCD'];e=[sub(p[(k+1)%4],p[k]) for k in range(4)];pairs=[det(e[0],e[2])==0,det(e[1],e[3])==0];para=all(pairs);trap=sum(pairs)==1
                            rect=para and product(e[0],e[1])==0;rhombus=para and len({product(v,v) for v in e})==1
                            for key,value in [('parallelogram',para),('trapezoid',trap),('rectangle',rect),('rhombus',rhombus),('square',rect and rhombus)]:self.assertEqual(answer[key],'yes' if value else 'no')
                            if trap:
                                legs=(1,3) if pairs[0] else (0,2);expected='isosceles' if product(e[legs[0]],e[legs[0]])==product(e[legs[1]],e[legs[1]]) else 'right' if any(product(e[k],e[(k+1)%4])==0 for k in range(4)) else 'oblique'
                            else:expected='none'
                            traps.add(expected);self.assertEqual(answer['trapezoidType'],expected)
                            self.assertEqual(answer['diagonalsEqual'],'yes' if length2(p[0],p[2])==length2(p[1],p[3]) else 'no');self.assertEqual(answer['rightAngle'],'yes' if any(product(e[k],e[(k+1)%4])==0 for k in range(4)) else 'no');self.assertEqual(set(parse_roots(answer['legSum'])),{Q(180)} if trap else set());self.assertEqual(answer['baseAngles'],'na' if not trap else 'yes' if expected=='isosceles' else 'no')
                        elif family==bank.quadrilateral_sufficiency:
                            positive=('обе пары противоположных сторон параллельны','одна и та же пара','диагонали делятся','три внутренних угла','обе пары противоположных углов')
                            condition=re.search(r'ТОЛЬКО: (.+?)\. Не',prompt)[1]
                            para='yes' if any(text in condition for text in positive) else 'no' if 'ровно одна пара' in condition else 'unknown';trap='no' if para=='yes' else 'yes' if para=='no' else 'unknown';self.assertEqual(answer,{'parallelogram':para,'trapezoid':trap})
                        elif family==bank.all_trig:
                            a,b,c=re.search(r'прямоугольном ([A-Z])([A-Z])([A-Z])',prompt).groups();alpha=re.search(r'α=∠([A-Z])',prompt)[1];trig_angles.add((a,b,c,alpha));lengths={a+c:Q(re.search(a+c+r'=([-\d/]+)',prompt)[1]),b+c:Q(re.search(b+c+r'=([-\d/]+)',prompt)[1]),a+b:Q(re.search(a+b+r'=([-\d/]+)',prompt)[1])};hyp=lengths[a+b];op=lengths[b+c] if alpha==a else lengths[a+c];adj=lengths[a+c] if alpha==a else lengths[b+c]
                            self.assertEqual(lengths[a+c]**2+lengths[b+c]**2,hyp**2)
                            self.assertEqual({key:Q(answer[key]) for key in ('sin','cos','tg','ctg')},{'sin':op/hyp,'cos':adj/hyp,'tg':op/adj,'ctg':adj/op});self.assertEqual(answer['hyp'],a+b);self.assertEqual(answer['opposite'],b+c if alpha==a else c+a);self.assertEqual(answer['adjacent'],c+a if alpha==a else b+c)
                self.assertEqual(len(prompts),100,(topic,family.__name__))
        self.assertEqual(count,1600);self.assertEqual(side_types,{'scalene','isosceles','equilateral','impossible'});self.assertEqual(angle_types,{'acute','right','obtuse','impossible'});self.assertEqual(len(circle_positions),7);self.assertEqual(pair_types,{'corresponding','alternate','same','alternate_ext','same_ext','other'});self.assertEqual(criteria,{'corresponding','alternate','same'});self.assertEqual(traps,{'none','isosceles','right','oblique'});self.assertGreaterEqual(len(trig_angles),12)

    def test_every_fixed_field_changes_the_result(self):
        for families in bank.FAMILIES.values():
            for family in families:
                task=family(1,2)
                if task['response']['kind']!='function':continue
                target=json.loads(task['answer'])
                for field in task['response']['fields']:
                    key=field['key'];wrong=dict(target);wrong[key]=str(Q(target[key])+1) if field['kind']=='number' else '999' if field['kind']=='roots' else next(option['value'] for option in field['options'] if option['value']!=target[key])
                    self.assertFalse(fixed_matches(json.dumps(wrong),task['response'],task['answer']),(family.__name__,key))

    def test_counterexamples_are_not_compared_to_fixed_vertices(self):
        for i in range(3):
            task=bank.counterexample(i,0);points=bank.parse_counterexample(task['answer']);other={axis+name:str(2*value+11) for name,p in zip('ABCD',points) for axis,value in zip('xy',p)}
            self.assertTrue(bank.matches(json.dumps(other),task['response'],task['answer']))
            for bad in ([(0,0),(4,0),(4,4),(0,4)],[(0,0),(4,4),(0,4),(4,0)],[(0,0),(1,0),(2,0),(3,0)],[(0,0),(4,0),(1,1),(0,4)]):
                raw=json.dumps({axis+name:str(value) for name,p in zip('ABCD',bad) for axis,value in zip('xy',p)})
                self.assertFalse(bank.matches(raw,task['response']))
        square=bank.quad_predicates([(Q(0),Q(0)),(Q(2),Q(0)),(Q(2),Q(2)),(Q(0),Q(2))]);self.assertTrue(square['square']);self.assertFalse(square['trapezoid'])

    def test_counterexample_input_bounds_duplicate_keys_and_nonmatching_premise(self):
        task=bank.counterexample(0,0);spec=task['response'];target=json.loads(task['answer'])
        for wrong in ({},[],{**target,'xA':1},{**target,'extra':'1'},{**target,'yA':''},{**target,'xA':'10001'},{**target,'xA':'1/0'}):
            with self.subTest(wrong=wrong),self.assertRaises(AnswerError):bank.matches(json.dumps(wrong),spec)
        for raw in ('broken','x'*513,'{"xA":"0","xA":"1"}', '['*240+'0'+']'*240):
            with self.assertRaises(AnswerError):bank.matches(raw,spec)
        self.assertEqual(bank.describe('broken',spec),'—');self.assertFalse(bank.matches(None,spec))


if __name__=='__main__':unittest.main()
