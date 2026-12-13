"""Display-only task wording: keep givens, move known editor instructions.

Generators and grading retain their original prompt, answer and seed. This is
deliberately a closed list of exact interface sentences, not a summarizer or a
general rule that deletes sentences containing "enter" or "show".
"""
import re


# These are sentences copied from known structured editors. Mathematical
# premises, domains, inequalities, construction rules and required conclusions
# are not selected by keywords and are never shortened or truncated.
INPUT_SENTENCES=(
    'В уравнении вводится только L без «=0».',
    'В ответах вводи многочленные числители отдельно, не дроби с переменными в знаменателе.',
    'Вводи многочлены полностью через заданные формальные координаты, без равенств, деления на переменные и их неположительных степеней.',
    'Корни вводи как sqrt(3); проверка точная, не по рисунку.',
    'Координаты пересечений вводи точно, например sqrt(5).',
    'Вершины вводи точными рациональными координатами x;y через | или по строкам.',
    'Чертёж показывает только твои части, не оценивая правильность.',
    'Вводи многочлены от a,b,c,u,v; числовые дроби допустимы.',
    'Вводи левые многочленные части без знака равенства, умножение через *, степени через ^; деление на переменные и неположительные степени переменных запрещены.',
    'В proof вводи только левые многочленные части равенств с нулём и свои множители.',
    'Все числа и дроби вводи точно.',
    'В каждом равенстве вводится только левая часть, справа уже0.',
    'Для длин и площадей вводятся коэффициенты при π, а в triangle — сама площадь.',
    'В полях равенств вводи только левую часть, справа0.',
    'Схематический числовой рисунок не является доказательством общего утверждения; проверяется этот ограниченный универсальный сертификат, а не свободный текст.',
    'Вводи собственные многочлены, * для умножения, ^ для степени.',
    'Вводи многочлены, умножение через*, степень через^; знаменатели формул указывай отдельными полями.',
    'В равенствах вводи левую часть, справа0.',
    'Введи выражение и ВСЕ исходные ограничения sin(...)!=0;cos(...)!=0; если исключений нет — all.',
    'Заполни все шаги и основания; одна конечная формула не является сданным выводом.',
    'Поля равенств требуют обе части со знаком =; поле ограничений — всю исходную ОДЗ или all.',
    'Все угловые границы, периоды и фазы вводи коэффициентами при π: вместо π/2 пиши 1/2.',
    'Множество значений вводится обычными числами.',
    'Заполни все шаги своим выражением. dot(u,v) означает скалярное произведение; обычное u*v запрещено.',
)

# Match actual reviewed family names as well as the editor kind. A future
# narrative task that happens to use the same widget is unchanged until reviewed.
_KNOWN_FAMILIES={
    'locus_certificate':frozenset(('angle_bisector','bisector','chord_bisect','chord_perpendicular','circle')),
    'perpendicular_certificate':frozenset(('existence','oblique_identity','uniqueness')),
    'compass_construction':frozenset(('angle_bisector','angle_cosine','angle_cotangent','angle_sine','angle_tangent','copy_angle','divide_segment','midpoint','perp_bisector','perp_off','perp_on','proportional_length','triangle_asa','triangle_sas','triangle_sss')),
    'area_dissection':frozenset(('concave_l','parallelogram','parallelogram_formula','rectangle_rearrange','rhombus','trapezoid','triangle')),
    'center_concurrency':frozenset(('altitudes','angle_bisectors','bisector_ratio','medians','perpendicular_bisectors')),
    'proportional_certificate':frozenset(('equal_crossing','equal_parallel','equal_rays','ratio_beyond','ratio_inner','ratio_opposite','trapezoid_midline','triangle_midline')),
    'polygon_angle_proof':frozenset(('concave_arrow','concave_notch','convex_polygon','convex_triangle')),
    'vector_geometry':frozenset(('basis_coefficients',)),
    'circle_derivation':frozenset(('boundaries','rational_arc','rational_area')),
    'circle_theorem':frozenset(('angle_diameter','angle_inside','angle_outside_a','angle_outside_c','chords','contacts','cyclic_necessary','cyclic_sufficient','secants','tangent_necessary','tangent_sufficient')),
    'pitot_converse_proof':frozenset(('converse',)),
    'regular_polygon_proof':frozenset(('whole_system',)),
    'trig_identity':frozenset(('cosine_addition','cotangent_addition','cotangent_double','cotangent_half','double_angle','half_angle_squared','product_to_sum','rational_cancellation','reduction_all','sine_addition','sum_to_product_cosine','sum_to_product_sine','tangent_addition','tangent_double','tangent_half')),
    'trig_derivation':frozenset(('derive_addition','derive_cos_difference','derive_double','derive_half','derive_quotient','derive_reduction')),
    'trig_properties':frozenset(('cosine','cotangent','sine','tangent')),
    'vector_proof':frozenset(('commutative','distributive','homogeneity','isosceles','medians','midline','parallelogram','positive','rhombus','thales')),
}
STRUCTURED_KINDS=frozenset(_KNOWN_FAMILIES)

WORD_FAMILIES=frozenset({
    'cost_equation','cost_budget','meeting','rectangle','joint_work','projectile',
    'rectangle_system','work_system','river','roads','survey','survey_sas',
    'survey_asa','area_model','maximum_area','trip_speed','fill_tank',
    'rectangle_length','rectangle_model','positive_numbers','text_equation',
    'scientific_model','arithmetic_budget','geometric_bounces',
})

_NUMBER=r'[−+-]?\d+(?:[.,]\d+)?'
_POINT=rf'({_NUMBER});({_NUMBER})'
_LINE=re.compile(
    rf'Восстанови заданную на рисунке прямую\. Контрольная точка A\({_POINT}\) принадлежит заданному графику\. Совмести свой график с заданным\.'
)
_PARABOLA=re.compile(
    rf'Восстанови заданную параболу по рисунку\. Точка P\({_POINT}\) принадлежит заданному графику\. Прочитай вершину и используй точку P для проверки растяжения\.'
)

_TRIG_FAMILIES={
    'derive_cos_difference':'chord','derive_addition':'addition',
    'derive_double':'double','derive_half':'half','derive_quotient':'quotient',
    'derive_reduction':'reduction',
}
_TRIG_PREMISES={
    'chord':'Пусть P(t)=(cos(t),sin(t)) на единичной окружности. Разрешены sin²t+cos²t=1 и формула квадрата расстояния. Общий поворот обеих точек на −B сохраняет расстояние: P(B) переходит в (1,0), P(A) — в P(A−B). Формула cos(A−B) ещё НЕ дана; выведи её сравнением двух выражений квадрата одной хорды.',
    'addition':'Уже доказано cos(U−V)=cos(U)cos(V)+sin(U)sin(V). Разрешены чётность cos, нечётность sin и геометрические софункции четвертьоборота: cos(π/2−U)=sin(U), sin(π/2−U)=cos(U). Самостоятельно подставь требуемые аргументы, затем примени соответствующее свойство.',
    'double':'Разрешены ранее доказанные формулы sin(U+V),cos(U+V) и sin²U+cos²U=1. Выведи двойной угол подстановкой V=U, затем самостоятельно упрости результат.',
    'half':'Уже доказано cos(2t)=1−2sin²t=2cos²t−1. Замени t на A/2, запиши полное полученное равенство и изолируй квадрат нужной функции. Это вывод квадрата; знак самой функции в отдельной задаче определяется четвертью A/2.',
    'quotient':'Разрешены уже доказанные sin/cos суммы/разности и определения tan=sin/cos,cot=cos/sin. Сначала раскрой числитель и знаменатель, затем раздели их на ненулевой cos(A)cos(B) или sin(A)sin(B). Нужны собственные промежуточные выражения и основания каждого перехода.',
    'reduction':'Разрешены ранее доказанные sin/cos суммы, чётность cos, нечётность sin и табличные значения на четвертьоборотах. Сначала запиши подстановку в ОБЕ формулы суммы, сохраняя sin и cos постоянного четвертьоборота явно. Затем вычисли постоянные функции, устрани знак A и собери исходную функцию из двух полученных выражений.',
}
_TRIG_INPUT='Заполни все шаги и основания; одна конечная формула не является сданным выводом. Поля равенств требуют обе части со знаком =; поле ограничений — всю исходную ОДЗ или all.'

_AREA_CONTENT={
    'triangle':'Используй ДВЕ отдельные одинаковые исходные фигуры (копии0 и1). Сам разрежь каждую и собери указанный прямоугольник, не растягивая частей. В общем выводе A(0;0),B(a;0),C(t;h), a,h>0; t — ЛЮБОЕ действительное число, включая внешнее основание высоты. Построй вторую копию полуповоротом, получи параллелограмм и переведи его вертикальные полосы ширины основания на целые периоды в прямоугольник. В полях вывода используй формальные a,h,t, а не числовые координаты этой задачи. ',
    'trapezoid':'Используй ДВЕ отдельные одинаковые исходные фигуры (копии0 и1). Сам разрежь каждую и собери указанный прямоугольник, не растягивая частей. В общем выводе A(0;0),B(a;0),C(t+b;h),D(t;h), a,b,h>0; t — ЛЮБОЕ действительное число, включая внешнее основание высоты. Построй вторую копию полуповоротом, получи параллелограмм и переведи его вертикальные полосы ширины основания на целые периоды в прямоугольник. В полях вывода используй формальные a,b,h,t, а не числовые координаты этой задачи. ',
    'rhombus':'Используй ОДИН ромб (копия0). Сам разрежь его и собери данный прямоугольник движениями частей. В ОБЩЕМ выводе a,b>0 — полные диагонали любого ромба, не числовые координаты этой задачи. Самостоятельно запиши половины диагоналей, площадь одного из четырёх треугольников от диагоналей, их число, обе стороны прямоугольника и обе площади. Можно предъявить другое верное разбиение, но общий вывод по диагоналям обоснуй отдельно. ',
    'parallelogram_formula':'Используй ОДИН параллелограмм (копия0). Сам разрежь его и собери указанный прямоугольник. В ОБЩЕМ выводе A(0,0),B(a,0),C(t+a,h),D(t,h), a,h>0; t — любое действительное число, включая внешнюю высоту. Запиши основание и перпендикулярную высоту, основание перпендикуляра, период переноса полос и общий вывод площади через a,h,t, не подставляя числовые размеры. ',
    'parallelogram':'Используй ОДНУ исходную фигуру (копия0). Разрежь её на собственные части и собери итоговую. Затем примени свойства площади; равенство двух чисел не доказывает допустимость показанных разрезов. ',
    'rectangle_rearrange':'Используй ОДНУ исходную фигуру (копия0). Разрежь её на собственные части и собери итоговую. Затем примени свойства площади; равенство двух чисел не доказывает допустимость показанных разрезов. ',
    'concave_l':'Используй ОДНУ исходную фигуру (копия0). Разрежь её на собственные части и собери итоговую. Затем примени свойства площади; равенство двух чисел не доказывает допустимость показанных разрезов. ',
}
_AREA_INPUT='Нужно от2до8 выпуклых частей, у каждой3–6 вершин по порядку обхода. Вершины вводи точными рациональными координатами x;y через | или по строкам. Для каждой части задай движение (x′=a·x+b·y+tx, y′=c·x+d·y+ty); матрица должна быть ортогональной. Проверяются покрытие КАЖДОЙ исходной копии, отсутствие наложений и полное покрытие итога, а не только сумма площадей. Границы соседних частей могут совпадать. Чертёж показывает только твои части, не оценивая правильность.'
_COORDINATE=re.compile(r'[+-]?\d+(?:/\d+)?\Z',re.ASCII)


def _given(label,text):return {'label':label,'text':text}


def _trig_derivation(prompt,response,family):
    """Present public premises; never call the answer-producing proof plan."""
    proof=response.get('proof');source=response.get('source');assumptions=response.get('assumptions')
    if response.get('kind')!='trig_derivation' or not isinstance(proof,dict):return None
    mode=proof.get('mode');a=proof.get('a');b=proof.get('b');fn=proof.get('function');sign=proof.get('sign',1)
    if _TRIG_FAMILIES.get(family)!=mode:return None
    if not isinstance(a,str) or not 1<=len(a)<=64 or not isinstance(source,str) or not 1<=len(source)<=256:return None
    if not isinstance(assumptions,str) or not 1<=len(assumptions)<=256 or type(sign)!=int or sign not in (-1,1):return None
    if mode in ('chord','addition','quotient') and (not isinstance(b,str) or not 1<=len(b)<=64):return None
    if fn not in ('sin','cos','tan','cot'):return None
    if mode=='chord' and fn!='cos' or mode in ('addition','double','half') and fn not in ('sin','cos') or mode=='quotient' and fn not in ('tan','cot'):return None
    if mode=='reduction' and (type(proof.get('quarter'))!=int or not 0<=proof['quarter']<=12):return None
    arguments=' A='+a+('; B='+b if 'b' in proof else '')+'.'
    conditions='' if assumptions=='all' else ' Дополнительно дано: '+assumptions+'.'
    # Any new condition or modified template remains fully visible until a
    # human extends the compact mathematical schema.
    premises=_TRIG_PREMISES[mode]
    if mode=='addition' and fn=='sin' and sign==-1:
        premises+=' Формула sin(U+V)=sin(U)cos(V)+cos(U)sin(V) уже также выведена.'
    expected=premises+arguments+conditions+' Выводимая левая часть: '+source+'. '+_TRIG_INPUT
    if prompt!=expected:return None
    givens=[_given('Аргументы','A='+a+('; B='+b if b is not None else '')),
            _given('Левая часть формулы',source)]
    if mode=='chord':
        givens.extend((
            _given('Единичная окружность','P(t)=(cos t;sin t); sin²t+cos²t=1. Разрешена формула квадрата расстояния.'),
            _given('Поворот на −B','P(B)→(1;0), P(A)→P(A−B); длина хорды сохраняется.'),
            _given('Вывод','Сравни два выражения квадрата одной хорды. Формула cos(A−B) заранее не дана.'),
        ))
    elif mode=='addition':
        givens.extend((
            _given('Уже доказано','cos(U−V)=cos(U)cos(V)+sin(U)sin(V).'+(' sin(U+V)=sin(U)cos(V)+cos(U)sin(V).' if fn=='sin' and sign==-1 else '')),
            _given('Разрешённые свойства','Чётность cos, нечётность sin; cos(π/2−U)=sin(U), sin(π/2−U)=cos(U).'),
            _given('Переходы','Подставь нужные аргументы, затем примени чётность или софункции.'),
        ))
    elif mode=='double':
        givens.extend((
            _given('Уже доказано','Формулы sin(U+V), cos(U+V); sin²U+cos²U=1.'),
            _given('Подстановка','V=U; затем упрости результат.'),
        ))
    elif mode=='half':
        givens.extend((
            _given('Уже доказано','cos(2t)=1−2sin²t=2cos²t−1.'),
            _given('Подстановка','t=A/2; изолируй квадрат нужной функции.'),
            _given('Что выводим','Квадрат половинной функции. Знак самой функции определяется отдельно по четверти A/2.'),
        ))
    elif mode=='quotient':
        givens.extend((
            _given('Уже доказано','Формулы sin/cos суммы и разности; tan=sin/cos, cot=cos/sin.'),
            _given('Переходы','Раскрой числитель и знаменатель; раздели их на ненулевой '+('cos(A)cos(B).' if fn=='tan' else 'sin(A)sin(B).')),
        ))
    else:
        givens.extend((
            _given('Четвертьоборот','Q='+str(proof['quarter'])+'·π/2; знак A: '+('+' if sign==1 else '−')+'.'),
            _given('Уже доказано','Формулы sin/cos суммы, чётность cos, нечётность sin; табличные значения четвертьоборотов.'),
            _given('Переходы','Сначала обе формулы суммы с явными sin(Q), cos(Q); затем табличные значения, знак A и исходная функция.'),
        ))
    givens.append(_given('Исходная область','Сохрани ОДЗ исходной функции.'+(' Дано: '+assumptions+'.' if assumptions!='all' else ' Дополнительных ограничений нет.')))
    return {'prompt':'Выведи формулу по шагам.','givens':givens,'fullPrompt':prompt,
            'inputHelp':[_TRIG_INPUT]}


def _contour(raw,prefix):
    if not isinstance(raw,list) or not 3<=len(raw)<=8:return None
    points=[]
    for index,point in enumerate(raw):
        if not isinstance(point,list) or len(point)!=2 or any(not isinstance(v,str) or len(v)>80 or not _COORDINATE.fullmatch(v) for v in point):return None
        name=chr(65+index) if prefix=='source' else 'Q'+str(index+1)
        points.append(name+'('+point[0]+';'+point[1]+')')
    return ', '.join(points)


def _area_dissection(prompt,response,family):
    if response.get('kind')!='area_dissection':return None
    given=response.get('given');mode=given.get('mode') if isinstance(given,dict) else None
    if mode not in _AREA_CONTENT or family!=mode:return None
    source=_contour(response.get('source'),'source');target=_contour(response.get('target'),'target')
    copies=response.get('sourceCopies');wanted=2 if mode in ('triangle','trapezoid') else 1
    if source is None or target is None or type(copies)!=int or copies!=wanted:return None
    expected='Исходный контур: '+source+'. Итоговый контур: '+target+'. '+_AREA_CONTENT[mode]+_AREA_INPUT
    if prompt!=expected:return None
    noun={'rhombus':'ромб','parallelogram':'параллелограмм','parallelogram_formula':'параллелограмм','rectangle_rearrange':'прямоугольник','concave_l':'исходную фигуру','triangle':'треугольник','trapezoid':'трапецию'}[mode]
    action=('Собери прямоугольник из двух копий '+('треугольника' if mode=='triangle' else 'трапеции')+' и выведи формулу площади.' if copies==2
            else 'Разрежь '+noun+' и собери прямоугольник.'+(' Выведи формулу площади.' if mode in ('rhombus','parallelogram_formula') else ' Примени свойства площади.'))
    givens=[_given('Исходный контур',source),_given('Итоговый контур',target),
            _given('Копии','Две одинаковые фигуры: копии 0 и 1.' if copies==2 else 'Одна фигура: копия 0.'),
            _given('Разбиение','2–8 выпуклых частей; у каждой 3–6 вершин, по порядку обхода.'),
            _given('Движения','Переносы, повороты и отражения без растяжения; матрица ортогональна.'),
            _given('Покрытие','Каждая исходная копия и итог покрыты полностью, без пропусков и наложений внутренних областей. Общие границы допустимы.')]
    if mode=='rhombus':
        givens.extend((
            _given('Общие переменные','a,b>0 — полные диагонали любого ромба; не размеры с числового чертежа.'),
            _given('Обоснуй формулу','Четыре диагональных треугольника: половины диагоналей, площадь одной части; стороны прямоугольника и обе площади.'),
            _given('Свои разрезы','Допускается другое верное разбиение; общий вывод всё равно обоснуй по диагоналям.'),
        ))
    elif mode in ('triangle','trapezoid','parallelogram_formula'):
        vertices={'triangle':'A(0;0), B(a;0), C(t;h); a,h>0.',
                  'trapezoid':'A(0;0), B(a;0), C(t+b;h), D(t;h); a,b,h>0.',
                  'parallelogram_formula':'A(0;0), B(a;0), C(t+a;h), D(t;h); a,h>0.'}[mode]
        givens.append(_given('Общие переменные',vertices+' t∈R, включая внешнее основание высоты.'))
        if copies==2:
            givens.append(_given('Общее построение','Вторая копия — полуповорот. Из параллелограмма перенеси вертикальные полосы ширины основания на целые периоды в прямоугольник.'))
        else:
            givens.append(_given('Обоснуй формулу','Основание, перпендикулярная высота и её основание, период переноса полос и общая площадь.'))
        givens.append(_given('В общем выводе','Используй формальные '+('a,b,h,t' if mode=='trapezoid' else 'a,h,t')+', не числовые размеры этой задачи.'))
    else:
        givens.append(_given('Обоснование','Примени свойства площади; одинаковых численных площадей недостаточно для доказательства правильности разрезов.'))
    return {'prompt':action,'givens':givens,'fullPrompt':prompt,
            'inputHelp':['Вершины: точные рациональные координаты x;y, по строкам или через |.',
                         'Движение каждой части: x′=a·x+b·y+tx, y′=c·x+d·y+ty. Матрица и перенос вводятся отдельно.',
                         'Чертёж показывает твой ввод; правильность проверяется после отправки.']}


def _implicit_line(prompt,response,family):
    if family!='implicit_line_general' or response.get('kind')!='implicit_line':return None
    source=response.get('source');fields=response.get('fields')
    if not isinstance(source,dict) or set(source)!={'P','Q'}:return None
    if not isinstance(fields,list) or len(fields)!=3 or any(not isinstance(f,dict) or f.get('kind')!='number' for f in fields) or {f.get('key') for f in fields}!={'a','b','c'}:return None
    points={}
    for name in ('P','Q'):
        pair=source[name]
        if not isinstance(pair,list) or len(pair)!=2 or any(not isinstance(v,str) or len(v)>80 or not _COORDINATE.fullmatch(v) for v in pair):return None
        points[name]=name+'('+pair[0]+';'+pair[1]+')'
    expected='Самостоятельно составь ПОЛНОЕ общее уравнение ax+by+c=0 через '+points['P']+' и '+points['Q']+'. Введи все три точных коэффициента. a,b не могут одновременно равняться0. Принимается любой общий ненулевой масштаб, включая отрицательный; вертикальная прямая тоже допустима.'
    if prompt!=expected:return None
    return {'prompt':'Составь уравнение ax+by+c=0.',
            'givens':[_given('Точка P',points['P']),_given('Точка Q',points['Q']),
                      _given('Нормаль','a и b не равны нулю одновременно: (a;b)≠(0;0).'),
                      _given('Масштаб','Любой общий ненулевой множитель всех трёх коэффициентов, в том числе отрицательный.'),
                      _given('Вид прямой','Вертикальная прямая тоже допустима.')],
            'inputHelp':['Введи три точных коэффициента a, b, c отдельными числами или дробями.'],
            'fullPrompt':prompt}


def _graph(prompt,response,family):
    """Two complete, known graph-reading templates; no hidden key is read."""
    if response.get('kind')!='graph':return None
    reference=response.get('reference')
    if not isinstance(reference,dict):return None
    if family=='recover_line' and response.get('model')==reference.get('model')=='line':
        match=_LINE.fullmatch(prompt)
        if match:
            point='A('+match[1]+';'+match[2]+')'
            return {'prompt':'Построй прямую как на рисунке. Точка '+point+' лежит на ней.',
                    'inputHelp':['Совмести свой график с заданным.']}
    if family=='recover_parabola' and response.get('model')==reference.get('model')=='parabola':
        match=_PARABOLA.fullmatch(prompt)
        if match:
            point='P('+match[1]+';'+match[2]+')'
            return {'prompt':'Построй параболу как на рисунке. Точка '+point+' лежит на ней.',
                    'inputHelp':['Прочитай вершину и используй точку P для проверки растяжения.']}
    return None


def _extract_sentences(prompt):
    """Remove only exact whole sentences; keep order and content in inputHelp."""
    spans=[]
    for sentence in INPUT_SENTENCES:
        start=prompt.find(sentence)
        # Repeated/embedded/quoted fragments are outside the known template.
        if start<0 or prompt.find(sentence,start+len(sentence))>=0:continue
        end=start+len(sentence)
        if start and not prompt[start-1].isspace():continue
        if end<len(prompt) and not prompt[end].isspace():continue
        spans.append((start,end,sentence))
    spans.sort()
    if not spans:return None
    pieces=[];help_text=[];cursor=0
    for start,end,sentence in spans:
        if start<cursor:return None
        pieces.append(prompt[cursor:start]);cursor=end;help_text.append(sentence)
    pieces.append(prompt[cursor:])
    shortened=' '.join(''.join(pieces).split())
    if not shortened:return None
    return {'prompt':shortened,'inputHelp':help_text}


def _present(question,*,lang='ru'):
    """Return only display fields; caller may merge them into a public copy.

    ``inputHelp`` is optional and is a list of plain-text sentences. ``givens``
    contains visible plain-text label/text rows; ``fullPrompt`` preserves the
    entire original wording for a closed reference section. Original
    prompt/response objects remain untouched. Unknown/English/word tasks fall
    back to their original wording, including any mathematical restrictions.
    """
    if not isinstance(question,dict):return {'prompt':''}
    prompt=question.get('prompt')
    if not isinstance(prompt,str):return {'prompt':''}
    unchanged={'prompt':prompt}
    if lang!='ru' or question.get('lang')=='en' or question.get('satOnly'):return unchanged
    response=question.get('response') or {}
    if not isinstance(response,dict):return unchanged
    family=question.get('family')
    from .compact_formal_tasks import present as compact_formal
    formal=compact_formal(question)
    if formal:return formal
    if family in WORD_FAMILIES or response.get('kind') in ('text_model','triangle_model'):return unchanged
    compact=_trig_derivation(prompt,response,family) or _area_dissection(prompt,response,family) or _implicit_line(prompt,response,family)
    if compact:return compact
    from .compact_system_tasks import present as compact_system
    compact=compact_system(question)
    if compact:return compact
    graph=_graph(prompt,response,family)
    if graph:return graph
    from .compact_algebra_tasks import present as compact_algebra
    from .compact_algebra9_tasks import present as compact_algebra9
    from .compact_geometry_tasks import present as compact_geometry
    for compact_view in (compact_algebra,compact_algebra9,compact_geometry):
        result=compact_view(question)
        if result:return result
    if family not in _KNOWN_FAMILIES.get(response.get('kind'),()):return unchanged
    return _extract_sentences(prompt) or unchanged


def present(question,*,lang='ru'):
    view=_present(question,lang=lang)
    if lang!='ru' or not isinstance(question,dict) or question.get('lang')=='en' or question.get('satOnly'):return view
    from .compact_input_wording import finish
    return finish(question,view)
