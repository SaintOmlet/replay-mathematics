"""Independent geometric lemmas, scope attacks and noncircular dependencies."""
import json
import math
import re
import unittest

from backend import geometry_parallel_proofs as bank
from backend import geometry_proof as kernel
from backend.grading import AnswerError


def sub(a,b):return tuple(x-y for x,y in zip(a,b))
def dot(a,b):return sum(x*y for x,y in zip(a,b))
def cross(a,b):return a[0]*b[1]-a[1]*b[0]
def ang(a,o,b):
    u,v=sub(a,o),sub(b,o);return math.degrees(math.acos(max(-1,min(1,dot(u,v)/math.hypot(*u)/math.hypot(*v)))))
def transform(p,i,j):
    # Nonuniform affine transforms exercise arbitrary Euclidean angles while
    # preserving the incidence, midpoint and positive-cone constructions.
    x,y=p;return ((1+i/7)*x+(j/13)*y+3,(i/17)*x+(1+j/11)*y-2)


class ParallelProofTests(unittest.TestCase):
    def reject(self,value,response):
        try:valid=kernel.matches(json.dumps(value),response)
        except AnswerError:return
        self.assertFalse(valid)

    def test_all_700_certificates_and_no_direct_or_indirect_target_shortcut(self):
        count=0
        for family in bank.FAMILIES[bank.TOPIC_ID]:
            prompts=set()
            for i in range(10):
                for j in range(10):
                    task=family(i,j);count+=1;prompts.add(task['ru']);r=task['response'];value=json.loads(task['answer']);self.assertTrue(kernel.matches(task['answer'],r));self.assertLessEqual(len(task['answer']),8192);self.assertLessEqual(len(value['steps']),32)
                    if family==bank.exterior_foundation:
                        self.assertFalse({'triangle_sum','alternate_property','alternate_criterion','elementary_exterior_bound'}&set(r['allowedRules']))
                    if family==bank.alternate_criterion:
                        self.assertFalse({'triangle_sum','alternate_criterion','alternate_property'}&set(r['allowedRules']));self.assertEqual(sum(step['rule']=='case_left' for step in value['steps']),1);self.assertEqual(sum(step['rule']=='case_right' for step in value['steps']),1);self.assertEqual(value['steps'][-1]['rule'],'discharge')
                    if family==bank.alternate_property:
                        self.assertNotIn('alternate_property',r['allowedRules']);self.assertTrue(any(step['rule']=='parallel_unique' for step in value['steps']))
            self.assertEqual(len(prompts),100)
        self.assertEqual(count,700)

    def test_external_bound_construction_for_arbitrary_shapes_without_parallel_assumptions(self):
        for i in range(10):
            for j in range(10):
                a,b,c,d=[transform(p,i,j) for p in ((0,3),(-2,0),(2,0),(4,0))];e=tuple((x+y)/2 for x,y in zip(a,c));f=tuple(x+y-z for x,y,z in zip(a,c,b))
                self.assertAlmostEqual(math.dist(a,e),math.dist(e,c));self.assertAlmostEqual(math.dist(b,e),math.dist(e,f))
                self.assertAlmostEqual(ang(a,e,b),ang(c,e,f));self.assertAlmostEqual(ang(b,a,e),ang(f,c,e));self.assertAlmostEqual(ang(b,a,c),ang(a,c,f));self.assertAlmostEqual(ang(a,c,d),ang(a,c,f)+ang(f,c,d));self.assertGreater(ang(f,c,d),0);self.assertGreater(ang(a,c,d),ang(b,a,c))

    def test_intersection_cases_geometric_topology_for_both_sides_and_existing_point_coincidence(self):
        for left in (True,False):
            for i in range(10):
                for j in range(10):
                    q=(-4,2) if left else (4,2);lower_c=(-2,0) if left else (-2,-4);lower_d=(2,-4) if left else (2,0)
                    a,o,b,c,p,d,s,q=[transform(point,i,j) for point in ((-4 if left and i%2 else -2,2),(0,2),(2,2),lower_c,(0,-2),lower_d,(0,-5),q)]
                    self.assertAlmostEqual(cross(sub(q,o),sub(b,a)),0,places=7);self.assertAlmostEqual(cross(sub(q,p),sub(d,c)),0,places=7)
                    alpha,beta=ang(a,o,p),ang(o,p,d)
                    if left:self.assertAlmostEqual(ang(p,o,q),alpha);self.assertGreater(beta,ang(p,o,q));self.assertLess(dot(sub(q,p),sub(d,p)),0)
                    else:self.assertAlmostEqual(ang(o,p,q),beta);self.assertGreater(alpha,ang(o,p,q));self.assertLess(dot(sub(q,o),sub(a,o)),0)
                    self.assertNotAlmostEqual(alpha,beta)

    def test_missing_branch_mixed_branch_and_scope_leaks_are_rejected(self):
        task=bank.alternate_criterion(0,0);r=task['response'];value=json.loads(task['answer']);join=next(index for index,step in enumerate(value['steps']) if step['rule']=='cases_join');left_false=value['steps'][join]['refs'][1];right_false=value['steps'][join]['refs'][2]
        bad=json.loads(task['answer']);bad['steps'][int(right_false[1:])-1]={'rule':'copy','refs':[left_false],'claim':'false'};self.reject(bad,r),'Two copies of the left contradiction do not close the right case'
        bad=json.loads(task['answer']);bad['steps'][-1]['refs']=[left_false];self.reject(bad,r),'A single case assumption cannot be discharged as if global'
        bad=json.loads(task['answer']);bad['steps'][join]['refs']=[bad['steps'][join]['refs'][0],left_false,left_false];self.reject(bad,r)
        bad=json.loads(task['answer']);index=next(k for k,step in enumerate(bad['steps']) if step['rule']=='case_left');bad['steps'][index]['claim']=bad['steps'][index]['claim'].replace('intersection_left','intersection_right');self.reject(bad,r)
        bad=json.loads(task['answer']);bad['steps'][1]['refs']=['g1'];self.reject(bad,r)
        bad=json.loads(task['answer']);bad['steps'][0]['claim']=r['givens'][1]['fact'].replace('=','>');self.reject(bad,r)

    def test_uniqueness_requires_both_parallel_lines_same_point_and_correct_rays(self):
        task=bank.alternate_property(0,0);r=task['response'];value=json.loads(task['answer']);unique=next(index for index,step in enumerate(value['steps']) if step['rule']=='parallel_unique')
        bad=json.loads(task['answer']);bad['steps'][unique]['refs']=bad['steps'][unique]['refs'][:-1];self.reject(bad,r)
        bad=json.loads(task['answer']);cfg=next(index for index,step in enumerate(bad['steps']) if step['rule']=='copied_configuration');args=re.fullmatch(r'transversal\(([^)]+)\)',bad['steps'][cfg]['claim'])[1].split(',');args[3],args[5]=args[5],args[3];bad['steps'][cfg]['claim']='transversal('+','.join(args)+')';self.reject(bad,r)
        bad=json.loads(task['answer']);bad['steps'][0]['claim']=bad['steps'][0]['claim'].replace(r['freshPoints'][0],r['symbols']['points'][0]);self.reject(bad,r)

    def test_each_nonempty_reference_set_is_required(self):
        for family in bank.FAMILIES[bank.TOPIC_ID]:
            task=family(0,0);value=json.loads(task['answer'])
            for index,step in enumerate(value['steps']):
                if not step['refs']:continue
                bad=json.loads(task['answer']);bad['steps'][index]['refs']=[];self.reject(bad,task['response'])


if __name__=='__main__':unittest.main()
