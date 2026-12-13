import copy
import itertools
import json
import unittest
from fractions import Fraction as Q

from backend import polygon_draw_stage4 as M
from backend.grading import AnswerError


def det(a,b):return a[0]*b[1]-a[1]*b[0]
def sub(a,b):return (a[0]-b[0],a[1]-b[1])
def area2(points):return abs(sum(det(points[i],points[(i+1)%len(points)]) for i in range(len(points))))
def hull(points):
    chain=sorted(points)
    def half(values):
        result=[]
        for point in values:
            while len(result)>1 and det(sub(result[-1],result[-2]),sub(point,result[-1]))<=0:result.pop()
            result.append(point)
        return result
    return half(chain)[:-1]+half(chain[::-1])[:-1]
def proper_intersections(points):
    n=len(points);count=0
    for i,j in itertools.combinations(range(n),2):
        if abs(i-j) in (1,n-1):continue
        a,b,c,d=points[i],points[(i+1)%n],points[j],points[(j+1)%n];u=sub(b,a);v=sub(d,c);den=det(u,v)
        if den:
            t=det(sub(c,a),v)/den;s=det(sub(c,a),u)/den
            count+=0<t<1 and 0<s<1
    return count


class PolygonDrawTests(unittest.TestCase):
    def test_three_hundred_by_line_intersections_and_convex_hull(self):
        prompts=set();kinds=set();counts=set()
        for family in M.FAMILIES[M.TOPIC_ID]:
            for i in range(10):
                for j in range(10):
                    task=family(i,j);r=task['response'];answer=json.loads(task['answer']);n=r['n'];points=[(Q(row['x']),Q(row['y'])) for row in answer['vertices']]
                    self.assertEqual(task,family(i,j));self.assertNotIn(task['ru'],prompts);prompts.add(task['ru']);self.assertTrue(M.matches(task['answer'],r));self.assertLess(len(task['answer']),512)
                    self.assertNotIn('answer',json.dumps(r));self.assertGreaterEqual(len(task['solution']),4);counts.add(n)
                    crossed=proper_intersections(points)>0
                    kind='crossed' if crossed else 'convex' if area2(points)==area2(hull(points)) else 'concave';kinds.add(kind);self.assertEqual(kind,r['requested'])
                    names='ABCDEFG'[:n];side_pairs={''.join(sorted((names[k],names[(k+1)%n]))) for k in range(n)};all_pairs={a+b for a,b in itertools.combinations(names,2)}
                    self.assertEqual(set(answer['sides']),side_pairs);self.assertEqual(set(answer['diagonals']),set() if crossed else all_pairs-side_pairs)
                    if not crossed:self.assertEqual(len(answer['diagonals']),n*(n-3)//2)
                    self.assertEqual(answer['isPolygon'],'no' if crossed else 'yes');self.assertEqual(answer['convexity'],'not_polygon' if crossed else kind)
        self.assertEqual(len(prompts),300);self.assertEqual(kinds,{'convex','concave','crossed'});self.assertEqual(counts,{4,5,6,7})

    def test_any_valid_different_contour_and_either_orientation(self):
        for family in M.FAMILIES[M.TOPIC_ID]:
            for i in range(10):
                task=family(i,3);r=task['response'];answer=json.loads(task['answer']);anchor=tuple(Q(v) for v in r['anchor'])
                # Shrink and reflect the whole authored shape about the fixed A.
                for row in answer['vertices']:
                    x,y=Q(row['x']),Q(row['y']);row['x']=str(anchor[0]-(x-anchor[0])/3);row['y']=str(anchor[1]+(y-anchor[1])/3)
                self.assertNotEqual(json.dumps(answer),task['answer']);self.assertTrue(M.matches(json.dumps(answer),r))
                answer['vertices']=[answer['vertices'][0]]+answer['vertices'][:0:-1]
                self.assertTrue(M.matches(json.dumps(answer),r),'Reversing traversal changes names on geometric points but preserves every requested property')
                answer['sides']=[pair[::-1] for pair in reversed(answer['sides'])];answer['diagonals']=[pair[::-1] for pair in reversed(answer['diagonals'])]
                self.assertTrue(M.matches(json.dumps(answer),r),'Unordered pairs are accepted in either letter order')

    def test_crossed_zero_signed_area_is_not_treated_as_empty(self):
        response={'kind':'polygon_draw','n':4,'anchor':['0','0'],'requested':'crossed'}
        answer={'vertices':[{'x':str(x),'y':str(y)} for x,y in ((0,0),(4,3),(4,0),(0,3))],'isPolygon':'no','convexity':'not_polygon','sides':['AB','BC','CD','AD'],'diagonals':[]}
        self.assertTrue(M.matches(json.dumps(answer),response));answer['isPolygon']='yes';self.assertFalse(M.matches(json.dumps(answer),response))

    def test_touches_overlaps_collinearity_and_repeated_vertices_rejected(self):
        cases=[((0,0),(4,0),(0,0),(0,4)),((0,0),(2,0),(4,0),(0,4)),((0,0),(4,0),(4,4),(2,0),(0,4)),((0,0),(4,0),(4,4),(1,0),(3,0),(0,4))]
        for points in cases:
            n=len(points);response={'kind':'polygon_draw','n':n,'anchor':['0','0'],'requested':'crossed'}
            answer={'vertices':[{'x':str(x),'y':str(y)} for x,y in points],'isPolygon':'no','convexity':'not_polygon','sides':list(M.side_codes(n)),'diagonals':[]}
            self.assertFalse(M.matches(json.dumps(answer),response))

    def test_all_pairs_and_anchor_are_required(self):
        task=M.convex(2,3);r=task['response'];answer=json.loads(task['answer'])
        for key in ('sides','diagonals'):
            wrong=copy.deepcopy(answer);wrong[key].pop();self.assertFalse(M.matches(json.dumps(wrong),r))
        wrong=copy.deepcopy(answer);wrong['vertices'][0]['x']=str(Q(wrong['vertices'][0]['x'])+1);self.assertFalse(M.matches(json.dumps(wrong),r))
        wrong=copy.deepcopy(answer);wrong['vertices'][1]['x']='1000';self.assertFalse(M.matches(json.dumps(wrong),r))
        wrong=copy.deepcopy(answer);wrong['diagonals'].append(answer['sides'][0]);self.assertFalse(M.matches(json.dumps(wrong),r))
        wrong=copy.deepcopy(answer);wrong['convexity']='concave';self.assertFalse(M.matches(json.dumps(wrong),r))

    def test_bounded_strict_schema(self):
        task=M.convex(0,0);r=task['response'];answer=json.loads(task['answer']);bad=['{}','[]','null','x'*4097,json.dumps(dict(answer,extra='1')),'{"vertices":[],"vertices":[]}']
        for value in ('nan','1e100',True,None,[],{}):
            wrong=copy.deepcopy(answer);wrong['vertices'][0]['x']=value;bad.append(json.dumps(wrong))
        wrong=copy.deepcopy(answer);wrong['sides']+=wrong['sides'][:1];bad.append(json.dumps(wrong))
        wrong=copy.deepcopy(answer);wrong['diagonals']=['AA'];bad.append(json.dumps(wrong))
        for raw in bad:
            with self.assertRaises(AnswerError):M.matches(raw,r)
        self.assertFalse(M.matches(None,r));self.assertEqual(M.describe('bad',r),'—');self.assertIn('стороны/звенья',M.describe(task['answer'],r))


if __name__=='__main__':unittest.main()
