"""Geometry headline shortening preserves every non-format premise verbatim."""
import copy
import json
import unittest

from backend.curriculum import TOPICS,FAMILIES,generate
from backend import compact_geometry_tasks as C


class CompactGeometryTasks(unittest.TestCase):
    def test_reviewed_families_keep_all_mathematics_and_have_short_headlines(self):
        checked=0;kinds=set();topics=set()
        for topic in TOPICS:
            if topic.get('subject')!='geometry' or topic.get('satOnly'):continue
            for index,family in enumerate(FAMILIES.get(topic['id'],())):
                for offset in (0,56,99):
                    q=generate(topic['id'],index*100+offset);before=copy.deepcopy(q);view=C.present(q)
                    if view is None:continue
                    with self.subTest(topic=topic['id'],family=family.__name__,offset=offset):
                        checked+=1;kinds.add(q['response']['kind']);topics.add(topic['id'])
                        self.assertEqual(q,before,'Display changes cannot mutate the generator/response/key')
                        self.assertLessEqual(len(view['prompt']),110)
                        self.assertEqual(view['fullPrompt'],q['prompt'])
                        expected=[s for s in C._sentences(q['prompt']) if s not in C._INPUT]
                        actual=[row['text'] for row in view['givens'] if row['label']!='Точность']
                        self.assertEqual(actual,expected)
                        if any('точн' in s.lower() for s in view.get('inputHelp',[])):
                            self.assertIn({'label':'Точность','text':'Сохрани точные значения там, где не задано округление.'},view['givens'])
                        self.assertLessEqual(len(view['givens']),28)
                        self.assertTrue(all(len(row['label'])<=160 and len(row['text'])<=4096 for row in view['givens']))
                        self.assertEqual(view.get('inputHelp',[]),[s for s in C._sentences(q['prompt']) if s in C._INPUT])
                        self.assertEqual(C.present(dict(q,answer='MUST NOT BE USED')),view)
        self.assertGreater(checked,450);self.assertGreater(len(kinds),20);self.assertGreater(len(topics),40)

    def test_new_unknown_condition_fails_closed_instead_of_disappearing(self):
        q=generate('g9-universal-circle-theorems',56)
        self.assertIsNotNone(C.present(q))
        for suffix in (' Дополнительно x>17.',' При этом d не равно r.',' Необходимо также сохранить касание в H.'):
            self.assertIsNone(C.present(dict(q,prompt=q['prompt']+suffix)))
        self.assertIsNone(C.present(dict(q,family='new_unreviewed_family')))
        self.assertIsNone(C.present(dict(q,response={'kind':'new_unreviewed_editor'})))

    def test_forbidden_circular_lemmas_and_strict_domains_stay_visible(self):
        cases=[('g9-pitot-converse-proof',56,('ЛЮБОГО строго выпуклого','Не предполагай эту окружность','каждого отдельного случая','AH>0,HD>0')),
               ('g9-universal-regular-polygon-proof',56,('произвольное целое n≥3','НЕ являются посылками','a>0,b любое','ВСЕ левые полуплоскости')),
               ('g8-universal-thales-proportions',56,('a>0,c≠0','теорема о подобии НЕ является посылкой','числовые подстановки'))]
        for topic,seed,phrases in cases:
            q=generate(topic,seed);view=C.present(q);self.assertIsNotNone(view,topic)
            visible=' '.join(row['text'] for row in view['givens'])
            for phrase in phrases:self.assertIn(phrase,visible)

    def test_word_problems_already_compact_specialists_and_invalid_inputs_stay_outside_scope(self):
        for q in ({},None,{'prompt':'A=B.','response':None},{'prompt':'A=B.','response':{'kind':'geometry_proof'},'family':'unknown'}):self.assertIsNone(C.present(q))
        for topic,seed in (('g8-authored-area-dissections',556),('g8-course-coordinates',656),('g9-authored-triangle-models',56)):
            if topic not in {t['id'] for t in TOPICS}:continue
            self.assertIsNone(C.present(generate(topic,seed)))
        q=generate('g9-universal-circle-theorems',56)
        self.assertIsNone(C.present(dict(q,lang='en')))
        self.assertIsNone(C.present(dict(q,satOnly=True)))


if __name__=='__main__':unittest.main()
