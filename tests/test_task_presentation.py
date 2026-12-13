"""Presentation changes preserve actual mathematics and never rewrite stories."""
import copy
import json
import re
import unittest

from backend import graph_curriculum as graphs
from backend import trig_identities_curriculum as trig
from backend import area_dissection_stage4 as area
from backend import circle_derivation_stage4 as circles
from backend import text_models_stage4 as stories
from backend import complete_grade8 as coordinates
from backend.curriculum import TOPICS,FAMILIES,generate
from backend.task_presentation import INPUT_SENTENCES,present


def generated(raw,family):
    return {'prompt':raw['ru'],'response':raw.get('response',{}),'family':family.__name__,
            'answer':raw.get('answer'),'seed':56,'solution':raw.get('solution')}


class TaskPresentation(unittest.TestCase):
    def test_all_two_hundred_recover_graphs_keep_exact_given_point(self):
        for family,label,noun in ((graphs.recover_line,'A','прямую'),(graphs.recover_parabola,'P','параболу')):
            for i in range(10):
                for j in range(10):
                    q=generated(family(i,j),family);before=copy.deepcopy(q);view=present(q)
                    self.assertEqual(q,before)
                    self.assertLess(len(view['prompt']),len(q['prompt']))
                    point=re.search(label+r'\([^)]+\)',q['prompt'])[0]
                    self.assertIn(point,view['prompt']);self.assertIn(noun,view['prompt']);self.assertIn('как на рисунке',view['prompt'])
                    self.assertEqual(re.findall(r'[−+-]?\d+(?:[.,]\d+)?',view['prompt']),re.findall(r'[−+-]?\d+(?:[.,]\d+)?',q['prompt']))
                    self.assertTrue(view['inputHelp'])
                    self.assertEqual(set(view),{'prompt','inputHelp'})
                    # No coefficients/vertex/formula are derived from the key.
                    q['answer']='DO_NOT_READ_SECRET_KEY';q['solution']=['DO_NOT_READ_SOLUTION']
                    self.assertEqual(present(q),view)

    def test_graph_unknown_or_extra_mathematical_condition_fails_closed(self):
        q=generated(graphs.recover_line(5,6),graphs.recover_line)
        for changed in (
            {**q,'prompt':q['prompt']+' Дополнительно x>7.'},
            {**q,'response':{**q['response'],'reference':None}},
            {**q,'family':'some_future_story'},
            {**q,'response':{**q['response'],'model':'parabola'}},
        ):self.assertEqual(present(changed),{'prompt':changed['prompt']})

    def test_proof_premises_source_domains_and_arguments_stay_visible(self):
        checked=0;seen=set()
        for family in trig.FAMILIES[trig.TOPIC_ID][19:]:
            for i in range(10):
                for j in range(10):
                    raw=family(i,j);q=generated(raw,family);before=copy.deepcopy(q);view=present(q)
                    self.assertEqual(q,before);self.assertEqual(view['fullPrompt'],q['prompt'])
                    self.assertEqual(view['prompt'],'Выведи формулу по шагам.')
                    data={row['label']:row['text'] for row in view['givens']};p=q['response']['proof'];mode=p['mode'];seen.add(mode)
                    self.assertEqual(data['Левая часть формулы'],q['response']['source'])
                    self.assertIn('A='+p['a'],data['Аргументы'])
                    if 'b' in p:self.assertIn('B='+p['b'],data['Аргументы'])
                    if q['response']['assumptions']!='all':self.assertIn(q['response']['assumptions'],data['Исходная область'])
                    visible=' '.join(data.values())
                    if mode=='chord':
                        for text in ('P(t)=(cos t;sin t)','sin²t+cos²t=1','квадрата расстояния','P(B)→(1;0)','P(A)→P(A−B)','Формула cos(A−B) заранее не дана'):
                            self.assertIn(text,visible)
                        self.assertNotIn('cos('+p['a']+')*cos('+p['b']+')+sin('+p['a']+')*sin('+p['b']+')',visible)
                    elif mode=='addition':
                        for text in ('cos(U−V)=cos(U)cos(V)+sin(U)sin(V)','Чётность cos','нечётность sin','cos(π/2−U)=sin(U)','sin(π/2−U)=cos(U)'):self.assertIn(text,visible)
                        if p['function']=='sin' and p['sign']==-1:self.assertIn('sin(U+V)=sin(U)cos(V)+cos(U)sin(V)',data['Уже доказано'])
                    elif mode=='double':
                        for text in ('sin(U+V)','cos(U+V)','sin²U+cos²U=1','V=U'):self.assertIn(text,visible)
                    elif mode=='half':
                        for text in ('cos(2t)=1−2sin²t=2cos²t−1','t=A/2','Квадрат половинной функции','Знак самой функции определяется отдельно'):self.assertIn(text,visible)
                    elif mode=='quotient':
                        for text in ('sin/cos суммы и разности','tan=sin/cos','cot=cos/sin','ненулевой'):self.assertIn(text,visible)
                    else:
                        for text in ('Q='+str(p['quarter'])+'·π/2','табличные значения четвертьоборотов','явными sin(Q), cos(Q)'):self.assertIn(text,visible)
                    poisoned={**q,'answer':'POISON_ANSWER','solution':['POISON_SOLUTION'],'hints':['POISON_HINT']}
                    self.assertEqual(present(poisoned),view)
                    self.assertEqual(view['inputHelp'],['Заполни все шаги и основания; одна конечная формула не является сданным выводом. Поля равенств требуют обе части со знаком =; поле ограничений — всю исходную ОДЗ или all.'])
                    checked+=1
        self.assertEqual(checked,600);self.assertEqual(seen,{'chord','addition','double','half','quotient','reduction'})
        q=generated(circles.rational_arc(2,4),circles.rational_arc);view=present(q)
        self.assertIn('В каждом равенстве вводится только левая часть, справа уже0.',view['inputHelp'])
        visible=view['prompt']+' '+' '.join(row['text'] for row in view.get('givens',[]))
        for fact in ('R=3r','r>0','5n','5m','n — произвольное положительное целое','от0 доn','2πR','πR²'):
            self.assertIn(fact,visible)

    def test_area_constraints_and_orthogonal_motion_are_not_hidden(self):
        checked=0
        for family in area.FAMILIES[area.TOPIC_ID]:
            for i in range(10):
                for j in range(10):
                    q=generated(family(i,j),family);before=copy.deepcopy(q);view=present(q)
                    self.assertEqual(q,before);self.assertEqual(view['fullPrompt'],q['prompt']);self.assertLess(len(view['prompt']),150)
                    data={row['label']:row['text'] for row in view['givens']};r=q['response'];mode=r['given']['mode']
                    self.assertIn('2–8 выпуклых частей',data['Разбиение']);self.assertIn('3–6 вершин',data['Разбиение']);self.assertIn('по порядку обхода',data['Разбиение'])
                    for text in ('без растяжения','матрица ортогональна'):self.assertIn(text,data['Движения'])
                    for text in ('Каждая исходная копия и итог','полностью','без пропусков','наложений внутренних областей','Общие границы допустимы'):self.assertIn(text,data['Покрытие'])
                    for key,label,prefix in (('source','Исходный контур','source'),('target','Итоговый контур','target')):
                        expected=', '.join((chr(65+k) if prefix=='source' else 'Q'+str(k+1))+'('+x+';'+y+')' for k,(x,y) in enumerate(r[key]))
                        self.assertEqual(data[label],expected)
                    self.assertIn('копии 0 и 1' if r['sourceCopies']==2 else 'копия 0',data['Копии'])
                    if mode=='rhombus':
                        self.assertIn('a,b>0 — полные диагонали',data['Общие переменные']);self.assertIn('любого ромба',data['Общие переменные'])
                        self.assertIn('Четыре диагональных треугольника',data['Обоснуй формулу']);self.assertIn('другое верное разбиение',data['Свои разрезы'])
                    elif mode in ('triangle','trapezoid','parallelogram_formula'):
                        for text in ('t∈R','внешнее основание высоты','a,b,h>0' if mode=='trapezoid' else 'a,h>0'):self.assertIn(text,data['Общие переменные'])
                        self.assertIn('не числовые размеры',data['В общем выводе'])
                        if r['sourceCopies']==2:
                            for text in ('полуповорот','вертикальные полосы ширины основания','целые периоды'):self.assertIn(text,data['Общее построение'])
                        else:self.assertIn('перпендикулярная высота',data['Обоснуй формулу'])
                    poisoned={**q,'answer':'POISON_ANSWER','solution':['POISON_SOLUTION']}
                    self.assertEqual(present(poisoned),view);checked+=1
        self.assertEqual(checked,700)

    def test_unknown_extra_conditions_are_never_hidden_in_compact_reference(self):
        for raw,family in ((trig.derive_quotient(1,2),trig.derive_quotient),(area.rhombus(5,6),area.rhombus)):
            q=generated(raw,family);q['prompt']+=' Дополнительно x>7.'
            view=present(q)
            self.assertNotIn('givens',view);self.assertNotIn('fullPrompt',view);self.assertIn('Дополнительно x>7.',view['prompt'])
        q=generated(area.rhombus(5,6),area.rhombus);q['response']['sourceCopies']=2
        self.assertNotIn('givens',present(q))
        q=generated(trig.derive_cos_difference(1,2),trig.derive_cos_difference);q['response']['proof']['mode']='future'
        self.assertNotIn('givens',present(q))

    def test_all_hundred_implicit_lines_keep_points_normal_and_scale(self):
        cases=set()
        for i in range(10):
            for j in range(10):
                q=generated(coordinates.implicit_line_general(i,j),coordinates.implicit_line_general);before=copy.deepcopy(q);view=present(q)
                self.assertEqual(q,before);self.assertEqual(view['fullPrompt'],q['prompt'])
                self.assertEqual(view['prompt'],'Составь уравнение ax+by+c=0.')
                data={row['label']:row['text'] for row in view['givens']};p=q['response']['source']
                for name in ('P','Q'):self.assertEqual(data['Точка '+name],name+'('+p[name][0]+';'+p[name][1]+')')
                self.assertIn('(a;b)≠(0;0)',data['Нормаль']);self.assertIn('ненулевой',data['Масштаб']);self.assertIn('отрицательный',data['Масштаб']);self.assertIn('Вертикальная',data['Вид прямой'])
                cases.add('vertical' if p['P'][0]==p['Q'][0] else 'horizontal' if p['P'][1]==p['Q'][1] else 'oblique')
                self.assertEqual(present({**q,'answer':'UNREADABLE_KEY','solution':['UNREADABLE_SOLUTION']}),view)
        self.assertEqual(cases,{'vertical','horizontal','oblique'})
        q=generated(coordinates.implicit_line_general(5,6),coordinates.implicit_line_general)
        for changed in ({**q,'prompt':q['prompt']+' Коэффициент a>0.'},{**q,'family':'future_implicit_problem'},{**q,'response':{**q['response'],'source':{'P':['0','0']}}}):
            self.assertEqual(present(changed),{'prompt':changed['prompt']})

    def test_word_models_and_english_sat_are_byte_for_byte_unchanged(self):
        for topic in TOPICS:
            if topic.get('satOnly'):
                for index,_ in enumerate(FAMILIES.get(topic['id'],())):
                    q=generate(topic['id'],index*100+56,'en');self.assertEqual(present(q,lang='en'),{'prompt':q['prompt']})
        for topic,families in stories.FAMILIES.items():
            for family in families:
                q=generated(family(5,6),family);self.assertEqual(present(q),{'prompt':q['prompt']})
        # Future prose using an existing editor is not covered by the closed list.
        text='Туристы прошли 12 км за 3 ч. Все числа и дроби вводи точно.'
        self.assertEqual(present({'prompt':text,'family':'future_word_problem','response':{'kind':'vector_geometry'}}),{'prompt':text})
        q=generated(trig.derive_quotient(1,2),trig.derive_quotient)
        self.assertEqual(present(q,lang='en'),{'prompt':q['prompt']})

    def test_representative_registry_is_lossless_except_reviewed_sentences(self):
        changed=set();kinds=set()
        for topic in TOPICS:
            for index,family in enumerate(FAMILIES.get(topic['id'],())):
                q=generate(topic['id'],index*100+56);before=copy.deepcopy(q);view=present(q)
                self.assertEqual(q,before);self.assertTrue(view['prompt'])
                json.dumps(view,ensure_ascii=False)
                if view['prompt']==q['prompt']:
                    self.assertNotIn('inputHelp',view);continue
                changed.add((topic['id'],family.__name__));kinds.add((q.get('response') or {}).get('kind','number'))
                if family.__name__ in ('recover_line','recover_parabola'):continue
                if 'fullPrompt' in view:
                    self.assertEqual(view['fullPrompt'],q['prompt'])
                    self.assertTrue(all(set(row)=={'label','text'} and isinstance(row['label'],str) and isinstance(row['text'],str) for row in view.get('givens',[])))
                    if 'system' in view:self.assertTrue(all(isinstance(part,str) and part for part in view['system']))
                    continue
                remaining=q['prompt']
                for moved in view['inputHelp']:
                    self.assertIn(moved,INPUT_SENTENCES)
                    self.assertEqual(remaining.count(moved),1)
                    remaining=remaining.replace(moved,'',1)
                self.assertEqual(view['prompt'],' '.join(remaining.split()))
                # Every mathematical token outside the explicit editor sentence
                # is retained; no length cap cuts off an equation or hypothesis.
                self.assertEqual(re.findall(r'\S+',view['prompt']),re.findall(r'\S+',remaining))
        self.assertGreaterEqual(len(changed),100)
        self.assertTrue({'graph','area_dissection','trig_derivation','trig_identity','vector_proof'}<=kinds)

    def test_unknown_invalid_and_embedded_instructions_do_not_gain_help(self):
        for q in ({},{'prompt':17},{'prompt':'Как решить?','response':[]},{'prompt':'sin x = cos y.','response':{'kind':'unknown'}}):
            view=present(q);self.assertNotIn('inputHelp',view)
        sentence='Все числа и дроби вводи точно.'
        for text in ('«'+sentence+'» — цитата.','Дано: '+sentence+' '+sentence,'Дано: x>0. '+sentence+'изменено.'):
            q={'prompt':text,'family':'basis_coefficients','response':{'kind':'vector_geometry'}}
            self.assertEqual(present(q),{'prompt':text})


if __name__=='__main__':unittest.main()
