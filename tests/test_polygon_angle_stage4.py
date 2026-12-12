"""Independent boundary chains, full reflex angles and symbolic elimination."""
import ast
import copy
import json
import math
import unittest
from collections import Counter
from fractions import Fraction as Q

from backend import polygon_angle_stage4 as bank
from backend.grading import AnswerError


def sub(a,b):return tuple(x-y for x,y in zip(a,b))
def dot(a,b):return sum(x*y for x,y in zip(a,b))
def cross(a,b):return a[0]*b[1]-a[1]*b[0]
def area2(points):return sum(cross(a,b) for a,b in zip(points,points[1:]+points[:1]))
def angle(a,o,b):
    u,v=sub(a,o),sub(b,o)
    return math.degrees(math.atan2(abs(cross(u,v)),dot(u,v)))


def poly(raw):
    def add(a,b):
        out=dict(a)
        for key,c in b.items():out[key]=out.get(key,Q(0))+c
        return {key:c for key,c in out.items() if c}
    def mul(a,b):
        out={}
        for m,c in a.items():
            for n,d in b.items():
                key=tuple(sorted(m+n));out[key]=out.get(key,Q(0))+c*d
        return {key:c for key,c in out.items() if c}
    def visit(node):
        if isinstance(node,ast.Constant) and type(node.value) is int:return {():Q(node.value)} if node.value else {}
        if isinstance(node,ast.Name) and node.id in ('n','t','d','s'):return {(node.id,):Q(1)}
        if isinstance(node,ast.UnaryOp):
            sign=-1 if isinstance(node.op,ast.USub) else 1
            return {key:c*sign for key,c in visit(node.operand).items()}
        if isinstance(node,ast.BinOp):
            a,b=visit(node.left),visit(node.right)
            if isinstance(node.op,ast.Add):return add(a,b)
            if isinstance(node.op,ast.Sub):return add(a,{key:-c for key,c in b.items()})
            if isinstance(node.op,ast.Mult):return mul(a,b)
            if isinstance(node.op,ast.Div):
                assert set(b)=={()} and b[()];return {key:c/b[()] for key,c in a.items()}
        raise AssertionError(ast.dump(node))
    return visit(ast.parse(raw.replace('−','-'),mode='eval').body)


class PolygonAngleTests(unittest.TestCase):
    def reject(self, value, response):
        try:
            accepted=bank.matches(json.dumps(value),response)
        except AnswerError:
            return
        self.assertFalse(accepted)

    def oracle(self,task):
        points=[tuple(map(Q,row)) for row in task['response']['source']]
        value=json.loads(task['answer']);n=len(points);orientation=1 if area2(points)>0 else -1
        pieces=[tuple(int(k)-1 for k in row.split(',')) for row in value['triangles'].split(';')]
        edges=Counter();chain=Counter();triangle_angles=[0.0]*n
        def append_edge(target,u,v):
            direction=sub(points[v],points[u]);den=dot(direction,direction)
            on=[(dot(sub(p,points[u]),direction)/den,k) for k,p in enumerate(points) if cross(sub(p,points[u]),direction)==0 and 0<=dot(sub(p,points[u]),direction)<=den]
            on.sort()
            for (_,a),(_,b) in zip(on,on[1:]):target[min(a,b),max(a,b)]+=1 if a<b else -1
        for triangle in pieces:
            self.assertEqual(len(set(triangle)),3)
            self.assertTrue(all(0<=k<n for k in triangle))
            u,v,w=triangle;det=cross(sub(points[v],points[u]),sub(points[w],points[u]));self.assertNotEqual(det,0)
            ccw=triangle if det>0 else (u,w,v)
            for k in range(3):
                a,b=ccw[k],ccw[(k+1)%3];edges[min(a,b),max(a,b)]+=1;append_edge(chain,a,b)
                triangle_angles[triangle[k]]+=angle(points[triangle[(k+1)%3]],points[triangle[k]],points[triangle[(k+2)%3]])
        outer=Counter();ring=list(range(n)) if orientation>0 else list(reversed(range(n)))
        for u,v in zip(ring,ring[1:]+ring[:1]):append_edge(outer,u,v)
        # Exact oriented atomic boundary equality proves indicator coverage
        # once everywhere, including nonconvex bays; positive triangles cannot
        # hide a hole with an equal-area overlap under this chain identity.
        self.assertEqual({edge:c for edge,c in chain.items() if c},{edge:c for edge,c in outer.items() if c})
        boundary={tuple(sorted((k,(k+1)%n))) for k in range(n)}
        self.assertEqual({edge for edge,count in edges.items() if count==1},boundary)
        self.assertTrue(all(count==(1 if edge in boundary else 2) for edge,count in edges.items()))
        d=len(set(edges)-boundary);t=len(pieces)
        self.assertEqual(3*t,n+2*d);self.assertEqual(t-d,1)
        turns=[];external=[];interior=[]
        for k,current in enumerate(points):
            incoming,outgoing=sub(current,points[k-1]),sub(points[(k+1)%n],current)
            determinant=cross(incoming,outgoing);turns.append('+' if determinant>0 else '-' if determinant<0 else '0')
            turn=math.degrees(math.atan2(determinant,dot(incoming,outgoing)));external.append(turn)
            full=180-orientation*turn;interior.append(full)
            self.assertAlmostEqual(triangle_angles[k],full,places=8)
        self.assertEqual(value['turns'].split(';'),turns)
        self.assertAlmostEqual(sum(external),orientation*360,places=8)
        self.assertAlmostEqual(sum(interior),(n-2)*180,places=8)
        proof=value['proof']
        self.assertEqual(poly(proof['edges']),poly('3*t-n-2*d'))
        self.assertEqual(poly(proof['euler']),poly('t-d-1'))
        self.assertEqual(poly(proof['angles']),poly('s-180*t'))
        # Independently combine the supplied identities, never assume t=n-2.
        def combine(a,wa,b,wb):
            wa=poly(wa);wb=poly(wb);self.assertEqual(set(wa),{()});self.assertEqual(set(wb),{()})
            out={}
            for p,weight in ((poly(a),wa[()]),(poly(b),wb[()])):
                for key,c in p.items():out[key]=out.get(key,Q(0))+c*weight
            return {key:c for key,c in out.items() if c}
        self.assertEqual(combine(proof['edges'],proof['edgeWeight'],proof['euler'],proof['eulerWeight']),poly(proof['pieces']))
        self.assertEqual(combine(proof['pieces'],proof['pieceWeight'],proof['angles'],proof['angleWeight']),poly(proof['interior']))
        self.assertEqual(poly(proof['interior']),poly('s-180*n+360'))
        self.assertEqual(poly(proof['exterior']),{():Q(orientation*360)})
        return interior,orientation

    def test_all_400_triangulations_full_reflex_angles_and_general_elimination(self):
        prompts=set();directions=set();reflex=0;counts=set()
        for family in bank.FAMILIES[bank.TOPIC_ID]:
            for i in range(10):
                for j in range(10):
                    task=family(i,j);angles,orientation=self.oracle(task)
                    self.assertTrue(bank.matches(task['answer'],task['response'],'not the rubric'))
                    prompts.add(task['ru']);directions.add(orientation);reflex+=sum(a>180 for a in angles);counts.add(len(angles))
                    self.assertLessEqual(len(task['answer']),8192)
                    self.assertGreaterEqual(len(task['hints']),2);self.assertGreaterEqual(len(task['solution']),3)
        self.assertEqual(len(prompts),400);self.assertEqual(directions,{-1,1});self.assertGreater(reflex,0);self.assertEqual(counts,{3,5,6,8})
        for key in ('theory','examples','mistakes','checks'):self.assertGreaterEqual(len(bank.BODY[key]),2)
        self.assertEqual(bank.GOAL_EVIDENCE[0]['code'],'8.1.1.2');self.assertEqual(bank.GOAL_EVIDENCE[0]['status'],'F')

    def test_other_valid_triangulations_row_order_vertex_order_and_equivalent_polynomials(self):
        task=bank.convex_polygon(2,4);value=json.loads(task['answer']);n=len(task['response']['source'])
        # A different fan from every boundary vertex, with arbitrary triangle
        # row orientation/order, is a real alternative to the sample ear cuts.
        for apex in range(n):
            ring=[(apex+k)%n+1 for k in range(n)]
            triangles=[(ring[0],ring[k],ring[k+1]) for k in range(1,n-1)]
            value['triangles']='; '.join(','.join(map(str,t[::-1])) for t in reversed(triangles))
            self.assertTrue(bank.matches(json.dumps(value),task['response']))
        for family in bank.FAMILIES[bank.TOPIC_ID]:
            task=family(1,3);value=json.loads(task['answer'])
            for key,text in value['proof'].items():
                if key!='basis':value['proof'][key]='('+text+')+n-n'
            self.assertTrue(bank.matches(json.dumps(value),task['response']))

    def test_incomplete_overlapping_outside_and_fake_equal_area_decompositions_rejected(self):
        task=bank.concave_notch(0,0);value=json.loads(task['answer']);rows=value['triangles'].split(';')
        points=[tuple(map(Q,row)) for row in task['response']['source']]
        def triangle_area2(row):
            a,b,c=(points[int(k)-1] for k in row.split(','))
            return abs(cross(sub(b,a),sub(c,a)))
        original_area=sum(map(triangle_area2,rows));rows[4]=rows[0]
        self.assertEqual(sum(map(triangle_area2,rows)),original_area,'The overlap and missing triangle have exactly equal area')
        value['triangles']=';'.join(rows);self.reject(value,task['response'])
        for family in bank.FAMILIES[bank.TOPIC_ID]:
            task=family(2,2);value=json.loads(task['answer']);rows=value['triangles'].split(';')
            bad=copy.deepcopy(value);bad['triangles']=';'.join(rows+rows[:1]);self.reject(bad,task['response'])
            bad=copy.deepcopy(value);bad['triangles']=';'.join(rows[:-1]);self.reject(bad,task['response'])
            for text in ('1,1,2','0,1,2','1,2,99','-1,2,3','1,2','1,2,3,4','1,x,2'):
                bad=copy.deepcopy(value);bad['triangles']=text;self.reject(bad,task['response'])
        for family in (bank.concave_arrow,bank.concave_notch):
            task=family(0,0);n=len(task['response']['source']);value=json.loads(task['answer'])
            invalid_found=False
            for apex in range(n):
                ring=[(apex+k)%n+1 for k in range(n)]
                value['triangles']=';'.join(f'{ring[0]},{ring[k]},{ring[k+1]}' for k in range(1,n-1))
                try:accepted=bank.matches(json.dumps(value),task['response'])
                except AnswerError:accepted=False
                invalid_found|=not accepted
            self.assertTrue(invalid_found,'Not every fan is valid in a nonconvex polygon')

    def test_consistent_scaled_premises_pieces_and_conclusion_and_inconsistent_scales(self):
        for family in bank.FAMILIES[bank.TOPIC_ID]:
            task=family(4,5);original=json.loads(task['answer'])
            for updates in (
                dict(edgeWeight='2',eulerWeight='-4',pieces='2*t-2*n+4',pieceWeight='90'),
                dict(edges='2*(3*t-n-2*d)',euler='-3*(t-d-1)',edgeWeight='3',eulerWeight='4',pieces='6*(t-n+2)',angles='-2*(s-180*t)',pieceWeight='-60',angleWeight='1',interior='-2*(s-180*n+360)'),
            ):
                value=copy.deepcopy(original);value['proof'].update(updates)
                self.assertTrue(bank.matches(json.dumps(value),task['response']))
                for key in ('edgeWeight','eulerWeight','pieceWeight','angleWeight'):
                    bad=copy.deepcopy(value);bad['proof'][key]='('+bad['proof'][key]+')+1';self.reject(bad,task['response'])
            for key in ('edges','euler','pieces','angles','interior'):
                bad=copy.deepcopy(original);bad['proof'][key]='0';self.reject(bad,task['response'])

    def test_each_turn_and_global_direction_reflex_replacement_and_bad_algebra_rejected(self):
        for family in bank.FAMILIES[bank.TOPIC_ID]:
            task=family(0,1);original=json.loads(task['answer'])
            for k,sign in enumerate(original['turns'].split(';')):
                bad=copy.deepcopy(original);turns=bad['turns'].split(';');turns[k]='-' if sign=='+' else '+';bad['turns']=';'.join(turns);self.reject(bad,task['response'])
            for key,text in (('edges','3*t-n-d'),('euler','t-d'),('pieces','t-n'),('angles','s-180*n'),('interior','s-180*n-360'),('interior','s-180*6+360'),('exterior','360'),('edgeWeight','0'),('eulerWeight','0'),('pieceWeight','-180'),('angleWeight','0'),('basis','convex_only'),('basis','sum_only')):
                bad=copy.deepcopy(original);bad['proof'][key]=text;self.reject(bad,task['response'])
            bad=copy.deepcopy(original);del bad['proof']['euler'];self.reject(bad,task['response'])

    def test_source_schema_bounds_and_damaged_serialization(self):
        task=bank.concave_notch(5,6);value=json.loads(task['answer'])
        for raw in ('{}','[]','null','x'*8193,'{"triangles":"1,2,3","triangles":"1,2,3","turns":"+","proof":{}}'):
            with self.assertRaises(AnswerError):bank.matches(raw,task['response'])
        for change in ('source','given','fields'):
            response=copy.deepcopy(task['response'])
            if change=='source':response['source'][0][0]='100'
            elif change=='given':response['given']['shape']=True
            else:response['fields'][0]['variables']=['n']
            with self.assertRaises(AnswerError):bank.matches(task['answer'],response)
        for key,text in (('turns','+'),('turns','x;'*8),('triangles','1,2,3;'*33)):
            bad=copy.deepcopy(value);bad[key]=text;self.reject(bad,task['response'])
        self.assertFalse(bank.matches(None,task['response']));self.assertEqual(bank.describe('bad',task['response']),'—')


if __name__=='__main__':unittest.main()
