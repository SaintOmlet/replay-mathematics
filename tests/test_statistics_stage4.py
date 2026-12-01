"""Independent source-data oracles and learner-owned sample validation."""
import json
import re
import unittest
from collections import Counter
from fractions import Fraction as Q

from backend import statistics_stage4 as bank
from backend.function_answers import matches as fixed_matches
from backend.grading import AnswerError
from backend.solution_sets import parse_roots


def compare(a,b):return 'less' if a<b else 'more' if a>b else 'equal'
def decode(task):return json.loads(task['answer'])
def roots(raw):return set(parse_roots(raw))


class StatisticsStage4Tests(unittest.TestCase):
    def test_all_900_variants_from_public_source_data(self):
        count=0;violations=set();hist_cases=set();seen_random=set()
        for identifier,families in bank.FAMILIES.items():
            for family in families:
                prompts=set()
                for i in range(10):
                    for j in range(10):
                        task=family(i,j);count+=1;prompts.add(task['ru']);answer=decode(task);spec=task['response']
                        self.assertGreaterEqual(len(task['hints']),2);self.assertGreaterEqual(len(task['solution']),3)
                        self.assertLessEqual(len(task['answer']),2048 if spec['kind']=='observations' else 512)
                        if spec['kind']=='observations':
                            self.assertTrue(bank.matches(task['answer'],spec));continue
                        self.assertTrue(fixed_matches(task['answer'],spec,task['answer']))
                        self.assertLessEqual(len(spec['fields']),12)
                        if family==bank.classify_sample:
                            source=list(map(Q,re.search(r'°C: ([^.]+)\.',task['ru'])[1].split(',')))
                            self.assertEqual(answer['population'],'all');self.assertEqual(answer['sample'],'chosen')
                            self.assertEqual(answer['random'],'yes' if 'вслепую' in task['ru'] else 'no');seen_random.add(answer['random'])
                            self.assertEqual(roots(answer['variants']),set(source))
                            self.assertEqual([Q(answer['v'+str(k)]) for k in range(6)],sorted(source))
                        elif family==bank.repair_frequency_table:
                            source=list(map(Q,re.search(r'наблюдениям: (.+?)\. Объём',task['ru'])[1].split(',')));counts=Counter(source);total=len(source)
                            rows=spec['statisticsDiagram']['rows'];f=[Q(row[1]) for row in rows];r=[Q(row[2]) for row in rows];x=[Q(row[0]) for row in rows]
                            errors=set()
                            if min(f)<0:errors.add(Q(1))
                            if any(value.denominator!=1 for value in f):errors.add(Q(2))
                            if sum(f)!=total:errors.add(Q(3))
                            if any(value<0 or value>1 for value in r):errors.add(Q(4))
                            if sum(r)!=1:errors.add(Q(5))
                            if any(r[k]*total!=f[k] for k in range(3)):errors.add(Q(6))
                            if any(f[k]!=counts[x[k]] for k in range(3)):errors.add(Q(7))
                            self.assertEqual(roots(answer['errors']),errors);violations.update(errors)
                            for k in range(3):self.assertEqual((Q(answer[f'f{k}']),Q(answer[f'r{k}'])),(counts[x[k]],Q(counts[x[k]],total)))
                        elif family in (bank.analyze_table,bank.analyze_polygon,bank.advanced_table,bank.advanced_polygon):
                            rows=spec['statisticsDiagram']['rows'];x=[Q(row[0]) for row in rows];f=[int(row[1]) for row in rows]
                            threshold=Q(re.search(r'порогу ([-\d]+)',task['ru'])[1]);below=sum(freq for variant,freq in zip(x,f) if variant<threshold);above=sum(f)-below
                            self.assertEqual(Q(answer['total']),sum(f));self.assertEqual(roots(answer['modes']),{value for value,freq in zip(x,f) if freq==max(f)})
                            self.assertEqual(Q(answer['below']),below);self.assertEqual(Q(answer['share']),Q(below,sum(f)));self.assertEqual(answer['comparison'],compare(below,above));self.assertEqual(Q(answer['difference']),below-above);self.assertEqual(answer['interpolate'],'no')
                            self.assertEqual(spec['statisticsDiagram']['kind'],'polygon' if family in (bank.analyze_polygon,bank.advanced_polygon) else 'table')
                        else:
                            diagram=spec['statisticsDiagram'];widths=[Q(row['right']-row['left']) for row in diagram['bins']];heights=[Q(row[2]) for row in diagram['rows']]
                            self.assertGreater(len(set(widths)),1)
                            if family==bank.repair_histogram:
                                counts=list(map(int,re.search(r'соответственно ([\d, ]+)\.',task['ru'])[1].split(',')))
                                wrong={Q(k+1) for k in range(3) if widths[k]*heights[k]!=counts[k]};hist_cases.add(len(wrong))
                                self.assertEqual(roots(answer['errors']),wrong)
                                for k in range(3):self.assertEqual(Q(answer[f'h{k}']),Q(counts[k],widths[k]))
                                self.assertEqual(answer['reason'],'area')
                            else:
                                counts=[heights[k]*widths[k] for k in range(3)];self.assertTrue(all(count.denominator==1 for count in counts))
                                self.assertEqual(Q(answer['total']),sum(counts));self.assertEqual(roots(answer['largest']),{Q(k+1) for k in range(3) if counts[k]==max(counts)});self.assertEqual(roots(answer['tallest']),{Q(k+1) for k in range(3) if heights[k]==max(heights)})
                                self.assertEqual(Q(answer['second']),counts[1]);self.assertEqual(Q(answer['below']),sum(counts[:2]));self.assertEqual(Q(answer['share']),sum(counts[:2])/sum(counts));self.assertEqual(Q(answer['difference']),counts[2]-counts[0]);self.assertEqual(answer['comparison'],compare(counts[2],counts[0]));self.assertEqual(answer['meaning'],'area')
                self.assertEqual(len(prompts),100,(identifier,family.__name__))
        self.assertEqual(count,900);self.assertEqual(violations,set(map(Q,range(1,8))));self.assertEqual(hist_cases,{0,1,2});self.assertEqual(seen_random,{'yes','no'})

    def test_every_fixed_field_is_material(self):
        for families in bank.FAMILIES.values():
            for family in families:
                task=family(1,2)
                if task['response']['kind']!='function':continue
                target=decode(task)
                for field in task['response']['fields']:
                    key=field['key'];wrong=dict(target)
                    wrong[key]=str(Q(target[key])+1) if field['kind']=='number' else '999' if field['kind']=='roots' else next(option['value'] for option in field['options'] if option['value']!=target[key])
                    self.assertFalse(fixed_matches(json.dumps(wrong),task['response'],task['answer']),(family.__name__,key))

    def sample(self,values):
        count=Counter(map(Q,values));total=len(values)
        return {'topic':'Длины безымянных отрезков, см','method':'Шесть заранее выбранных отрезков измерены одной линейкой по порядку; персональных данных нет.',
                'values':values,'total':str(total),'table':[{'value':str(value),'count':str(freq),'relative':str(Q(freq,total))} for value,freq in sorted(count.items())]}

    def test_learner_data_are_accepted_independently_of_example_and_row_order(self):
        task=bank.collect_own(0,0);spec=task['response']
        for values in (['1']*6,['-1/2','0','0','3/2','-1/2','0'],list(map(str,range(8)))*3):
            own=self.sample(values);own['table'].reverse()
            self.assertTrue(bank.matches(json.dumps(own,ensure_ascii=False),spec,task['answer']))
            self.assertNotEqual(own,decode(task))
            self.assertIn('происхождение',bank.describe(json.dumps(own,ensure_ascii=False),spec))

    def test_all_rows_and_totals_are_checked_against_own_observations(self):
        spec=bank.collect_own(0,0)['response'];valid=self.sample(['0','1','1','2','0','1'])
        wrong=[]
        wrong.append({**valid,'total':'7'});wrong.append({**valid,'table':valid['table'][:-1]});wrong.append({**valid,'table':valid['table']+[valid['table'][0]]})
        for index in range(3):
            for field,value in [('value','99'),('count','1'),('relative','0')]:
                rows=[dict(row) for row in valid['table']];rows[index][field]=value
                if rows==valid['table']:continue
                wrong.append({**valid,'table':rows})
        for value in wrong:self.assertFalse(bank.matches(json.dumps(value),spec),value)
        equivalent=self.sample(['0.5','1/2','0','0','1','1']);equivalent['table'].append({'value':'1/2','count':'2','relative':'1/3'})
        self.assertFalse(bank.matches(json.dumps(equivalent),spec),'Numerically equivalent variants cannot form duplicate rows')

    def test_observation_bounds_shapes_and_damaged_json_are_rejected(self):
        spec=bank.collect_own(0,0)['response'];valid=self.sample(['0','1','1','2','0','1'])
        invalid=[{},[],{**valid,'extra':1},{**valid,'topic':''},{**valid,'method':' '},{**valid,'values':['1']*5},{**valid,'values':['1']*25},{**valid,'values':list(map(str,range(9)))},
                 {**valid,'values':['NaN']*6},{**valid,'values':[1]*6},{**valid,'table':[]},{**valid,'table':[{'value':'0','count':'1/2','relative':'1'}]},
                 {**valid,'table':[{'value':'0','count':'-1','relative':'1'}]},{**valid,'table':[{'value':'0','count':'1','relative':'2'}]}]
        for value in invalid:
            with self.subTest(value=value),self.assertRaises(AnswerError):bank.matches(json.dumps(value),spec)
        for raw in ('broken','x'*2049,'{"topic":"a","topic":"b"}', '['*1000+'0'+']'*1000):
            with self.assertRaises(AnswerError):bank.matches(raw,spec)
        self.assertEqual(bank.describe('broken',spec),'—');self.assertFalse(bank.matches(None,spec))

    def test_feedback_uses_the_submitted_sample_instead_of_unrelated_example(self):
        from backend.storage import StudyStore
        question=bank.collect_own(0,0)
        own=self.sample(['10','10','20','20','30','30'])
        own['table'][0]['count']='1'
        feedback=StudyStore.feedback(question,{'submitted':json.dumps(own,ensure_ascii=False),'correct':False})
        self.assertIn(own['topic'],feedback['answerDisplay'])
        self.assertIn('(10;2;1/3)',feedback['answerDisplay'])
        self.assertNotIn('Демонстрация:',feedback['answerDisplay'])


if __name__=='__main__':unittest.main()
