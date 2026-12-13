import ast
import copy
import json
import unittest
from fractions import Fraction as Q
from math import prod

from backend import proportional_certificates as M
from backend.grading import AnswerError


# Independent sparse-polynomial oracle. It does not import the production
# expression parser, certificate formulas, projection or geometry helpers.
def add(a,b):
    result=dict(a)
    for powers,value in b.items():result[powers]=result.get(powers,Q(0))+value
    return {powers:value for powers,value in result.items() if value}
def scale(a,k):return {powers:value*k for powers,value in a.items() if value*k}
def sub(a,b):return add(a,scale(b,-1))
def mul(a,b):
    result={}
    for first,x in a.items():
        for second,y in b.items():
            powers=tuple(a+b for a,b in zip(first,second));result[powers]=result.get(powers,Q(0))+x*y
    return {powers:value for powers,value in result.items() if value}
def scalar(number,variables):return {(0,)*len(variables):Q(number)} if number else {}
def variable(name,variables):return {tuple(int(key==name) for key in variables):Q(1)}
def oracle(raw,variables):
    zero=(0,)*len(variables)
    def visit(node):
        if isinstance(node,ast.Constant) and type(node.value) is int:return scalar(node.value,variables)
        if isinstance(node,ast.Name) and node.id in variables:return variable(node.id,variables)
        if isinstance(node,ast.UnaryOp) and isinstance(node.op,(ast.USub,ast.UAdd)):return scale(visit(node.operand),-1 if isinstance(node.op,ast.USub) else 1)
        if isinstance(node,ast.BinOp):
            left,right=visit(node.left),visit(node.right)
            if isinstance(node.op,ast.Add):return add(left,right)
            if isinstance(node.op,ast.Sub):return sub(left,right)
            if isinstance(node.op,ast.Mult):return mul(left,right)
            if isinstance(node.op,ast.Div) and set(right)=={zero} and right[zero]:return scale(left,1/right[zero])
            if isinstance(node.op,ast.Pow) and set(right)=={zero} and right[zero].denominator==1 and 1<=right[zero]<=4:
                result=scalar(1,variables)
                for _ in range(int(right[zero])):result=mul(result,left)
                return result
        raise AssertionError('Oracle only accepts bounded polynomial syntax: '+raw)
    return visit(ast.parse(raw.replace('^','**'),mode='eval').body)
def padd(a,b):return tuple(add(x,y) for x,y in zip(a,b))
def psub(a,b):return tuple(sub(x,y) for x,y in zip(a,b))
def pscale(a,k):return tuple(scale(x,k) for x in a)
def pparameter(a,t):return tuple(mul(x,t) for x in a)
def determinant(a,b):return sub(mul(a[0],b[1]),mul(a[1],b[0]))
def square_length(a):return add(mul(a[0],a[0]),mul(a[1],a[1]))
def evaluate(poly,values,variables):
    return sum(coefficient*prod(values[name]**power for name,power in zip(variables,powers)) for powers,coefficient in poly.items())


class ProportionalCertificateTests(unittest.TestCase):
    def test_eight_hundred_universal_certificates_by_independent_ast_geometry(self):
        prompts=set();modes=set();largest=0
        for families in M.FAMILIES.values():
            for family in families:
                for i in range(10):
                    for j in range(10):
                        task=family(i,j);r=task['response'];g=r['given'];mode=g['mode'];p,q=g['p'],g['q'];variables=tuple(r['fields'][0]['variables']);answer=json.loads(task['answer']);actual={field['key']:oracle(answer[field['key']],variables) for field in r['fields'] if field['kind']=='expression'}
                        self.assertTrue(M.matches(task['answer'],r));self.assertEqual(task,family(i,j));self.assertNotIn(task['ru'],prompts);prompts.add(task['ru']);modes.add(mode);largest=max(largest,len(task['answer']))
                        self.assertEqual(len(r['fields']),12);self.assertNotIn('answer',r);self.assertNotIn('answer',g);self.assertLessEqual(max(map(len,answer.values())),160)
                        a,b,c,t,s,rr=(variable(name,variables) if name in variables else {} for name in ('a','b','c','t','s','r'));one=scalar(1,variables)
                        A=(scale(a,p),{});B=(scale(b,q),scale(c,q));K=determinant(A,B)
                        if mode.startswith('ratio_'):
                            ownM=pparameter(A,t);ownN=pparameter(B,s);cross=determinant(psub(ownN,ownM),psub(B,A))
                            self.assertEqual(actual['baseFactor'],K);self.assertEqual(actual['parallelCross'],cross);self.assertEqual(mul(actual['witness'],actual['relation']),cross)
                            if mode=='ratio_inner':numerators=(t,s);denominators=(sub(one,t),sub(one,s))
                            elif mode=='ratio_beyond':numerators=(t,s);denominators=(sub(t,one),sub(s,one))
                            else:numerators=(scale(t,-1),scale(s,-1));denominators=(sub(one,t),sub(one,s))
                            for key,poly in zip(('firstNumerator','secondNumerator','firstDenominator','secondDenominator'),(*numerators,*denominators)):self.assertEqual(actual[key],poly)
                            self.assertEqual(actual['ratioResidual'],sub(mul(numerators[0],denominators[1]),mul(numerators[1],denominators[0])))
                        elif mode in ('equal_rays','equal_crossing'):
                            ownM=pparameter(A,t);ownN=pparameter(B,s);C=pparameter(A,sub(scale(t,2),one));D=pparameter(B,rr)
                            self.assertEqual(actual['baseFactor'],K);self.assertEqual(actual['middleCross'],determinant(psub(ownN,ownM),psub(B,A)));self.assertEqual(actual['upperCross'],determinant(psub(D,C),psub(B,A)))
                            self.assertEqual(actual['rightDifference'],sub(sub(rr,s),sub(s,one)));self.assertEqual(actual['combination'],sub(actual['upperRelation'],scale(actual['middleRelation'],2)))
                            self.assertEqual(mul(actual['witness'],actual['middleRelation']),actual['middleCross']);self.assertEqual(mul(actual['witness'],actual['upperRelation']),actual['upperCross']);self.assertEqual(actual['differenceResidual'],{})
                        elif mode=='equal_parallel':
                            A=({},{});B=(scale(a,p),scale(b,q));ownM=({},t);ownN=(scale(a,p),s);C=({},scale(t,2));D=(scale(a,p),rr)
                            self.assertEqual(actual['baseFactor'],scale(a,p));self.assertEqual(actual['middleCross'],determinant(psub(ownN,ownM),psub(B,A)));self.assertEqual(actual['upperCross'],determinant(psub(D,C),psub(B,A)))
                            self.assertEqual(actual['rightDifference'],sub(sub(rr,s),sub(s,scale(b,q))));self.assertEqual(actual['combination'],sub(scale(actual['middleRelation'],2),actual['upperRelation']))
                            self.assertEqual(mul(actual['witness'],actual['middleRelation']),actual['middleCross']);self.assertEqual(mul(actual['witness'],actual['upperRelation']),actual['upperCross']);self.assertEqual(actual['differenceResidual'],{})
                        else:
                            if mode=='triangle_midline':
                                ownM=pscale(A,Q(1,2));ownN=pscale(B,Q(1,2));base=psub(B,A);factor=scalar(Q(1,2),variables);target2=square_length(base)
                            else:
                                k=variable('k',variables);D=B;B=A;A=({},{});C=padd(D,pparameter(B,k));ownM=pscale(padd(A,D),Q(1,2));ownN=pscale(padd(B,C),Q(1,2));base=psub(B,A);factor=scale(add(one,k),Q(1,2));target2=mul(mul(scale(a,p),add(one,k)),mul(scale(a,p),add(one,k)))
                            for key,poly in zip(('xM','yM','xN','yN'),(*ownM,*ownN)):self.assertEqual(actual[key],poly)
                            direction=psub(ownN,ownM)
                            self.assertEqual((actual['dx'],actual['dy']),direction);self.assertEqual(actual['parallelCross'],determinant(direction,base));self.assertEqual(actual['parallelCross'],{})
                            self.assertEqual(actual['lengthFactor'],factor);self.assertEqual(actual['metricResidual'],sub(scale(square_length(direction),4),target2));self.assertEqual(actual['metricResidual'],{})
                        self.assertEqual(answer['scope'],'all')
        self.assertEqual(len(prompts),800);self.assertEqual(modes,set(M.MODES));self.assertLess(largest,1024)

    def test_formal_scopes_cover_negative_heights_extensions_and_positive_lengths(self):
        for mode in M.MODES:
            for p,q in ((1,1),(3,7),(10,10)):
                task=M.make(p-1,q-1,mode);r=task['response'];variables=tuple(r['fields'][0]['variables']);answer=json.loads(task['answer']);polys={key:oracle(value,variables) for key,value in answer.items() if key not in ('scope','nonzero','lengths','order')}
                for c in (Q(-7,3),Q(5,2)):
                    t=Q(2,5) if mode=='ratio_inner' else Q(-4,3) if mode=='ratio_opposite' else Q(1,3) if mode=='equal_crossing' else Q(7,3)
                    values={'a':Q(5,2),'b':Q(-11,3),'c':c,'t':t,'s':t,'r':2*t-1,'k':Q(7,3)}
                    if mode=='equal_parallel':values.update(s=q*values['b']+t,r=q*values['b']+2*t)
                    actual={key:evaluate(poly,values,variables) for key,poly in polys.items()}
                    if mode.startswith('ratio_'):
                        self.assertEqual(actual['parallelCross'],0);self.assertNotEqual(actual['baseFactor'],0);self.assertGreater(actual['firstNumerator'],0);self.assertGreater(actual['firstDenominator'],0);self.assertGreater(actual['secondNumerator'],0);self.assertGreater(actual['secondDenominator'],0);self.assertEqual(actual['ratioResidual'],0)
                    elif mode.startswith('equal_'):
                        self.assertEqual(actual['middleCross'],0);self.assertEqual(actual['upperCross'],0);self.assertEqual(actual['rightDifference'],0);self.assertNotEqual(actual['witness'],0)
                    else:self.assertEqual(actual['parallelCross'],0);self.assertEqual(actual['metricResidual'],0);self.assertGreater(actual['lengthFactor'],0)

    def test_every_required_action_and_nonzero_reason_is_essential(self):
        for mode in M.MODES:
            task=M.make(2,5,mode);r=task['response'];answer=json.loads(task['answer'])
            for field in r['fields']:
                key=field['key'];wrong=dict(answer)
                wrong[key]=next(option['value'] for option in field['options'] if option['value']!=answer[key]) if field['kind']=='choice' else '('+answer[key]+')+1'
                self.assertFalse(M.matches(json.dumps(wrong),r),(mode,key))
                wrong=dict(answer);wrong.pop(key)
                with self.assertRaises(AnswerError):M.matches(json.dumps(wrong),r)
            wrong={field['key']:'0' if field['kind']=='expression' else answer[field['key']] for field in r['fields']};self.assertFalse(M.matches(json.dumps(wrong),r),'A generic zero identity is not this proof')

    def test_thales_cut_through_common_point_is_not_a_fake_zero_direction(self):
        task=M.equal_crossing(2,4);r=task['response'];variables=tuple(r['fields'][0]['variables']);answer=json.loads(task['answer']);polys={field['key']:oracle(answer[field['key']],variables) for field in r['fields'] if field['kind']=='expression'}
        for t in (Q(-3,2),Q(0),Q(1,3),Q(1,2)):
            values={'a':Q(2),'b':Q(-3),'c':Q(-5),'t':t,'s':t,'r':2*t-1};actual={key:evaluate(poly,values,variables) for key,poly in polys.items()}
            self.assertEqual(actual['middleCross'],0);self.assertEqual(actual['upperCross'],0);self.assertEqual(actual['rightDifference'],0)
            self.assertGreater(1-t,0);self.assertEqual(1-values['s'],values['s']-values['r']);self.assertNotEqual(actual['baseFactor'],0)
        self.assertIn('t=0',task['ru']);self.assertIn('t=1/2',task['ru']);self.assertIn('обратный признак для нулевого направления',task['ru'])

    def test_equivalent_expansions_and_synchronized_relation_scaling(self):
        for mode in ('ratio_inner','ratio_beyond','ratio_opposite'):
            task=M.make(1,3,mode);r=task['response'];answer=json.loads(task['answer'])
            answer['parallelCross']='8*a*c*s-8*a*c*t';answer['relation']='-7*(s-t)';answer['witness']='8*a*c/(-7)'
            self.assertTrue(M.matches(json.dumps(answer),r))
            answer['witness']='8*a*c*t/(-7)';self.assertFalse(M.matches(json.dumps(answer),r),'A potentially zero extra factor must not be cancelled')
        task=M.trapezoid_midline(2,4);answer=json.loads(task['answer']);answer['xN']='3*a/2+5*b/2+3*k*a/2';answer['dx']='3*a/2+3*k*a/2';self.assertTrue(M.matches(json.dumps(answer),task['response']))

    def test_wrong_correspondence_and_signed_lengths_are_rejected(self):
        for mode in ('ratio_beyond','ratio_opposite'):
            task=M.make(3,5,mode);r=task['response'];answer=json.loads(task['answer']);answer['firstNumerator']='t';answer['firstDenominator']='1-t';answer['secondNumerator']='s';answer['secondDenominator']='1-s';answer['ratioResidual']='t-s';self.assertFalse(M.matches(json.dumps(answer),r))
        task=M.trapezoid_midline(3,5);answer=json.loads(task['answer']);answer['lengthFactor']='(k-1)/2';self.assertFalse(M.matches(json.dumps(answer),task['response']))
        task=M.triangle_midline(3,5);answer=json.loads(task['answer']);answer['lengthFactor']='-1/2';self.assertFalse(M.matches(json.dumps(answer),task['response']))

    def test_bounded_schema_and_hidden_domain_holes(self):
        for mode in M.MODES:
            task=M.make(2,3,mode);r=task['response'];answer=json.loads(task['answer']);field=next(field for field in r['fields'] if field['kind']=='expression');key=field['key'];variable=field['variables'][0]
            for raw in ('{}','[]','null','x'*4097,json.dumps(dict(answer,extra='1')),'{"scope":"all","scope":"grid"}'):
                with self.assertRaises(AnswerError):M.matches(raw,r)
            for invalid in (variable+'/'+variable,variable+'^0','1/(1+'+variable+')','z','a^5',True,None):
                wrong=dict(answer);wrong[key]=invalid
                with self.assertRaises(AnswerError):M.matches(json.dumps(wrong),r)
            broken=copy.deepcopy(r);broken['given']['p']=True
            with self.assertRaises(AnswerError):M.matches(task['answer'],broken)
            broken=copy.deepcopy(r);broken['fields'].pop()
            with self.assertRaises(AnswerError):M.matches(task['answer'],broken)
            self.assertFalse(M.matches(None,r));self.assertEqual(M.describe('bad',r),'—');self.assertIn('Область доказательства',M.describe(task['answer'],r))


if __name__=='__main__':unittest.main()
