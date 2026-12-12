"""Independent congruent-shape checks and adversarial criterion certificates."""
import json
import math
import re
import unittest

from backend import geometry_congruence_proofs as bank
from backend import geometry_proof as kernel
from backend.grading import AnswerError


def distance(a,b):return math.hypot(a[0]-b[0],a[1]-b[1])
def angle(a,o,b):
    u=(a[0]-o[0],a[1]-o[1]);v=(b[0]-o[0],b[1]-o[1]);return math.degrees(math.acos(max(-1,min(1,(u[0]*v[0]+u[1]*v[1])/math.hypot(*u)/math.hypot(*v)))))


class CongruenceProofTests(unittest.TestCase):
    def reject(self,value,response):
        try:valid=kernel.matches(json.dumps(value),response)
        except AnswerError:return
        self.assertFalse(valid)

    def test_all_700_proofs_and_independent_full_correspondence_geometry(self):
        count=0;rules=set();maps=set();conditional=0
        for family in bank.FAMILIES[bank.TOPIC_ID]:
            prompts=set()
            for i in range(10):
                for j in range(10):
                    task=family(i,j);count+=1;prompts.add(task['ru']);r=task['response'];answer=json.loads(task['answer']);self.assertTrue(kernel.matches(task['answer'],r));self.assertLessEqual(len(task['answer']),8192);self.assertGreaterEqual(len(task['solution']),3)
                    labels=re.fullmatch(r'congruent\(([^,]+),([^,]+),([^,]+),([^,]+),([^,]+),([^,]+)\)',r['goals'][0]).groups();p,q=labels[:3],labels[3:];points=r['geometryDiagram']['points'];rules.add(answer['steps'][0]['rule']);maps.add(tuple(q));conditional+=r.get('allowAdditional',False)
                    for a in range(3):
                        for b in range(3):self.assertAlmostEqual(distance(points[p[a]],points[p[b]]),distance(points[q[a]],points[q[b]]))
                        b,c=(a+1)%3,(a+2)%3;self.assertAlmostEqual(angle(points[p[b]],points[p[a]],points[p[c]]),angle(points[q[b]],points[q[a]],points[q[c]]))
                    first=answer['steps'][0];facts={given['id']:given['fact'] for given in r['givens']}
                    if 'extra' in answer:facts['h1']=answer['extra'][0]
                    used=[facts[ref] for ref in first['refs']];self.assertEqual(sum(fact.startswith('triangle(') for fact in used),2)
                    self.assertEqual(len(used),6 if first['rule'].startswith('right_') else 5)
                    if first['rule'].startswith('right_'):self.assertEqual(sum(fact.endswith('=90') for fact in used),2)
                    self.assertEqual(answer['steps'][1]['rule'],'cpctc');self.assertEqual(answer['steps'][1]['refs'],['s1']);self.assertEqual(set(answer['final']),{'s1','s3'})
            self.assertEqual(len(prompts),100)
        self.assertEqual(count,700);self.assertEqual(conditional,100);self.assertEqual(rules,{'congruence_SAS','congruence_ASA','congruence_SSS','right_HL','right_HA','right_LA'});self.assertGreater(len(maps),6)

    def test_wrong_correspondence_missing_triangle_wrong_included_angle_and_cpctc_fail(self):
        for family in (bank.sas,bank.asa,bank.sss,bank.right_hl,bank.right_ha,bank.right_la):
            task=family(0,0);r=task['response'];value=json.loads(task['answer'])
            bad=json.loads(task['answer']);args=re.fullmatch(r'congruent\(([^)]+)\)',bad['steps'][0]['claim'])[1].split(',');args[3],args[4]=args[4],args[3];bad['steps'][0]['claim']='congruent('+','.join(args)+')';self.reject(bad,r)
            bad=json.loads(task['answer']);bad['steps'][0]['refs'].remove('g2');self.reject(bad,r)
            bad=json.loads(task['answer']);bad['steps'][1]['refs']=['g1'];self.reject(bad,r)
            bad=json.loads(task['answer']);bad['steps'][0]['rule']='congruence_SSA';self.reject(bad,r)
        task=bank.sas(0,0);r=json.loads(json.dumps(task['response']));labels=re.fullmatch(r'congruent\(([^)]+)\)',r['goals'][0])[1].split(',');a,b,c,d,e,f=labels;r['givens'][4]['fact']=f'ang({a},{b},{c})=ang({d},{e},{f})';self.reject(json.loads(task['answer']),r)
        task=bank.right_hl(0,0);r=json.loads(json.dumps(task['response']));r['givens'][3]['fact']=r['givens'][2]['fact'];self.reject(json.loads(task['answer']),r)

    def test_ssa_has_a_genuine_noncongruent_coordinate_counterexample(self):
        # AB=DE=sqrt(3), AC=DF=1, angle B=E=30°, but BC=2,EF=1.
        a,b,c=(0,0),(math.sqrt(3),0),(0,1);d,e,f=(0,0),(math.sqrt(3),0),(math.sqrt(3)/2,.5)
        self.assertAlmostEqual(distance(a,b),distance(d,e));self.assertAlmostEqual(distance(a,c),distance(d,f));self.assertAlmostEqual(angle(a,b,c),angle(d,e,f));self.assertNotAlmostEqual(distance(b,c),distance(e,f))

    def test_different_missing_conditions_and_an_authored_third_angle_path_are_accepted(self):
        task=bank.missing_ssa(1,1);r=task['response'];value=json.loads(task['answer']);a,b,c=r['completion']['first'];d,e,f=r['completion']['second']
        for rule,extra in [('congruence_SAS',f'ang({b},{a},{c})=ang({e},{d},{f})'),('congruence_SSS',f'len({b},{c})=len({e},{f})')]:
            other=json.loads(task['answer']);other['extra']=[extra];other['steps'][0]['rule']=rule;self.assertTrue(kernel.matches(json.dumps(other),r))
        extra=f'ang({a},{c},{b})=ang({d},{f},{e})';sum1=f'ang({b},{a},{c})+ang({a},{b},{c})+ang({a},{c},{b})=180';sum2=f'ang({e},{d},{f})+ang({d},{e},{f})+ang({d},{f},{e})=180';included=f'ang({b},{a},{c})=ang({e},{d},{f})'
        steps=[bank.step('triangle_sum',['g1'],sum1),bank.step('triangle_sum',['g2'],sum2),bank.step('combine',['s1','s2','g5','h1'],included,['1','-1','-1','-1']),bank.step('congruence_SAS',['g1','g2','g3','g4','s3'],r['goals'][0]),bank.step('cpctc',['s4'],value['steps'][1]['claim']),bank.step('combine',['s5','g6'],r['goals'][1],['-1','1'])]
        self.assertTrue(kernel.matches(json.dumps({'extra':[extra],'steps':steps,'final':['s4','s6']}),r))
        self.assertIn('добавленное условие',kernel.describe(task['answer'],r))

    def test_completion_is_not_a_free_false_premise_or_the_goal_itself(self):
        task=bank.missing_ssa(0,0);r=task['response'];value=json.loads(task['answer'])
        for extra in [[],[r['goals'][0]],[r['givens'][2]['fact']],['1=0'],[value['extra'][0],value['extra'][0]]]:
            bad={**value,'extra':extra};self.reject(bad,r)
        bad={key:part for key,part in value.items() if key!='extra'};self.reject(bad,r)


if __name__=='__main__':unittest.main()
