"""Short wording must retain grade-nine data, domain and exactness conventions."""
import copy
import unittest

from backend import trig_identities_curriculum as T, unit_circle_stage4 as U
from backend import trig_properties_stage4 as P, proof_and_models as I
from backend import induction_extended_curriculum as E, plane_regions_stage4 as R
from backend import numeric_stage4 as N, complete_grade9 as C
from backend import geometric_probability_stage4 as G, text_models_stage4 as M
from backend.compact_algebra9_tasks import present


def fixture(family,i,j):
    q=family(i,j)
    return {'prompt':q['ru'],'family':family.__name__,'response':q.get('response',{}),'answer':q['answer'],'hints':q['hints'],'solution':q['solution']}


class CompactAlgebra9(unittest.TestCase):
    def test_all_trig_transformations_retain_source_form_arguments_and_domain(self):
        count=0
        for family in T.FAMILIES[T.TOPIC_ID][:19]:
            for i in range(10):
                for j in range(10):
                    q=fixture(family,i,j);before=copy.deepcopy(q);out=present(q)
                    self.assertIsNotNone(out,(family.__name__,i,j));count+=1
                    self.assertEqual(q,before);self.assertEqual(out['fullPrompt'],q['prompt'])
                    self.assertLess(len(out['prompt']),60)
                    rows={r['label']:r['text'] for r in out['givens']}
                    r=q['response']
                    if r['kind']=='radical':
                        self.assertIn('cos(α)=',rows['Дано']);self.assertIn('открытый',rows['Половинный угол'])
                        self.assertIn('точное',out['prompt'])
                    else:
                        self.assertEqual(rows['Выражение'],r['source'])
                        self.assertIn('все исходные ограничения',rows['Область'])
                        if r.get('assumptions'):self.assertEqual(rows['Дано'],r['assumptions'])
                        if r.get('allowed_arguments'):self.assertEqual(rows['Аргументы ответа'],'; '.join(r['allowed_arguments']))
                        if r['form']=='reduced':self.assertIn('без π-сдвига',rows['В ответе'])
                        if r['form']=='polynomial':self.assertIn('Без tan/cot',rows['В ответе'])
        self.assertEqual(count,1900)

    def test_unit_circle_preserves_angle_point_quadrant_precision_and_signed_remainder(self):
        count=0;axis=False
        for family in U.FAMILIES[U.TOPIC_ID]:
            for i in range(10):
                for j in range(10):
                    q=fixture(family,i,j);out=present(q);self.assertIsNotNone(out,(family.__name__,i,j));count+=1
                    text=' '.join(row['text'] for row in out['givens'])
                    self.assertEqual(out['fullPrompt'],q['prompt']);self.assertLess(len(out['prompt']),60)
                    self.assertIn('неопределённая функция — ∅',text)
                    if q['response']['mode']=='angle':
                        self.assertIn('|остаток|<2π',text);self.assertIn('того же знака',text)
                        given=q['response']['given'];self.assertIn(given['angle'],text)
                    else:
                        self.assertIn('0≤θ<360°',text);self.assertIn('0.01°',text);self.assertIn('через x,y',text)
                        if family==U.point_values:
                            for v in q['response']['given']['point']:self.assertIn(v,text)
                        else:
                            loc=q['response']['given']['location'];axis|=loc in ('px','nx','py','ny')
                            if q['response']['given']['value']=='∅':
                                self.assertIn('не определена',text)
        self.assertEqual(count,400);self.assertTrue(axis)
        raw=U.task('function',{'function':'tan','value':'∅','factor':'1','location':'py'},'Известно 1·tanθ=∅ и положение конечной точки: Положительная полуось y. Запись означает, что tanθ не определена; множитель этого не меняет. Восстанови точку на единичной окружности.')
        out=present({'prompt':raw['ru'],'family':'from_function','response':raw['response']})
        self.assertIsNotNone(out);self.assertIn('tanθ не определена',' '.join(r['text'] for r in out['givens']))

    def test_trig_properties_keep_full_periodic_sets_poles_endpoints_and_units(self):
        for family in P.FAMILIES[P.TOPIC_ID]:
            for i,j in ((0,0),(5,6),(9,9)):
                q=fixture(family,i,j);out=present(q);self.assertIsNotNone(out)
                self.assertEqual(out['fullPrompt'],q['prompt']);rows={r['label']:r['text'] for r in out['givens']}
                self.assertIn('k∈Z',rows['Периодичность']);self.assertIn('полюса исключены',rows['Границы'])
                self.assertIn('минимальный положительный шаг',rows['Нули и полюса']);self.assertIn('в единицах π',rows['Единицы'])
                self.assertEqual(out['prompt'],q['prompt'].split(' Все угловые',1)[0].replace('Полностью исследуй','Исследуй',1))

    def test_induction_preserves_theorem_scope_witness_and_shift(self):
        for module in (I,E):
            for families in module.FAMILIES.values():
                for family in families:
                    for i,j in ((0,0),(5,6),(9,9)):
                        q=fixture(family,i,j);out=present(q);self.assertIsNotNone(out,(family.__name__,i,j))
                        self.assertEqual(out['fullPrompt'],q['prompt'])
                        text=out['prompt']+' '+' '.join(row['text'] for row in out['givens'])
                        if q['response']['kind']=='induction_extended':
                            if q['response']['given']['mode']=='divisibility':
                                self.assertIn('k∈Z',text);self.assertIn('отрицательные',text)
                            else:
                                self.assertIn('t≥0',text);self.assertIn('коэффициенты разности',text);self.assertIn('x=n',text)
                        else:
                            self.assertEqual(out['prompt'],q['prompt'].split(' Докажи утверждение индукцией.',1)[0])
                            self.assertIn('x означает n',text)

    def test_whole_regions_and_projection_preserve_every_inequality(self):
        for family in R.FAMILIES[R.TOPIC_ID]:
            for i,j in ((0,0),(5,6),(9,9)):
                q=fixture(family,i,j);out=present(q);self.assertIsNotNone(out)
                original=q['prompt'].split(' Самостоятельно задай ВСЕ границы',1)[0]
                if family.__name__ in ('single_parabola','single_circle'):
                    from tests.test_compact_system_tasks import evaluate
                    import re
                    old=original[len('Изобрази всю область '):].rstrip('.')
                    new=out['prompt'][len('Изобрази область '):].rstrip('.')
                    old_parts=re.split(r'\s*([<>≤≥]=?)\s*',old)
                    new_parts=re.split(r'\s*([<>≤≥]=?)\s*',new)
                    self.assertEqual(old_parts[1],new_parts[1])
                    for x,y in ((-7.1,2.3),(.17,.43),(4.3,-2.7)):
                        for a,b in zip(old_parts[::2],new_parts[::2]):self.assertAlmostEqual(evaluate(a,x,y),evaluate(b,x,y),places=8)
                else:self.assertEqual(out['prompt'],original)
                self.assertIn('всю точную проекцию',out['givens'][0]['text'])
                self.assertIn('не ограничивает',out['givens'][0]['text'])

    def test_composite_sequence_data_and_all_requested_indices_remain_visible(self):
        families=(N.binomial_term_properties,N.recursive_sequence,N.explicit_sequence_increment,N.verbal_sequence_formula,N.arithmetic_recursive_formula)
        count=0
        for family in families:
            for i in range(10):
                for j in range(10):
                    q=fixture(family,i,j);out=present(q);self.assertIsNotNone(out,(family.__name__,i,j));count+=1
                    self.assertEqual(out['fullPrompt'],q['prompt']);self.assertLess(len(out['prompt']),70)
                    visible=out['prompt']+' '+' '.join(row['text'] for row in out.get('givens',[]))
                    if family==N.binomial_term_properties:
                        given=q['prompt'].split(' найди коэффициент',1)[0].removeprefix('Для ')
                        self.assertIn(given,visible);self.assertIn('чередующаяся сумма P(−1)',visible)
                    elif family==N.recursive_sequence:
                        self.assertIn(q['prompt'].split(' для всех натуральных',1)[0].removeprefix('Последовательность задана '),visible)
                        for term in ('a₂','a₃','a₄','a₅'):self.assertIn(term,visible)
                    elif family==N.explicit_sequence_increment:
                        self.assertIn(q['prompt'].split('. Запиши',1)[0].removeprefix('Для всех n≥1 дано '),visible)
                        self.assertIn('aₙ₊₁−aₙ',visible);self.assertIn('n≥1',visible);self.assertIn('x=n',visible)
                    elif family==N.verbal_sequence_formula:
                        rule=q['prompt'].split('«',1)[1].split('»',1)[0];self.assertIn(rule,visible)
                        target=q['prompt'].split('член с номером ',1)[1].split(';',1)[0];self.assertIn('a_'+target,visible)
                        self.assertIn('x=n',visible)
                    else:
                        data=q['prompt'].split(': ',1)[1].split('. Перейди',1)[0];self.assertIn(data,visible)
                        target=q['prompt'].split('и найди a_',1)[1].split('.',1)[0];self.assertIn('a_'+target,visible)
                        self.assertIn('n≥1',visible);self.assertIn('x=n',visible)
        self.assertEqual(count,500)

    def test_edited_unknown_condition_and_hidden_answer_are_not_used(self):
        class Protected(dict):
            def get(self,key,*args):
                if key in ('answer','solution','hints'):raise AssertionError('Hidden result read')
                return super().get(key,*args)
        families=[T.tangent_addition,U.from_function,P.sine,I.linear_sum,E.power_difference,R.single_circle,N.binomial_expansion,C.binomial_full,G.disk_annulus,M.work_system]
        for family in families:
            q=fixture(family,5,6);self.assertIsNotNone(present(Protected(q)),family.__name__)
            modified={**q,'prompt':q['prompt']+' Дополнительно: x>0.'}
            self.assertIsNone(present(modified),family.__name__)
        self.assertIsNone(present({'prompt':'Anything','family':'unknown','response':{'kind':'function'}}))

    def test_story_premises_are_unchanged_but_editor_boilerplate_is_closed(self):
        count=0
        for family in (*G.FAMILIES[G.TOPIC_ID],M.rectangle_system,M.work_system):
            for i in range(10):
                for j in range(10):
                    q=fixture(family,i,j);before=copy.deepcopy(q);out=present(q)
                    self.assertIsNotNone(out,(family.__name__,i,j));count+=1
                    self.assertEqual(q,before);self.assertEqual(out['fullPrompt'],q['prompt'])
                    self.assertTrue(q['prompt'].startswith(out['prompt']))
                    text=out['prompt']+' '+' '.join(row['text'] for row in out['givens'])
                    for instruction in ('Введи','введи','вводи','вводить','перенеси всё влево'):
                        self.assertNotIn(instruction,text)
                    if family in (M.rectangle_system,M.work_system):
                        self.assertEqual(out['prompt'],q['prompt'].split(' Самостоятельно составь',1)[0])
                        for requirement in ('Все связи','физические области','единицы','многочленная форма'):self.assertIn(requirement,text)
                    else:
                        self.assertIn('равномерно',text);self.assertIn('точную вероятность',text)
                        self.assertIn('Их мера равна нулю',text)
                        if family in (G.disk_annulus,G.disk_sector):self.assertIn('площади, делённые на π',text)
                        if family==G.similar_triangle:self.assertIn('Площади в м²',text)
        self.assertEqual(count,600)


if __name__=='__main__':unittest.main()
