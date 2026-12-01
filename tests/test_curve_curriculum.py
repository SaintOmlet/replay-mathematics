"""Numerical and exact independent checks for every elementary-curve task."""
import json
from fractions import Fraction as Q
from math import inf, sqrt
import unittest

from backend import curve_curriculum as bank
from backend.function_answers import matches
from backend.solution_sets import parse_intervals, parse_roots


def contains(parts,x):
    return any((x>l or x==l and lc) and (x<r or x==r and rc) for l,r,lc,rc in parts)


def coefficients(model,i,j):
    if model in ('power2','power3','reciprocal'):
        value=Q(i//2+1,2)*(-1 if i%2 else 1)
        return {'k' if model=='reciprocal' else 'a':value}
    if model=='root':return {'a':Q(-1 if j%2 else 1),'h':Q(i-5,2),'k':Q(j-4,2)}
    magnitude,offset=((1,0),(1,-1),(1,-4),(1,1),(2,0),(2,-2),(2,2),(3,-3),(3,3),(1,-9))[j]
    a=Q(magnitude*(-1 if i%2 else 1));h=Q(i-5);k=Q(offset*(-1 if i%2 else 1))
    return {'a':a,'b':-2*a*h,'c':a*h*h+k}


def function(model,p,x):
    if model=='power2':return p['a']*x*x
    if model=='power3':return p['a']*x*x*x
    if model=='reciprocal':return None if x==0 else p['k']/x
    if model=='root':return None if x<p['h'] else float(p['a'])*sqrt(float(x-p['h']))+float(p['k'])
    return p['a']*x*x+p['b']*x+p['c']


def critical_points(model,p):
    result={Q(-30),Q(30),Q(0)}
    if model=='root':
        result.add(p['h'])
        if -p['k']/p['a']>=0:result.add(p['h']+(p['k']/p['a'])**2)
    if model=='quadratic':
        h=-p['b']/(2*p['a']);k=function(model,p,h);result.add(h)
        square=-k/p['a']
        if square>=0:
            d=Q(str(sqrt(float(square))));result.update((h-d,h+d))
    return result


class CurveCurriculumTests(unittest.TestCase):
    def test_all_1000_variants_contracts_and_independent_graph_coefficients(self):
        count=0
        for topic,families in bank.FAMILIES.items():
            model=topic.split('-curve-')[1]
            for family_index,family in enumerate(families):
                prompts=set()
                for i in range(10):
                    for j in range(10):
                        task=family(i,j);count+=1;prompts.add(task['ru'])
                        self.assertGreaterEqual(len(task['hints']),2);self.assertGreaterEqual(len(task['solution']),3)
                        self.assertLessEqual(len(task['answer']),512)
                        if family_index==0:
                            spec=task['response'];answer=json.loads(task['answer'])
                            self.assertEqual(spec['kind'],'curve');self.assertEqual(spec['model'],model)
                            expected=coefficients(model,i,j)
                            self.assertEqual({key:Q(str(value)) for key,value in answer.items()},expected)
                            self.assertEqual(set(answer),{p['key'] for p in spec['parameters']})
                            self.assertNotEqual(answer,{p['key']:p['initial'] for p in spec['parameters']})
                            for p in spec['parameters']:
                                value=answer[p['key']]
                                self.assertTrue(p['min']<=value<=p['max']);self.assertEqual((value-p['min'])/p['step'],round((value-p['min'])/p['step']))
                            self.assertNotIn('reference',spec);self.assertNotIn('answer',spec)
                        else:self.assertTrue(matches(task['answer'],task['response'],task['answer']))
                self.assertEqual(len(prompts),100)
        self.assertEqual(count,1000)

    def test_all_properties_against_domains_values_signs_roots_and_monotonicity(self):
        for topic,families in bank.FAMILIES.items():
            model=topic.split('-curve-')[1]
            for i in range(10):
                for j in range(10):
                    p=coefficients(model,i,j);task=families[1](i,j);answer=json.loads(task['answer'])
                    sets={key:parse_intervals(answer[key]) for key in ('d','e','inc','dec','pos','neg')}
                    critical=critical_points(model,p)
                    for parts in sets.values():critical.update(x for part in parts for x in part[:2] if x not in (-inf,inf))
                    ordered=sorted(critical)
                    probes=set(ordered)|{(a+b)/2 for a,b in zip(ordered,ordered[1:])}|{x+offset for x in ordered for offset in (Q(-1,4),Q(1,4))}
                    actual_roots=[]
                    for x in probes:
                        y=function(model,p,x)
                        valid=y is not None
                        self.assertEqual(contains(sets['d'],x),valid,(model,i,j,x,'domain'))
                        self.assertEqual(contains(sets['pos'],x),valid and y>0,(model,i,j,x,'positive'))
                        self.assertEqual(contains(sets['neg'],x),valid and y<0,(model,i,j,x,'negative'))
                        if valid and y==0:actual_roots.append(x)
                        if valid:self.assertTrue(contains(sets['e'],y),(model,i,j,x,'range'))
                    self.assertEqual(tuple(sorted(actual_roots)),parse_roots(answer['z']),(model,i,j,'roots'))
                    for key,direction in [('inc',1),('dec',-1)]:
                        for left,right,lc,rc in sets[key]:
                            low=left if left!=-inf else (right-10 if right!=inf else Q(-10))
                            high=right if right!=inf else low+10
                            x1=low+(high-low)/3;x2=low+2*(high-low)/3
                            self.assertGreater(direction*(function(model,p,x2)-function(model,p,x1)),0,(model,i,j,key))
                    # The finite boundary of E must be the attained extremum/start.
                    if model in ('root','quadratic','power2'):
                        h=p.get('h',-p['b']/(2*p['a']) if model=='quadratic' else Q(0));k=function(model,p,h)
                        expected=((k,inf,True,False),) if p['a']>0 else ((-inf,k,False,True),)
                        self.assertEqual(sets['e'],expected)
                    if 'v' in answer:self.assertAlmostEqual(float(Q(answer['v'])),float(function(model,p,j+1 if model=='reciprocal' else j-4)))
                    if model=='reciprocal':
                        self.assertEqual(answer['vx'],'0');self.assertEqual(answer['hy'],'0')
                        self.assertEqual(answer['branches'],'I_III' if p['k']>0 else 'II_IV')
                    if model=='root':self.assertEqual((Q(answer['h']),Q(answer['k'])),(p['h'],p['k']))
                    if model=='quadratic':
                        h=-p['b']/(2*p['a']);self.assertEqual(Q(answer['h']),h);self.assertEqual(Q(answer['k']),function(model,p,h))

    def test_base_root_and_all_quadratic_root_counts_are_present(self):
        self.assertEqual(json.loads(bank.root_graph(5,4)['answer']),{'a':1,'h':0,'k':0})
        counts={len(parse_roots(json.loads(bank.quadratic_properties(i,j)['answer'])['z'])) for i in range(10) for j in range(10)}
        self.assertEqual(counts,{0,1,2})


if __name__=='__main__':unittest.main()
