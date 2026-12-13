"""Known entry prose may move; mathematical requirements remain visible."""
import copy
import unittest
from backend.curriculum import TOPICS,generate
from backend.compact_input_wording import finish,_RULES
from backend.task_presentation import present


class CompactInputWording(unittest.TestCase):
    def test_scoped_families_all_sampled_without_mutation_or_answer_access(self):
        seen=set()
        for topic in TOPICS:
            if topic.get('satOnly'):continue
            for index in range(topic['families']):
                for offset in (0,56,99):
                    q=generate(topic['id'],index*100+offset)
                    key=((q.get('response') or {}).get('kind','number'),q['family'])
                    if key not in _RULES and key[0]!='circle_derivation':continue
                    before=copy.deepcopy(q);view=present(q);self.assertEqual(q,before)
                    self.assertNotIn('answer',view);self.assertNotIn('solution',view)
                    text=view['prompt']+' '+ ' '.join(r['text'] for r in view.get('givens',[]))
                    for old,_ in _RULES.get(key,()):self.assertNotIn(old,text)
                    if 'fullPrompt' in view:self.assertEqual(view['fullPrompt'],q['prompt'])
                    seen.add(key)
        self.assertTrue(set(_RULES)<=seen,set(_RULES)-seen)

    def test_exact_requirements_and_future_conditions_not_hidden(self):
        for key,rules in _RULES.items():
            for old,new in rules:
                q={'family':key[1],'response':{'kind':key[0]},'prompt':old+' При x>0 и y<7.'}
                shown=finish(q,{'prompt':q['prompt']})
                self.assertIn('При x>0 и y<7.',shown['prompt'])
                self.assertIn(new,shown['prompt']);self.assertEqual(shown['fullPrompt'],q['prompt'])
        q={'family':'real_area','response':{'kind':'circle_derivation'},'prompt':'Введи нижнюю/верхнюю границы x после умножения на положительное 7n и обе угловые границы.'}
        text=finish(q,{'prompt':q['prompt']})['prompt']
        self.assertIn('положительное 7n',text);self.assertIn('обе угловые границы',text)

    def test_language_unknown_and_invalid_data_fall_back(self):
        q={'family':'circle_arc','prompt':_RULES['number','circle_arc'][0][0]}
        self.assertEqual(present(q,lang='en'),{'prompt':q['prompt']})
        for response in ('bad',[],None):
            unknown={**q,'family':'new_family','response':response}
            self.assertEqual(present(unknown),{'prompt':q['prompt']})
        self.assertEqual(present({'response':{}}),{'prompt':''})

    def test_numeric_prefixes_keep_meaning_without_format_prose(self):
        for kind,family,prefix in (('expression','parallel_axiom','y ='),('number','circle_arc','k =')):
            q={'family':family,'response':{'kind':kind},'prompt':_RULES[kind,family][0][0]}
            self.assertEqual(finish(q,{'prompt':q['prompt']})['answerPrefix'],prefix)


if __name__=='__main__':unittest.main()
