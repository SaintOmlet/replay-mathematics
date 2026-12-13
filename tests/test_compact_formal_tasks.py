"""Formal proof premises remain visible when editor procedure is collapsed."""
import copy
import re
import unittest

from backend.curriculum import FAMILIES, generate
from backend import compact_formal_tasks as C


class CompactFormalTasks(unittest.TestCase):
    def test_all_reviewed_variants_keep_nonprocedural_sentences_visible(self):
        checked=0
        for topic,kind,family in C._TEMPLATES:
            index=next(i for i,f in enumerate(FAMILIES[topic]) if f.__name__==family)
            for offset in range(100):
                q=generate(topic,index*100+offset);before=copy.deepcopy(q)
                view=C.present(q)
                with self.subTest(topic=topic,family=family,offset=offset):
                    self.assertIsNotNone(view);checked+=1
                    self.assertEqual(q,before)
                    self.assertLess(len(view['prompt']),len(q['prompt']))
                    self.assertLessEqual(len(view['prompt']),80)
                    self.assertEqual(view['fullPrompt'],q['prompt'])
                    self.assertNotRegex(view['prompt'],r'Вариант|Вводи|Формат')
                    visible=' '.join(row['text'] for row in view['givens'])
                    for sentence in C.sentences(q['prompt']):
                        if C._VARIANT.fullmatch(sentence) or sentence in C._INPUT:continue
                        if sentence==C._EXACT_COORDINATES:
                            self.assertIn('Координаты — точные; рисунок приближён.',visible)
                        else:self.assertIn(sentence,visible)
                    self.assertLessEqual(len(view['givens']),32)
                    self.assertTrue(all(len(row['text'])<=4096 for row in view['givens']))
                    self.assertEqual(C.present(dict(q,answer=object())),view)
        self.assertEqual(checked,2300)

    def test_domains_and_proof_requirements_stay_visible(self):
        cases=[
            ('g8-universal-triangle-center-concurrency',56,('c>0,v>0,u — любое действительное','Ненулевой определитель','делением на переменные запрещены','Многочлены от a,b,c,u,v')),
            ('g9-symbolic-vector-certificates',656,('p²+q²>0','k≠0','произвольные действительные','dot(u,v)','обычное u*v запрещено','Деление только на ненулевые числовые константы')),
            ('g8-geometry-concepts-quadrilaterals',256,('строго выпуклого ABCD','хотя бы одна пара противоположных сторон должна быть непараллельной','точный контрпример')),
            ('g7-triangle-special-line-constructions',356,('двумя своими различными точками P,Q','Координаты — точные')),
        ]
        for topic,seed,phrases in cases:
            view=C.present(generate(topic,seed));self.assertIsNotNone(view)
            visible=' '.join(row['text'] for row in view['givens'])
            for phrase in phrases:self.assertIn(phrase,visible)

    def test_unknown_extra_condition_language_or_family_fails_closed(self):
        q=generate('g8-universal-triangle-center-concurrency',56)
        self.assertIsNotNone(C.present(q))
        for change in ({'prompt':q['prompt']+' Дополнительно x>17.'},
                       {'prompt':q['prompt'].replace('c>0','c>0 и c≠17')},
                       {'family':'future_family'},{'topic':'different_topic'},
                       {'response':{'kind':'different_kind'}},{'lang':'en'},{'satOnly':True}):
            self.assertIsNone(C.present(dict(q,**change)))
        for bad in (None,{}, {'prompt':'A=B','response':None}, {'prompt':'A=B','response':['invalid']}):
            self.assertIsNone(C.present(bad))


if __name__=='__main__':unittest.main()
