import copy
import json
import unittest
from fractions import Fraction as Q

from backend import perpendicular_stage4 as M
from backend.expressions import Expression
from backend.grading import AnswerError


def vector(a,b):return tuple(y-x for x,y in zip(a,b))
def dot(a,b):return sum(x*y for x,y in zip(a,b))
def determinant(a,b):return a[0]*b[1]-a[1]*b[0]
def distance2(a,b):return dot(vector(a,b),vector(a,b))
def coefficients(raw,variables):
    expression=Expression(raw,variables);numerator,denominator=expression.value;zero=(0,)*len(variables)
    return {powers:value/denominator[zero] for powers,value in numerator.items() if value}
def add(a,b):
    result=dict(a)
    for key,value in b.items():result[key]=result.get(key,0)+value
    return {key:value for key,value in result.items() if value}
def negate(poly):return {key:-value for key,value in poly.items()}
def multiply(a,b):
    result={}
    for p,x in a.items():
        for q,y in b.items():
            powers=tuple(i+j for i,j in zip(p,q));result[powers]=result.get(powers,0)+x*y
    return {key:value for key,value in result.items() if value}


class PerpendicularTests(unittest.TestCase):
    def test_four_hundred_native_constructions_from_public_lines(self):
        prompts=set();positions=set();relations=set();comparison=set();zero_projections=0
        for family in M.FAMILIES[M.CONSTRUCTION]:
            for i in range(10):
                for j in range(10):
                    task=family(i,j);r=task['response'];g={name:tuple(Q(v) for v in p) for name,p in r['source'].items()};answer=json.loads(task['answer']);values={key:Q(value) for key,value in answer.items() if key not in ('position','givenPerpendicular','relation','obliques','projections')};a,b,p=(g[name] for name in ('A','B','P'));u=vector(a,b);normal=(u[1],-u[0])
                    self.assertEqual(task,family(i,j));self.assertNotIn(task['ru'],prompts);prompts.add(task['ru']);self.assertTrue(M.matches(task['answer'],r));self.assertLess(len(task['answer']),512);self.assertLessEqual(len(r['fields']),12)
                    # Solve the two line equations by Cramer's rule, without projection helper.
                    first=dot(u,p);second=dot(normal,a);det=determinant(u,normal);h=((first*normal[1]-u[1]*second)/det,(u[0]*second-first*normal[0])/det)
                    self.assertEqual((values['xH'],values['yH']),h);self.assertEqual(dot(vector(a,h),normal),0);self.assertEqual(dot(vector(h,p),u),0)
                    own=(values['a'],values['b']);self.assertNotEqual(own,(0,0));self.assertEqual(determinant(own,u),0);self.assertEqual(dot(own,p)+values['c'],0)
                    if r['mode']=='compare':
                        c,d=g['C'],g['D'];self.assertEqual(determinant(vector(a,c),u),0);self.assertEqual(determinant(vector(a,d),u),0)
                        expected={'PH2':distance2(p,h),'PC2':distance2(p,c),'PD2':distance2(p,d),'HC2':distance2(h,c),'HD2':distance2(h,d)}
                        for key,value in expected.items():self.assertEqual(values[key],value)
                        self.assertEqual(expected['PC2']-expected['PD2'],expected['HC2']-expected['HD2']);self.assertGreaterEqual(expected['PC2'],expected['PH2']);self.assertGreaterEqual(expected['PD2'],expected['PH2'])
                        comparison.add(answer['obliques']);self.assertEqual(answer['obliques'],answer['projections']);zero_projections+=expected['HC2']==0 or expected['HD2']==0
                    else:
                        q=(values['xQ'],values['yQ']);self.assertNotEqual(q,p);self.assertEqual(dot(own,q)+values['c'],0);positions.add(answer['position'])
                        if r['mode']=='common':
                            c,d=g['C'],g['D'];perpendicular=dot(vector(c,d),u)==0;expected='coincident' if perpendicular and dot(own,c)+values['c']==0 else 'parallel' if perpendicular else 'intersect'
                            self.assertEqual(answer['givenPerpendicular'],'yes' if perpendicular else 'no');self.assertEqual(answer['relation'],expected);relations.add(expected)
        self.assertEqual(len(prompts),400);self.assertEqual(positions,{'on','off'});self.assertEqual(comparison,{'lt','eq','gt'});self.assertEqual(relations,{'parallel','coincident','intersect'});self.assertGreater(zero_projections,10)

    def test_three_hundred_universal_certificates_by_independent_coefficients(self):
        prompts=set()
        for family in M.FAMILIES[M.PROOF]:
            for i in range(10):
                for j in range(10):
                    task=family(i,j);r=task['response'];mode=r['mode'];p,q=r['given']['p'],r['given']['q'];answer=json.loads(task['answer']);variables=r['fields'][0]['variables'];polys={field['key']:coefficients(answer[field['key']],variables) for field in r['fields'] if field['kind']=='expression'}
                    self.assertEqual(task,family(i,j));self.assertNotIn(task['ru'],prompts);prompts.add(task['ru']);self.assertTrue(M.matches(task['answer'],r));self.assertNotIn('answer',json.dumps(r));self.assertLess(len(task['answer']),512)
                    if mode=='existence':
                        expected={'denominator':'a^2+b^2','parameterNumerator':f'{p}*a*c+{q}*b*d','xNumerator':f'{p}*a^2*c+{q}*a*b*d','yNumerator':f'{p}*a*b*c+{q}*b^2*d','incidenceResidual':'0','perpendicularResidual':'0'}
                        for key,value in expected.items():self.assertEqual(polys[key],coefficients(value,variables))
                        a,b,c,d=(coefficients(name,variables) for name in ('a','b','c','d'));D=polys['denominator'];hx,hy=polys['xNumerator'],polys['yNumerator']
                        self.assertEqual(add(multiply(b,hx),negate(multiply(a,hy))),{})
                        residual=add(multiply(a,add(multiply(coefficients(f'{p}*c',variables),D),negate(hx))),multiply(b,add(multiply(coefficients(f'{q}*d',variables),D),negate(hy))));self.assertEqual(residual,{})
                    elif mode=='uniqueness':
                        for key,formula in {'dotFirst':f'{p}*a*c+{p}*b*d','dotSecond':f'{q}*a*e+{q}*b*f','determinant':f'{p*q}*c*f-{p*q}*d*e','positiveFactor':'a^2+b^2'}.items():self.assertEqual(polys[key],coefficients(formula,variables))
                        combination=add(multiply(polys['firstWitness'],polys['dotFirst']),multiply(polys['secondWitness'],polys['dotSecond']))
                        self.assertEqual(combination,polys['combination']);self.assertEqual(combination,multiply(polys['positiveFactor'],polys['determinant']));self.assertEqual(polys['difference'],{})
                    else:
                        for key,formula in {'PH2':f'{p*p}*h^2','PC2':f'{p*p}*(h^2+t^2)','PD2':f'{p*p}*h^2+{q*q}*s^2','HC2':f'{p*p}*t^2','HD2':f'{q*q}*s^2'}.items():self.assertEqual(polys[key],coefficients(formula,variables))
                        self.assertEqual(add(polys['PC2'],negate(polys['PD2'])),polys['difference']);self.assertEqual(polys['difference'],polys['projectionDifference']);self.assertEqual(add(polys['PC2'],negate(polys['PH2'])),polys['minimumDifference']);self.assertEqual(polys['minimumDifference'],polys['HC2'])
                    self.assertEqual(answer['scope'],'all')
        self.assertEqual(len(prompts),300)

    def test_other_valid_coefficients_points_and_witnesses_accepted(self):
        for family in (M.outside,M.on,M.common_perpendicular):
            task=family(3,4);r=task['response'];answer=json.loads(task['answer']);p=tuple(Q(v) for v in r['source']['P']);q=(Q(answer['xQ']),Q(answer['yQ']))
            for key in ('a','b','c'):answer[key]=str(-7*Q(answer[key]))
            answer.update(xQ=str(p[0]-3*(q[0]-p[0])),yQ=str(p[1]-3*(q[1]-p[1])));self.assertTrue(M.matches(json.dumps(answer),r))
            answer.update(xQ=str(p[0]),yQ=str(p[1]));self.assertFalse(M.matches(json.dumps(answer),r))
        task=M.uniqueness(1,2);answer=json.loads(task['answer'])
        answer['firstWitness']='('+answer['firstWitness']+')+('+answer['dotSecond']+')';answer['secondWitness']='('+answer['secondWitness']+')-('+answer['dotFirst']+')'
        self.assertTrue(M.matches(json.dumps(answer),task['response']),'Alternative polynomial witnesses with a cancelling syzygy are valid')

    def test_missing_source_action_or_generic_zero_identity_rejected(self):
        for family in (M.existence,M.uniqueness,M.oblique_identity):
            task=family(2,3);r=task['response'];answer=json.loads(task['answer'])
            for field in r['fields']:
                key=field['key'];wrong=dict(answer)
                wrong[key]=next(option['value'] for option in field['options'] if option['value']!=answer[key]) if field['kind']=='choice' else '0'
                if answer[key]=='0':wrong[key]='1'
                self.assertFalse(M.matches(json.dumps(wrong),r))
            wrong=dict(answer);key=next(field['key'] for field in r['fields'] if field['kind']=='expression');variable=r['fields'][0]['variables'][0];wrong[key]='('+answer[key]+')*'+variable+'/'+variable
            with self.assertRaises(AnswerError):M.matches(json.dumps(wrong),r)
        task=M.outside(2,3);answer=json.loads(task['answer']);answer['a']=answer['b']='0';self.assertFalse(M.matches(json.dumps(answer),task['response']))

    def test_schema_and_bounds(self):
        for task in (M.outside(1,2),M.uniqueness(1,2)):
            r=task['response'];answer=json.loads(task['answer'])
            for raw in ('{}','null','[]','x'*4097,json.dumps(dict(answer,extra='1'))):
                with self.assertRaises(AnswerError):M.matches(raw,r)
            self.assertFalse(M.matches(None,r));self.assertEqual(M.describe('bad',r),'—')

    def test_source_geometry_and_own_projection_cannot_be_forged(self):
        outside=M.outside(3,4);r=outside['response'];answer=json.loads(outside['answer'])
        wrong=dict(answer);wrong['xH'],wrong['yH']=r['source']['P'];self.assertFalse(M.matches(json.dumps(wrong),r),'P outside AB is not its own foot')
        wrong=dict(answer);wrong['position']='on';self.assertFalse(M.matches(json.dumps(wrong),r))
        a,b=(tuple(Q(v) for v in r['source'][name]) for name in ('A','B'));p=tuple(Q(v) for v in r['source']['P']);u=vector(a,b)
        wrong=dict(answer,xQ=str(p[0]+u[0]),yQ=str(p[1]+u[1]));self.assertFalse(M.matches(json.dumps(wrong),r),'A point displaced along AB is not on the perpendicular')
        malformed=copy.deepcopy(r);malformed['source']['P']=malformed['source']['A'][:]
        with self.assertRaises(AnswerError):M.matches(outside['answer'],malformed)
        on=M.on(3,4);malformed=copy.deepcopy(on['response']);a,b,p=(tuple(Q(v) for v in malformed['source'][name]) for name in ('A','B','P'));u=vector(a,b)
        malformed['source']['P']=[str(p[0]-u[1]),str(p[1]+u[0])]
        with self.assertRaises(AnswerError):M.matches(on['answer'],malformed)
        compare=M.compare_projections(3,4);malformed=copy.deepcopy(compare['response']);malformed['source']['C']=malformed['source']['P'][:]
        with self.assertRaises(AnswerError):M.matches(compare['answer'],malformed)
        common=M.common_perpendicular(3,4);malformed=copy.deepcopy(common['response']);malformed['source']['D']=malformed['source']['C'][:]
        with self.assertRaises(AnswerError):M.matches(common['answer'],malformed)
        for family in (M.existence,M.uniqueness,M.oblique_identity):
            task=family(3,4);r=task['response'];answer=json.loads(task['answer']);field=next(field for field in r['fields'] if field['kind']=='expression');key=field['key'];variable=field['variables'][0]
            for invalid in (variable+'/'+variable,variable+'^0','1/(1+'+variable+')'):
                malformed=dict(answer);malformed[key]=invalid
                with self.assertRaises(AnswerError):M.matches(json.dumps(malformed),r)


if __name__=='__main__':unittest.main()
