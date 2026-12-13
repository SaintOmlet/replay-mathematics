"""Wording simplification preserves actual givens and never consults the key."""
import copy
import json
import unittest

from backend.curriculum import TOPICS,FAMILIES,generate
from backend.compact_algebra_tasks import present


def fixtures():
    for topic in TOPICS:
        if topic['grade'] not in (7,8) or topic.get('subject')!='algebra' or topic.get('satOnly'):continue
        for index in range(topic['families']):
            for offset in (0,56,99):yield topic,index,generate(topic['id'],index*100+offset)


class CompactAlgebraTasks(unittest.TestCase):
    def test_all_scoped_families_reviewed_without_mutating_original(self):
        changed=set();samples=0
        for topic,index,q in fixtures():
            before=copy.deepcopy(q);view=present(q);samples+=1
            self.assertEqual(q,before)
            if view:
                changed.add((topic['id'],index));self.assertEqual(view['fullPrompt'],q['prompt'])
                self.assertLess(len(view['prompt']),len(q['prompt']))
                self.assertTrue(view['prompt'].strip())
                self.assertLessEqual(len(view.get('givens',[])),32)
                self.assertEqual(set(view)-{'prompt','givens','inputHelp','fullPrompt'},set())
                for row in view.get('givens',[]):self.assertEqual(set(row),{'label','text'})
        self.assertGreaterEqual(samples,738);self.assertGreaterEqual(len(changed),50)

    def test_hidden_key_is_not_read_and_stories_stay_unchanged(self):
        class PublicOnly(dict):
            def get(self,key,default=None):
                if key not in ('prompt','response','family'):raise AssertionError('Hidden field read: '+key)
                return super().get(key,default)
        for topic,index,q in fixtures():
            if q.get('family') in ('cost_equation','cost_budget','meeting','rectangle','joint_work','scientific_model','classify_sample','scaling_pair') or q.get('response',{}).get('kind')=='text_model':
                self.assertIsNone(present(q))
            elif present(q):
                visible=PublicOnly({key:q.get(key) for key in ('prompt','response','family')})
                self.assertEqual(present(visible),present(q))

    def test_graphical_equations_and_normalization_remain_visible(self):
        seen=0
        for _,_,q in fixtures():
            if q.get('family') not in ('system_slope_form','system_general_form','system_with_verticals'):continue
            view=present(q);self.assertEqual(view['prompt'],'Реши систему графически.')
            system=q['prompt'].split('Реши систему графически: ',1)[1].split('. Самостоятельно',1)[0]
            self.assertEqual(view['givens'][0]['text'],system)
            if q['family']=='system_with_verticals':
                text=' '.join(row['text'] for row in view['givens'])
                for part in ('B≠0','B=1','B=0','A=1'):self.assertIn(part,text)
            seen+=1
        self.assertEqual(seen,9)

    def test_standard_deviation_and_calculator_precision_are_not_erased(self):
        seen=set()
        for _,_,q in fixtures():
            family=q.get('family')
            if family not in ('standard_deviation_raw','standard_deviation_weighted','rational_expression','radical_expression'):continue
            view=present(q);self.assertIsNotNone(view);text=' '.join(row['text'] for row in view['givens']);seen.add(family)
            if family.endswith('expression'):
                self.assertIn(q['response']['source'],text);self.assertIn('10 значащих',text);self.assertIn('половина — от нуля',text);self.assertIn(str(q['response']['digits'])+' значащих',text)
            elif family=='standard_deviation_raw':
                observations=q['prompt'].split(': ',1)[1].split('. Найди',1)[0]
                self.assertIn(observations,text);self.assertIn('без поправки N−1',text)
            else:
                observations=q['prompt'].split('»: ',1)[1].split('. Найди',1)[0]
                self.assertIn(observations,text);self.assertIn('N=Σf',text);self.assertIn('не интервалы',text)
        self.assertEqual(len(seen),4)

    def test_discrete_data_polynomial_class_and_zero_power_rule_stay_visible(self):
        for _,_,q in fixtures():
            family=q.get('family');view=present(q)
            if family=='formula_to_table':
                text=' '.join(row['text'] for row in view['givens']);self.assertIn('Только эти четыре входа',text)
                self.assertIn(q['prompt'].split('входах ',1)[1].split('. Заполни',1)[0],text)
            elif family=='table_to_formula':
                self.assertIn('Полином степени не выше 2',' '.join(row['text'] for row in view['givens']))
            elif family=='power_defined':
                self.assertIn('0⁰ не определено',' '.join(row['text'] for row in view['givens']))
            elif family in ('scientific_normalize','scientific_add_subtract','scientific_multiply_divide','scientific_units'):
                text=' '.join(row['text'] for row in view['givens']);self.assertIn('1≤|c|<10',text);self.assertIn('c=0, n=0',text)

    def test_unknown_conditions_and_families_are_not_summarized_blindly(self):
        for invalid in (None,{},[],{'prompt':1},{'prompt':'x=2','family':'future','response':{'kind':'function'}}):self.assertIsNone(present(invalid))
        q=next(q for _,_,q in fixtures() if q.get('family')=='system_with_verticals')
        self.assertIsNone(present({**q,'prompt':q['prompt']+' Дополнительно x>7.'}))
        q=next(q for _,_,q in fixtures() if q.get('family')=='missing_monomial')
        changed={**q,'prompt':q['prompt']+' Дополнительно y>7.'}
        self.assertIn('Дополнительно y>7.',present(changed)['prompt'])
        self.assertIsNone(present({**q,'response':{'kind':'future'}}))

    def test_own_observation_limits_and_real_collection_qualification_stay_visible(self):
        for _,_,q in fixtures():
            if q.get('family')!='collect_own':continue
            view=present(q);self.assertEqual(view['prompt'],'Собери выборку и составь её таблицу частот.')
            text=' '.join(row['text'] for row in view['givens'])
            import re
            limits=re.search(r'от (\d+) до (\d+) наблюдений, не более (\d+)',q['prompt']).groups()
            for limit in limits:self.assertIn(limit,text)
            for condition in ('Неперсональная','единицы','единый метод','посчитай самостоятельно','не подлинность сбора','не выдавай за реальный'):self.assertIn(condition,text)


if __name__=='__main__':unittest.main()
