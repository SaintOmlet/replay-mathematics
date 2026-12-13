"""Final reviewed editor-language cleanup; mathematical facts are retained."""
import re


_EXACT_COORDINATES='Все координаты вводи точно, например sqrt(3)/2; рисунок приближён, проверка точная.'
_GENERAL_POLYGON='Укажи три номера каждой части через запятую, части через ;.'
_MOTION='Введи ВСЕ восемь координат A′,B′,C′,D′ с соответствием вершин.'
_RULES={
 ('expression','parallel_axiom'):[('Введите правую часть её уравнения y=… .','')],
 ('perpendicular_certificate','existence'):[('В ответах вводи многочленные числители отдельно, не дроби с переменными в знаменателе.','Числители — многочлены; переменные в знаменателе недопустимы.')],
 ('incidence_construction','intersections'):[('Введи уравнение AB.','Найди уравнение AB.')],
 ('compass_construction','triangle_sss'):[('Введи три вершины и все три построенные стороны в их циклическом порядке.','Построй три вершины и три стороны в циклическом порядке.')],
 ('compass_division_program','general_division'):[('Для P_k вводи два числителя при уже заданном знаменателе n.','Координаты P_k: два числителя и общий знаменатель n.')],
 ('vector_geometry','common_origin_angle'):[('Угол округли до0.01° обычным правилом; остальные числа вводи точно.','Угол — до 0.01°, остальные значения — точно.')],
 ('vector_geometry','vector_operations'):[('Введи все шесть компонент и все шесть координат концов S,T,W.','Найди все компоненты результатов и координаты концов S,T,W.')],
 ('vector_geometry','basis_coefficients'):[('Введи САМИ ОБА коэффициента λ и μ, а не их сумму.','Найди оба коэффициента λ и μ.')],
 ('number','circle_arc'):[('Длину дуги запишите как kπ и введите k.','Найди k, если длина дуги равна kπ.')],
}
for _family in ('median','altitude','bisector','perp_bisector','midline','all_altitudes'):
    _RULES['triangle_construction',_family]=[(_EXACT_COORDINATES,'Координаты — точные; рисунок приближён.')]
for _family in ('copy','isometry'):
    _RULES['layoff_construction',_family]=[('Введи обе точные координаты P и изменение обхода.','Найди точные координаты P и изменение обхода.')]
for _family in ('convex_triangle','convex_polygon','concave_arrow','concave_notch'):
    _RULES['polygon_angle_proof',_family]=[(_GENERAL_POLYGON,'Для каждой треугольной части нужны три номера вершин.')]
for _family in ('arbitrary_rotation','two_centers','rotation_reflection','translation_rotation','translation_only','homothety_rotation','full_composition'):
    _RULES['figure_motion',_family]=[(_MOTION,'Найди координаты A′,B′,C′,D′, сохраняя соответствие вершин.')]
for _family in ('regular3','regular4','regular5','regular6','regular8'):
    _RULES['compass_construction',_family]=[('Координаты вводи точно с sqrt; выбирать готовый многоугольник нельзя.','Построй многоугольник самостоятельно; координаты — точные.')]
for _family in ('river','roads','survey'):
    _RULES['triangle_model',_family]=[('В моделях вводи только левую часть, справа уже0.',''),('Корни и дроби вводи точно.','Значения — точные.')]

# Lowercase occurrences include mathematical construction verbs as well as
# editor instructions. Keep the former as actions, never as hidden premises.
_RULES['geometry_proof','median']=[('Самостоятельно введи середину M и удвоение CM до D;','Построй середину M и удвоение CM до D;')]
_RULES['geometry_proof','triangle_sum']=[('Самостоятельно введи параллельную через одну из вершин','Построй параллельную через одну из вершин')]
for _family in ('statement_parts','false_converse'):
    _RULES['geometry_proof',_family]=[('Если обращение ложно, введи свой выпуклый координатный контрпример:','Если обращение ложно, построй выпуклый координатный контрпример:')]
_RULES['locus_certificate','angle_bisector']=[('В полях квадратов введи ЧИСЛИТЕЛИ, отдельно общий положительный знаменатель; D — разность числителей.','Квадраты расстояний имеют общий положительный знаменатель; D — разность числителей.')]
_RULES['incidence_construction','construct_line']=[('введи три коэффициента ax+by+c=0.','найди три коэффициента ax+by+c=0.')]
_RULES['incidence_construction','intersections'].append(('иначе введи ∅ в обеих координатах X.','иначе точки X нет.'))
_RULES['incidence_construction','parallel']=[('введи её уравнение ax+by+c=0 и свою вторую точку D, отличную от C.','найди её уравнение ax+by+c=0 и вторую точку D, отличную от C.')]
_RULES['incidence_construction','separation']=[('иначе введи ∅ в обеих координатах T.','иначе точки T нет.')]
_RULES['layoff_construction','length']=[('и введи длину AP.','и найди длину AP.'),('Корни записывай через sqrt; точка позади A не подходит.','Точка позади A не подходит; длина — точная.')]
for _family in ('angle','measure_angles'):
    _RULES['layoff_construction',_family]=[('и введи меру исходного угла до 0.01°.','и найди меру исходного угла до 0.01°.')]
_RULES['pair','midpoint_fractional']=[('Вводи точные дроби, не сумму координат.','Найди обе координаты точно.')]
for _family in ('translation','reflection_vertical','reflection_diagonal','rotation','glide_composition','rotate_then_translate','homothety'):
    _RULES['function',_family]=[('; введи обе координаты каждой.','.'),('Предпросмотр соединит только твои вершины.','')]
for _family in ('arbitrary_rotation','two_centers','rotation_reflection','translation_rotation','translation_only','homothety_rotation','full_composition'):
    _RULES['figure_motion',_family].extend([('Множитель площади введи точно, без округления.','Множитель площади — точно, без округления.'),('Предпросмотр строится только по твоим координатам; малое расхождение длин после округления допустимо.','Малое расхождение длин после округления допустимо.')])
_RULES['vector_geometry','common_origin_angle'].append(('введи ∅ и выбери соответствующие пункты.','укажи, что угол не определён.'))
for _family in ('real_area','real_arc'):
    _RULES['circle_derivation',_family]=[('В conclusion введи разность x и предполагаемой общей формулы.','conclusion — разность x и предполагаемой общей формулы.')]
for _family in ('sides','area','inradius','inscribed'):
    _RULES['triangle_metrics',_family]=[('При невозможности выбери «нет» и во всех четырёх числовых полях введи ∅.','Определи, существует ли такой треугольник.')]
_RULES['pair','empirical_geometric']=[('Ответ частота;вероятность.','')]
for _family in ('polygon_sums','opposite_sides','opposite_angles','diagonal_halves','criterion_sides','criterion_pair','criterion_diagonals','criterion_angles','rectangle_diagonals','rectangle_one_right','rhombus_adjacent','rhombus_perpendicular','rhombus_bisector','square_rectangle','square_rhombus'):
    _RULES['geometry_proof',_family]=[('Все шаги и коэффициенты пиши самостоятельно.','')]


def finish(question,view):
    response=question.get('response') or {}
    if not isinstance(response,dict) or not isinstance(question.get('prompt'),str):return view
    kind=response.get('kind','number');family=question.get('family')
    rules=list(_RULES.get((kind,family),()))
    if kind=='circle_derivation' and family in ('real_area','real_arc'):
        # The positive multiplier is a mathematical condition, so keep it.
        sources=[view['prompt']]+[r['text'] for r in view.get('givens',[])]
        for source in sources:
            for match in re.finditer(r'Введи нижнюю/верхнюю границы x после умножения на положительное (\d+)n и обе угловые границы\.',source):
                rules.append((match[0],'Найди обе границы x после умножения на положительное '+match[1]+'n и обе угловые границы.'))
    # A display-only variant counter carries no mathematical given.
    if rules:
        for source in [view['prompt']]+[r['text'] for r in view.get('givens',[])]:
            rules.extend((match[0],'') for match in re.finditer(r'(?<!\S)Вариант №\d+\.(?=\s|$)',source))
    if not rules:return view
    changed=False;moved=[]
    def clean(text):
        nonlocal changed
        for old,new in rules:
            if old in text:
                text=text.replace(old,new);changed=True;moved.append(old)
        return ' '.join(text.split())
    result=dict(view);result['prompt']=clean(view['prompt'])
    if 'givens' in view:
        result['givens']=[{'label':r['label'],'text':clean(r['text'])} for r in view['givens']]
        result['givens']=[r for r in result['givens'] if r['text']]
    if not changed:return view
    result['fullPrompt']=question['prompt']
    result['inputHelp']=list(dict.fromkeys([*view.get('inputHelp',[]),*moved]))
    if (kind,family)==('expression','parallel_axiom'):result['answerPrefix']='y ='
    if (kind,family)==('number','circle_arc'):result['answerPrefix']='k ='
    return result
