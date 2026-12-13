import copy
import json
import math
import unittest
from fractions import Fraction as Q

from backend import center_concurrency_stage4 as M
from backend.grading import AnswerError


def evaluate(raw,env):
    """Independent AST arithmetic; never calls production polynomial parser."""
    import ast
    def visit(node):
        if isinstance(node,ast.Constant) and type(node.value) is int:return Q(node.value)
        if isinstance(node,ast.Name):return env[node.id]
        if isinstance(node,ast.UnaryOp):
            if isinstance(node.op,ast.USub):return -visit(node.operand)
            if isinstance(node.op,ast.UAdd):return visit(node.operand)
        if isinstance(node,ast.BinOp):
            a,b=visit(node.left),visit(node.right)
            if isinstance(node.op,ast.Add):return a+b
            if isinstance(node.op,ast.Sub):return a-b
            if isinstance(node.op,ast.Mult):return a*b
            if isinstance(node.op,ast.Div):return a/b
            if isinstance(node.op,ast.Pow):return a**int(b)
        raise AssertionError(ast.dump(node))
    return visit(ast.parse(raw.replace('^','**'),mode='eval').body)


class CenterConcurrency(unittest.TestCase):
    def test_500_universal_certificates_and_independent_source_oracles(self):
        prompts=set()
        for family in M.FAMILIES[M.TOPIC_ID]:
            for i in range(10):
                for j in range(10):
                    question=family(i,j);r=question['response'];raw=json.loads(question['answer']);p,q=i+1,j+1
                    self.assertTrue(M.matches(question['answer'],r));self.assertNotIn(question['ru'],prompts);prompts.add(question['ru'])
                    self.assertLessEqual(len(r['fields']),12);self.assertLessEqual(len(question['answer']),4096)
                    self.assertLessEqual(max(map(len,raw.values())),160)
                    # General certificate interpreted on acute, obtuse on either
                    # side, and right configurations; these values are not the
                    # displayed generator coefficients.
                    for c,u,v in [(Q(3),Q(1),Q(2)),(Q(2),Q(-5,2),Q(1,3)),(Q(2),Q(7),Q(3,2)),(Q(3),Q(0),Q(2))]:
                        B=p*c;U=q*u;V=q*v
                        a=math.hypot(float(U-B),float(V));b=math.hypot(float(U),float(V))
                        env={'a':a,'b':b,'c':c,'u':u,'v':v}
                        values={f['key']:evaluate(raw[f['key']],env) for f in r['fields'] if f['kind']=='expression'}
                        if family==M.medians:
                            G=(values['gx'],values['gy']);self.assertEqual(values['ratio'],Q(2,3));self.assertGreater(values['det'],0)
                            for vertex,mid in [((0,0),(values['mx'],values['my'])),((B,0),(values['nx'],values['ny'])),((U,V),(values['px'],values['py']))]:
                                for k in range(2):self.assertEqual(G[k]-vertex[k],Q(2,3)*(mid[k]-vertex[k]))
                        else:
                            den=values['den'];x=values['xnum']/den;y=values['ynum']/den
                            self.assertGreater(den,0)
                            if family==M.perpendicular_bisectors:
                                distances=[math.hypot(float(x-X),float(y-Y)) for X,Y in ((0,0),(B,0),(U,V))]
                                for d in distances:self.assertAlmostEqual(d,distances[0],places=8)
                                self.assertEqual(values['diffAB'],0);self.assertEqual(values['diffAC'],0)
                            elif family==M.altitudes:
                                for normal,vertex in [((U-B,V),(0,0)),((U,V),(B,0)),((B,0),(U,V))]:self.assertEqual(normal[0]*(x-vertex[0])+normal[1]*(y-vertex[1]),0)
                                self.assertNotEqual(values['det'],0)
                            else:
                                dAB=float(y);dCA=float((V*x-U*y)/b)
                                self.assertGreater(dAB,0);self.assertAlmostEqual(dAB,dCA,places=8)
                                if family==M.angle_bisectors:
                                    dBC=float(((U-B)*(y)-V*(x-B))/a);self.assertAlmostEqual(dAB,dBC,places=8);self.assertGreater(dBC,0)
                                    self.assertAlmostEqual(dAB,float(values['common']/den),places=8)
                                else:
                                    self.assertAlmostEqual(math.dist((float(B),0),(float(x),float(y)))/math.dist((float(U),float(V)),(float(x),float(y))),float(B)/b,places=8)
                                    self.assertAlmostEqual(float(values['bdnum']/den),math.dist((float(B),0),(float(x),float(y))),places=8)
                                    self.assertAlmostEqual(float(values['dcnum']/den),math.dist((float(U),float(V)),(float(x),float(y))),places=8)
        self.assertEqual(len(prompts),500)

    def test_no_single_field_can_be_omitted_or_forged(self):
        for family in M.FAMILIES[M.TOPIC_ID]:
            q=family(3,7);r=q['response'];sample=json.loads(q['answer'])
            for field in r['fields']:
                value=copy.deepcopy(sample);key=field['key']
                if field['kind']=='expression':value[key]='('+value[key]+')+1'
                else:value[key]=field['options'][1]['value']
                self.assertFalse(M.matches(json.dumps(value),r),(family.__name__,key))
                del value[key]
                with self.assertRaises(AnswerError):M.matches(json.dumps(value),r)

    def test_equivalent_polynomials_and_rational_coefficients_are_accepted(self):
        for family in M.FAMILIES[M.TOPIC_ID]:
            q=family(1,2);r=q['response'];v=json.loads(q['answer'])
            for field in r['fields']:
                if field['kind']=='expression':v[field['key']]='(('+v[field['key']]+')*2)/2'
            self.assertTrue(M.matches(json.dumps(v),r))

    def test_hidden_division_numeric_only_excenters_and_schema_corruption_rejected(self):
        for family in M.FAMILIES[M.TOPIC_ID]:
            q=family(2,3);r=q['response'];v=json.loads(q['answer'])
            key=next(f['key'] for f in r['fields'] if f['kind']=='expression');v[key]='c/c'
            with self.assertRaises(AnswerError):M.matches(json.dumps(v),r)
            v=json.loads(q['answer'])
            for f in r['fields']:
                if f['kind']=='expression':v[f['key']]='0'
            self.assertFalse(M.matches(json.dumps(v),r),'An unrelated zero identity cannot stand in for the full certificate')
            r=copy.deepcopy(r);r['given']['p']=True
            with self.assertRaises(AnswerError):M.matches(q['answer'],r)
        q=M.angle_bisectors(2,3);v=json.loads(q['answer']);v['location']='any';self.assertFalse(M.matches(json.dumps(v),q['response']))
        q=M.altitudes(2,3);r=copy.deepcopy(q['response']);r['fields'].pop()
        with self.assertRaises(AnswerError):M.matches(q['answer'],r)


if __name__=='__main__':unittest.main()
