"""Independent directed-boundary oracle for authored area dissections.

Production uses exact ear clipping/convex intersections. This suite instead
splits all edges at every rational vertex and cancels directed internal seams.
Equality of the oriented boundary chains proves the coverage multiplicity,
independently of production clipping and independently of area totals alone.
"""
import copy
import json
from fractions import Fraction as Q
import unittest

from backend import area_dissection_stage4 as M
from backend.expressions import Expression
from backend.grading import AnswerError


def area(points):
    result=sum(a[0]*b[1]-a[1]*b[0] for a,b in zip(points,points[1:]+points[:1]))/2
    return abs(result)


def orient(points):
    signed=sum(a[0]*b[1]-a[1]*b[0] for a,b in zip(points,points[1:]+points[:1]))
    return points if signed>0 else list(reversed(points))


def vertex_list(raw):return [tuple(map(Q,row.strip().split(';'))) for row in raw.replace('\n','|').split('|') if row.strip()]


def image(points,piece):
    a,b,c,d,tx,ty=(Q(piece[key]) for key in ('a','b','c','d','tx','ty'))
    return [(a*x+b*y+tx,c*x+d*y+ty) for x,y in points]


def boundary(polygons,all_vertices):
    result={}
    for points in polygons:
        points=orient(points)
        for a,b in zip(points,points[1:]+points[:1]):
            axis=0 if a[0]!=b[0] else 1
            split=[]
            for p in all_vertices:
                if (b[0]-a[0])*(p[1]-a[1])!=(b[1]-a[1])*(p[0]-a[0]):continue
                t=(p[axis]-a[axis])/(b[axis]-a[axis])
                if 0<=t<=1:split.append((t,p))
            ordered=[p for _,p in sorted(split)]
            for first,second in zip(ordered,ordered[1:]):
                if first==second:continue
                key=tuple(sorted((first,second)));sign=1 if first==key[0] else -1
                result[key]=result.get(key,0)+sign
    return {edge:count for edge,count in result.items() if count}


def same_coverage(parts,container):
    vertices=set(p for points in parts+[container] for p in points)
    return boundary(parts,vertices)==boundary([container],vertices)


def polynomial(raw,mode):
    names=('a','h','t') if mode=='triangle' else ('a','b','h','t');value=Expression(raw,names)
    numerator,denominator=value.value;zero=(0,)*len(names)
    return {p:c/denominator[zero] for p,c in numerator.items() if c}


class AreaDissectionTests(unittest.TestCase):
    def test_500_true_partitions_against_directed_boundary_chain_oracle(self):
        prompts=set();largest=0;external=0;max_parts=0
        for family in M.FAMILIES[M.TOPIC_ID][:5]:
            for i in range(10):
                for j in range(10):
                    task=family(i,j);r=task['response'];data=json.loads(task['answer']);mode=r['given']['mode']
                    self.assertEqual(task,family(i,j));self.assertNotIn(task['ru'],prompts);prompts.add(task['ru']);largest=max(largest,len(task['answer']));max_parts=max(max_parts,len(data['pieces']))
                    self.assertTrue(M.matches(task['answer'],r),(mode,i,j));self.assertNotIn('answer',json.dumps(r));self.assertLessEqual(len(r['proofFields']),12)
                    original=[tuple(map(Q,p)) for p in r['source']];target=[tuple(map(Q,p)) for p in r['target']];groups=[[] for _ in range(r['sourceCopies'])];images=[]
                    for piece in data['pieces']:
                        source=vertex_list(piece['vertices']);transformed=image(source,piece);groups[int(piece['copy'])].append(source);images.append(transformed)
                        # All pair distances, not merely the determinant or
                        # the production orthogonal-column predicate.
                        for k,a in enumerate(source):
                            for l,b in enumerate(source):
                                self.assertEqual(sum((a[d]-b[d])**2 for d in range(2)),sum((transformed[k][d]-transformed[l][d])**2 for d in range(2)))
                    for copy_index,parts in enumerate(groups):
                        self.assertTrue(same_coverage(parts,original),(mode,i,j,'source',copy_index))
                        self.assertEqual(sum(map(area,parts),Q(0)),area(original))
                    self.assertTrue(same_coverage(images,target),(mode,i,j,'target'));self.assertEqual(sum(map(area,images),Q(0)),area(target))
                    self.assertEqual(area(original)*r['sourceCopies'],area(target))
                    if mode in ('triangle','trapezoid'):
                        proof=data['proof'];base='a' if mode=='triangle' else 'a+b'
                        expected={'copyX':base+'+t','copyY':'h','base':base,'height':'h','footX':'t','footY':'0','perpDot':'0','wrapPeriod':base,'wholeArea':'('+base+')*h','area':'('+base+')*h/2'}
                        for key,value in expected.items():self.assertEqual(polynomial(proof[key],mode),polynomial(value,mode))
                        apex=original[-1] if mode=='trapezoid' else original[2];external+=apex[0]<0 or apex[0]>original[1][0]
                        # Source measurements verify the foot and that h is
                        # perpendicular, including either external side.
                        a=original[1][0];h=apex[1];t=apex[0];b=original[2][0]-original[3][0] if mode=='trapezoid' else Q(0)
                        self.assertEqual(area(original),(a+b)*h/2);shift=(a+b+t,h)
                        rotated=[(shift[0]-x,shift[1]-y) for x,y in original]
                        # The two unsplit copies already have exactly the
                        # parallelogram boundary claimed by the general proof.
                        para=[(Q(0),Q(0)),(a+b,Q(0)),(a+b+t,h),(t,h)]
                        self.assertTrue(same_coverage([original,rotated],para))
        self.assertEqual(len(prompts),500);self.assertLess(largest,4096);self.assertGreater(external,100);self.assertLessEqual(max_parts,8)

    def test_genuinely_different_cuts_and_refined_seams_accepted(self):
        for family in M.FAMILIES[M.TOPIC_ID]:
            task=family(2,7);r=task['response'];data=json.loads(task['answer']);piece=data['pieces'][0];points=vertex_list(piece['vertices'])
            # Split a piece by its exact centroid. Arbitrary interior rational
            # cut points are not restricted to the generated sample vertices.
            center=tuple(sum((p[k] for p in points),Q(0))/len(points) for k in range(2))
            split=[dict(piece,vertices=' | '.join(str(x)+';'+str(y) for x,y in (a,b,center))) for a,b in zip(points,points[1:]+points[:1])]
            if len(data['pieces'])-1+len(split)<=8:
                data['pieces']=split+data['pieces'][1:]
                self.assertTrue(M.matches(json.dumps(data),r),family.__name__)
            # Every clockwise reversal describes the same real pieces.
            for piece in data['pieces']:piece['vertices']=' | '.join(str(x)+';'+str(y) for x,y in reversed(vertex_list(piece['vertices'])))
            self.assertTrue(M.matches(json.dumps(data),r),family.__name__)

    def test_equal_totals_do_not_hide_source_or_target_gaps_and_overlaps(self):
        task=M.rectangle_rearrange(2,4);r=task['response'];data=json.loads(task['answer']);source_area=sum(area(vertex_list(p['vertices'])) for p in data['pieces'])
        # Source is covered twice on its left half, not at all on the right;
        # nevertheless the target is perfectly filled and totals are right.
        fake=copy.deepcopy(data);fake['pieces'][1]['vertices']=fake['pieces'][0]['vertices'];fake['pieces'][1]['tx']='0'
        self.assertEqual(sum(area(vertex_list(p['vertices'])) for p in fake['pieces']),source_area)
        self.assertFalse(M.matches(json.dumps(fake),r))
        # The converse: source remains exact, but both images cover the lower
        # target half and leave the upper half empty, with unchanged totals.
        fake=copy.deepcopy(data);fake['pieces'][1]['ty']='0'
        self.assertEqual(sum(area(image(vertex_list(p['vertices']),p)) for p in fake['pieces']),source_area)
        self.assertFalse(M.matches(json.dumps(fake),r))
        for family in (M.triangle,M.trapezoid):
            task=family(2,5);fake=json.loads(task['answer'])
            for piece in fake['pieces']:piece['copy']='0'
            self.assertFalse(M.matches(json.dumps(fake),task['response']),'Both original copies must independently be covered')

    def test_stretch_shear_degenerate_and_false_regions_rejected(self):
        task=M.rectangle_rearrange(2,4);r=task['response'];data=json.loads(task['answer'])
        for coefficients in ({'a':'2','d':'1/2'},{'a':'1','b':'1','d':'1'},{'a':'0','b':'0','c':'0','d':'0'}):
            fake=copy.deepcopy(data);fake['pieces'][0].update(coefficients)
            with self.assertRaises(AnswerError):M.matches(json.dumps(fake),r)
        for vertices in ('0;0 | 1;1 | 0;1 | 1;0','0;0 | 1;0 | 2;0','0;0 | 3;0 | 1;1 | 3;3 | 0;3','0;0 | 1;0 | 1;0 | 0;1'):
            fake=copy.deepcopy(data);fake['pieces'][0]['vertices']=vertices
            with self.assertRaises(AnswerError):M.matches(json.dumps(fake),r)
        fake=copy.deepcopy(data);fake['pieces'][0]['tx']='1000';self.assertFalse(M.matches(json.dumps(fake),r))

    def test_general_height_units_axioms_and_all_proof_fields_are_required(self):
        for family in M.FAMILIES[M.TOPIC_ID]:
            task=family(3,7);r=task['response'];data=json.loads(task['answer'])
            for f in r['proofFields']:
                key=f['key'];wrong=copy.deepcopy(data)
                wrong['proof'][key]=next(o['value'] for o in f['options'] if o['value']!=data['proof'][key]) if f['kind']=='choice' else str(Q(data['proof'][key])+1) if f['kind']=='number' else '('+data['proof'][key]+')+1'
                self.assertFalse(M.matches(json.dumps(wrong),r),(family.__name__,key))
                missing=copy.deepcopy(data);missing['proof'].pop(key)
                with self.assertRaises(AnswerError):M.matches(json.dumps(missing),r)
            if family in (M.triangle,M.trapezoid):
                # Numerically correct area is not a universal derivation.
                wrong=copy.deepcopy(data);wrong['proof']['area']=str(area([tuple(map(Q,p)) for p in r['source']]))
                self.assertFalse(M.matches(json.dumps(wrong),r))
                for value in ('h*t/t','h^0','sqrt(a^2+h^2)','(a+h)^4'):
                    wrong=copy.deepcopy(data);wrong['proof']['height']=value
                    with self.assertRaises(AnswerError):M.matches(json.dumps(wrong),r)

    def test_exact_orthogonal_rotation_and_boundaries(self):
        # The core is not restricted to quarter turns: 3-4-5 rational
        # rotations preserve all pair distances for an actual polygon.
        points=[(Q(0),Q(0)),(Q(2),Q(0)),(Q(0),Q(3))]
        encoded={'a':Q(3,5),'b':Q(-4,5),'c':Q(4,5),'d':Q(3,5),'tx':Q(7,3),'ty':Q(-2,7)}
        transformed=[M.transform(p,encoded) for p in points]
        self.assertEqual(area(points),area(transformed))
        # Boundaries may touch and share full or partially refined seams;
        # positive-area overlaps, a mere point or a line are distinguished.
        a=[(Q(0),Q(0)),(Q(2),Q(0)),(Q(2),Q(2)),(Q(0),Q(2))]
        adjacent=[(Q(2),Q(0)),(Q(4),Q(0)),(Q(4),Q(2)),(Q(2),Q(2))]
        overlap=[(Q(1),Q(0)),(Q(3),Q(0)),(Q(3),Q(2)),(Q(1),Q(2))]
        self.assertEqual(M.area(M.intersection(a,adjacent)),0);self.assertEqual(M.area(M.intersection(a,overlap)),2)

    def test_input_bounds_duplicate_json_and_no_silent_schema_changes(self):
        task=M.triangle(2,4);r=task['response'];data=json.loads(task['answer'])
        for raw in ('null','[]','{}',' '*8193,'{"pieces":[],"pieces":[]}',json.dumps(dict(data,extra='0'))):
            with self.assertRaises(AnswerError):M.matches(raw,r)
        for field,value in (('a',{}),('copy',True),('copy','2'),('vertices','x;1 | 1;0 | 0;1'),('vertices','1/0;0 | 1;0 | 0;1'),('tx','10001')):
            fake=copy.deepcopy(data);fake['pieces'][0][field]=value
            with self.assertRaises(AnswerError):M.matches(json.dumps(fake),r)
        for pieces in ([],data['pieces']*9):
            fake=dict(data,pieces=pieces)
            with self.assertRaises(AnswerError):M.matches(json.dumps(fake),r)
        broken=copy.deepcopy(r);broken['sourceCopies']=1
        with self.assertRaises(AnswerError):M.matches(task['answer'],broken)
        broken=copy.deepcopy(r);broken['sourceCopies']=True
        with self.assertRaises(AnswerError):M.matches(task['answer'],broken)
        self.assertFalse(M.matches(None,r));self.assertEqual(M.describe('bad',r),'—');self.assertIn('собственных частей',M.describe(task['answer'],r))


if __name__=='__main__':unittest.main()
