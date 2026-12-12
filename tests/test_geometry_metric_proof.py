import ast
import copy
import json
import math
import re
import unittest

from backend import geometry_metric_curriculum as M, geometry_metric_proof as K, geometry_proof as B
from backend.grading import AnswerError


def value(raw,points):
    """Independent source interpreter; no production polynomial normalization."""
    def visit(node):
        if isinstance(node,ast.Constant) and type(node.value) in (int,float):return node.value
        if isinstance(node,ast.UnaryOp):
            v=visit(node.operand)
            if isinstance(node.op,ast.USub):return -v
            if isinstance(node.op,ast.UAdd):return v
        if isinstance(node,ast.BinOp):
            left,right=visit(node.left),visit(node.right)
            if isinstance(node.op,ast.Add):return left+right
            if isinstance(node.op,ast.Sub):return left-right
            if isinstance(node.op,ast.Mult):return left*right
            if isinstance(node.op,ast.Div):return left/right
            if isinstance(node.op,ast.Pow):return left**right
        if isinstance(node,ast.Call) and isinstance(node.func,ast.Name):
            name=node.func.id
            if name=='sqrt':return math.sqrt(visit(node.args[0]))
            p=[points[n.id] for n in node.args]
            if name=='len':return math.dist(*p)
            u,v=[p[0][k]-p[1][k] for k in range(2)],[p[2][k]-p[1][k] for k in range(2)]
            cosine=sum(u[k]*v[k] for k in range(2))/math.hypot(*u)/math.hypot(*v)
            theta=math.acos(max(-1,min(1,cosine)))
            return {'ang':lambda:math.degrees(theta),'sin':lambda:math.sin(theta),'cos':lambda:math.cos(theta),'tg':lambda:math.tan(theta),'ctg':lambda:1/math.tan(theta)}[name]()
        raise AssertionError(ast.dump(node))
    return visit(ast.parse(raw.replace('^','**'),mode='eval').body)


def geometric_claim(case,claim,points):
    relation=re.search('[=>]',claim)
    if relation:
        left,right=value(claim[:relation.start()],points),value(claim[relation.end():],points)
        if relation[0]=='=':case.assertLessEqual(abs(left-right),2e-8*max(1,abs(left),abs(right)),claim)
        else:case.assertGreater(left,right,claim)
        return
    kind,args=claim[:-1].split('(');names=args.split(',');p=[points[n] for n in names]
    def cross(a,b,c):return (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
    if kind in ('triangle','right_triangle','altitude','eq_altitude','equilateral'):
        case.assertGreater(abs(cross(*p[:3])),1e-8,claim)
    if kind=='right_triangle':case.assertAlmostEqual(sum((p[0][k]-p[2][k])*(p[1][k]-p[2][k]) for k in range(2)),0,places=7)
    if kind in ('altitude','eq_altitude'):
        case.assertAlmostEqual(cross(p[0],p[1],p[3]),0,places=7)
        case.assertAlmostEqual(sum((p[1][k]-p[0][k])*(p[2][k]-p[3][k]) for k in range(2)),0,places=7)
        case.assertLess(math.dist(p[0],p[3]),math.dist(p[0],p[1]));case.assertLess(math.dist(p[1],p[3]),math.dist(p[0],p[1]))
    if kind=='eq_altitude':case.assertAlmostEqual(math.dist(p[0],p[3]),math.dist(p[1],p[3]),places=7)
    if kind=='equilateral':
        lengths=[math.dist(p[k],p[(k+1)%3]) for k in range(3)]
        for length in lengths:case.assertAlmostEqual(length,lengths[0],places=7)
    if kind=='similar':
        ratios=[math.dist(p[i],p[j])/math.dist(p[i+3],p[j+3]) for i,j in ((0,1),(0,2),(1,2))]
        for ratio in ratios:case.assertAlmostEqual(ratio,ratios[0],places=7)


class MetricProof(unittest.TestCase):
    def test_1100_exact_certificates_and_independent_geometry(self):
        prompts=set();max_steps=0
        for family in M.FAMILIES[M.TOPIC_ID]:
            for i in range(10):
                for j in range(10):
                    question=family(i,j);r=question['response'];proof=json.loads(question['answer'])
                    self.assertTrue(K.matches(question['answer'],r),family.__name__)
                    self.assertTrue(B.matches(question['answer'],r),family.__name__)
                    self.assertLessEqual(len(question['answer']),8192)
                    max_steps=max(max_steps,len(proof['steps']))
                    self.assertNotIn(question['ru'],prompts);prompts.add(question['ru'])
                    self.assertNotIn('metric_projection',r['allowedRules'])
                    if family==M.pythagoras:self.assertNotIn('pythagoras',r['allowedRules'])
                    points=copy.deepcopy(r['geometryDiagram']['points'])
                    # Independent perpendicular projection, not kernel output.
                    a,b,c=list(points)
                    for h in r['freshPoints']:
                        u=[points[b][k]-points[a][k] for k in range(2)]
                        ratio=sum((points[c][k]-points[a][k])*u[k] for k in range(2))/sum(t*t for t in u)
                        points[h]=[points[a][k]+ratio*u[k] for k in range(2)]
                    for claim in [g['fact'] for g in r['givens']]+[s['claim'] for s in proof['steps']]:geometric_claim(self,claim,points)
        self.assertEqual(len(prompts),1100);self.assertLessEqual(max_steps,32)

    def test_proofs_hold_for_other_shapes_and_scales_than_display(self):
        for family in M.FAMILIES[M.TOPIC_ID]:
            q=family(3,7);r=q['response'];names=list(r['geometryDiagram']['points']);a,b,c=names
            for t,scale in ((0.37,2.3),(2.8,7.1),(1.3,0.7)):
                if family in (M.special30,M.special60):points={a:[-scale,2],b:[scale,2],c:[0,2+scale*math.sqrt(3)]}
                else:
                    if family==M.special45:t=1
                    points={a:[0,0],b:[2*scale,0],c:[2*scale/(1+t*t),2*scale*t/(1+t*t)]}
                for h in r['freshPoints']:points[h]=[points[c][0],points[a][1]]
                for claim in [g['fact'] for g in r['givens']]+[s['claim'] for s in json.loads(q['answer'])['steps']]:geometric_claim(self,claim,points)

    def test_every_used_dependency_and_all_goals_are_required(self):
        for family in M.FAMILIES[M.TOPIC_ID]:
            q=family(2,3);r=q['response'];proof=json.loads(q['answer'])
            for index,step in enumerate(proof['steps']):
                if not step['refs']:continue
                bad=copy.deepcopy(proof);bad['steps'][index]['refs']=step['refs'][:-1]
                try:accepted=K.matches(json.dumps(bad),r)
                except AnswerError:accepted=False
                self.assertFalse(accepted,(family.__name__,index))
            if len(proof['final'])>1:
                proof['final']=proof['final'][:-1];self.assertFalse(K.matches(json.dumps(proof),r))

    def test_polynomial_parser_exact_radical_equivalence_and_rejects_hidden_division(self):
        r=M.special30(0,0)['response']
        self.assertEqual(K.parse('sqrt(3)*tg(A0,C0,H0)=1',r),K.parse('tg(A0,C0,H0)=sqrt(3)/3',r))
        self.assertEqual(K.parse('len(A0,C0)^2=2*len(A0,H0)^2',r),K.parse('len(A0,C0)*len(A0,C0)-2*len(H0,A0)*len(H0,A0)=0',r))
        for raw in ['len(A0,C0)/len(A0,H0)=1','len(A0,C0)^-1=1','len(A0,C0)^7=1','len(A0,C0)=__import__(1)','len(A0,A0)=0','sin(A0,C0,Z0)=1','len(A0,C0)=1=2']:
            with self.assertRaises(AnswerError,msg=raw):K.parse(raw,r)
        # The claimed strict inequality cannot reverse via a negative factor.
        self.assertNotEqual(K.parse('len(A0,C0)>0',r),K.parse('-len(A0,C0)>0',r))

    def test_shortcuts_forged_positivity_wrong_roots_and_future_references_rejected(self):
        q=M.identity(1,2);r=q['response'];proof=json.loads(q['answer'])
        bad=copy.deepcopy(proof);bad['steps'][3]['weights']=['1','1','1']
        with self.assertRaises(AnswerError):K.matches(json.dumps(bad),r)
        bad=copy.deepcopy(proof);bad['steps'][-1]['refs']=[bad['steps'][-1]['refs'][0]]
        with self.assertRaises(AnswerError):K.matches(json.dumps(bad),r)
        bad=copy.deepcopy(proof);bad['steps'][0]['refs']=['s2']
        with self.assertRaises(AnswerError):K.matches(json.dumps(bad),r)
        q=M.special30(1,2);r=q['response'];proof=json.loads(q['answer'])
        root=next(k for k,s in enumerate(proof['steps']) if s['rule']=='positive_square_root')
        bad=copy.deepcopy(proof);bad['steps'][root]['claim']=bad['steps'][root]['claim'].replace('=sqrt','= -sqrt')
        with self.assertRaises(AnswerError):K.matches(json.dumps(bad),r)
        bad=copy.deepcopy(proof);bad['steps'][root]['refs']=bad['steps'][root]['refs'][:1]
        with self.assertRaises(AnswerError):K.matches(json.dumps(bad),r)
        q=M.pythagoras(1,2);proof=json.loads(q['answer']);proof['steps']=[{'rule':'pythagoras','refs':['g1'],'claim':q['response']['goals'][0]}];proof['final']=['s1']
        with self.assertRaises(AnswerError):K.matches(json.dumps(proof),q['response'])


if __name__=='__main__':unittest.main()
