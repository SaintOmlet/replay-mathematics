"""Reviewed grade 7/8 algebra wording, separate from generators and grading.

Only known families and exact input conventions are handled. Mathematical
givens remain visible; unfamiliar additions are retained rather than truncated.
No hidden key is inspected and no question object is mutated.
"""
import re


_PROPERTY_FAMILIES=frozenset(('power2_properties','power3_properties','reciprocal_properties','root_properties','quadratic_properties'))
_SYSTEM_FAMILIES=frozenset(('system_slope_form','system_general_form','system_with_verticals'))
_SCIENTIFIC=frozenset(('scientific_normalize','scientific_add_subtract','scientific_multiply_divide','scientific_units'))
_WORD=frozenset(('cost_equation','cost_budget','meeting','rectangle','joint_work','scientific_model','classify_sample','scaling_pair'))
_SCI_SUFFIX='Ответ: значащая часть c и целый порядок n для c·10^n; при ненулевом результате 1≤|c|<10. Для нулевого результата используй отдельно оговорённую пару c=0,n=0.'
_PROP_SUFFIX='Укажи все перечисленные свойства. В промежутках монотонности включай конечную границу, если функция там определена. ∅ означает отсутствие таких промежутков.'
_SYSTEM_SUFFIX='Самостоятельно задай ОБЕ прямые и отметь общую точку в полях x₀,y₀: она появится на твоём чертеже. Выбери число решений. Если единственной общей точки нет, в обоих полях координат запиши ∅ (это условность полей, а не утверждение об отсутствии решений у совпадающих прямых).'
_VERTICAL_SUFFIX='Самостоятельно построй ОБЕ прямые в виде Ax+By=C. Сначала нормируй каждое уравнение: если B≠0, раздели все коэффициенты на B, чтобы B=1; если B=0, раздели на A, чтобы A=1. Нормировка обязательна и делает ввод единственным. Введи A,B,C для каждой прямой, выбери число решений и отметь единственную общую точку своими x₀,y₀. Если единственной точки нет, в обоих координатных полях запиши ∅; для совпадающих прямых это не означает отсутствие решений.'

# Exact display-only explanations; all mathematical data outside these strings
# stay in their original order. Each list belongs to the named reviewed family.
_MOVE={
 'full_table':('Заполните частоту каждого указанного значения.',),
 'polygon_from_sample':('Сначала сосчитайте повторы и задайте все ординаты.',),
 'missing_monomial':('Введи весь недостающий одночлен в стандартном виде без переменных в знаменателе.',),
 'common_factor':('В ответе нужны многочленные множители, без переменных в знаменателях.',),
 'perfect_square_factor':('Запиши квадрат двучлена либо произведение двух одинаковых многочленных множителей.',),
 'cancel_rational':('Сокращение не возвращает исключённую точку.',),
 'crossing_line':('Введи свои k,b для построения и полное выражение от x без y=.','Предпросмотр строится только по твоим коэффициентам.'),
 'parallel_line':('Введи свои k,b для построения и полное выражение от x без y=.','Предпросмотр строится только по твоим коэффициентам.'),
 'graph_relation':('Найди полные D и E; даже если это не функция, здесь D и E означают все входы и все выходы данного соответствия.',),
 'table_relation':('Найди полные D и E; даже если это не функция, здесь D и E означают все входы и все выходы данного соответствия.',),
 'formula_to_table':('Значения между заданными входами в эту функцию не входят.',),
 'table_to_formula':('Без ограничения класса формулу по конечной таблице однозначно угадать нельзя.',),
 'graph_segments_ranges':('Разрыв по x не обязан давать разрыв по y; между частями график не достраивается.',),
 'affine_interval_ranges':('Если правило постоянно, множество выходов всё равно непусто при непустой области.',),
 'quadratic_interval_ranges':('Учти вершину, выколотые входы и возможность получить одинаковый выход при двух разных x.',),
 'graph_horizontal_ranges':('Концы отрезка могут быть открыты, но его внутренние точки остаются; конечное множество можно записать в фигурных скобках.',),
 'recover_integer_exponent':('Введи все целые m; если такого показателя нет, введи ∅.',),
 'power_domain':('Не подставляй одно удобное число: нужно множество всех допустимых x.',),
 'standard_deviation_raw':('Вводи корни как sqrt(2); десятичное приближение иррационального ответа не подходит.',),
 'standard_deviation_weighted':('Ответ с корнем вводи через sqrt, без десятичного приближения.',),
 'histogram':('Введите все высоты (плотности); дроби допустимы.',),
 'root_product_rule':('Вынеси квадратные множители и объедини корни; ответ — сумма собранных слагаемых с целыми числами без квадратных делителей под корнями, без корней в знаменателе.',),
 'root_quotient_rule':('Все коэффициенты запиши точно; под каждым оставшимся корнем должно быть целое число без квадратного делителя.',),
 'factor_in_signed':('Ответ запиши одним sqrt(неотрицательное число или дробь); при отрицательном множителе сохрани один минус перед всем корнем.',),
 'rationalize_binomial':('Можно оставить произведение в числителе, но ни один знаменатель не должен содержать корень.',),
 'combine_radicals':('Каждый целый подкоренной множитель должен быть без квадратных делителей; повторяющихся подобных слагаемых оставаться не должно.',),
 'root_rule_conditions':('Наличие одного определённого корня слева ещё не делает запись допустимым равенством.',),
 'quadratic_all_roots':('Введи все различные действительные корни точно; если их нет, ∅.','Возможны также неполные квадратные уравнения.'),
}

_VISIBLE={
 'missing_monomial':('Вид ответа','Одночлен в стандартном виде; без переменных в знаменателе.'),
 'common_factor':('Вид ответа','Произведение многочленов; без переменных в знаменателе.'),
 'perfect_square_factor':('Вид ответа','Квадрат двучлена или произведение двух одинаковых многочленов.'),
 'graph_relation':('Области','Найди D (все входы) и E (все выходы), даже если соответствие не является функцией.'),
 'table_relation':('Области','Найди D (все входы) и E (все выходы), даже если соответствие не является функцией.'),
 'formula_to_table':('Область','Только четыре указанных входа, без промежуточных значений.'),
 'graph_segments_ranges':('График','Только указанные отрезки, без достраивания между ними.'),
 'recover_integer_exponent':('Что найти','Все целые m.'),
 'root_product_rule':('Вид ответа','Полностью упрощённые точные корни; без корней в знаменателях.'),
 'root_quotient_rule':('Вид ответа','Точные коэффициенты; под корнями целые числа без квадратных делителей.'),
 'factor_in_signed':('Вид ответа','Один корень; перед ним сохраняется знак исходного множителя.'),
 'rationalize_binomial':('Вид ответа','Без корней в знаменателях; произведение в числителе допустимо.'),
 'combine_radicals':('Вид ответа','Корни с целыми бесквадратными подкоренными числами; подобные слагаемые собраны.'),
 'quadratic_all_roots':('Что найти','Все различные действительные корни, точно.'),
}

_MOVE_KINDS={
 'data_plot':frozenset(('full_table','polygon_from_sample','histogram')),
 'expression':frozenset(('missing_monomial','common_factor','perfect_square_factor')),
 'algebra':frozenset(('cancel_rational',)),
 'function':frozenset(('crossing_line','parallel_line','graph_relation','table_relation','formula_to_table','table_to_formula','graph_segments_ranges','affine_interval_ranges','quadratic_interval_ranges','graph_horizontal_ranges','recover_integer_exponent','power_domain','root_rule_conditions')),
 'radical':frozenset(('standard_deviation_raw','standard_deviation_weighted','root_product_rule','root_quotient_rule','factor_in_signed','rationalize_binomial','combine_radicals')),
 'algebraic_roots':frozenset(('quadratic_all_roots',)),
}

_ERRORS=(
 'есть отрицательная абсолютная частота','абсолютная частота не целая',
 'сумма абсолютных частот не равна объёму','относительная частота вне [0;1]',
 'сумма относительных частот не равна 1','хотя бы одна строка нарушает r=f/N',
 'абсолютные частоты не совпадают с исходными наблюдениями',
)


def _given(label,text):return {'label':label,'text':text}


def _result(prompt, original, *, givens=(), help_text=()):
    result={'prompt':prompt,'fullPrompt':original}
    if givens:result['givens']=list(givens)
    if help_text:result['inputHelp']=list(help_text)
    return result


def _systems(prompt,family):
    suffix=_VERTICAL_SUFFIX if family=='system_with_verticals' else _SYSTEM_SUFFIX
    prefix='Реши систему графически: '
    if not prompt.startswith(prefix) or not prompt.endswith(' '+suffix):return None
    equations=prompt[len(prefix):-len(' '+suffix)].rstrip('.')
    rows=[_given('Система',equations),_given('Что найти','Обе прямые, число решений и единственную общую точку, если она есть.')]
    if family=='system_with_verticals':rows.append(_given('Нормировка','B≠0: раздели уравнение на B (получи B=1). B=0: раздели на A (получи A=1).'))
    return _result('Реши систему графически.',prompt,givens=rows,help_text=[suffix])


def _short_drills(prompt,kind,family):
    """Even a short format tutorial does not belong in the mathematical task."""
    suffixes={
        'systems_pair_eliminate':('pair',' Введите полную пару x;y.',''),
        'zero_power_domain':('interval_set',' Введите всю числовую прямую с нужным исключением.',''),
        'mixed_integer_powers':('fraction',' Введи несократимую дробь или целое число.',''),
        'monomial_times_polynomial':('expression',' Введи полный раскрытый многочлен от x,y и приведи подобные члены.',' Раскрой скобки и приведи подобные члены.'),
        'square_expand':('expression',' Введи ВЕСЬ многочлен от x,y с приведёнными подобными членами, а не один коэффициент.',' Приведи подобные члены.'),
        'conjugate_product_expand':('expression',' Введи ВЕСЬ раскрытый многочлен от x,y.',' Раскрой скобки и приведи подобные члены.'),
        'rational_add_subtract':('algebra',' Введи полную сокращённую дробь и все исходные запрещённые x.',' Сократи результат и укажи исходную ОДЗ.'),
        'rational_multiply':('algebra',' Введи сокращённую дробь и полные исходные запреты.',' Укажи исходную ОДЗ.'),
        'rational_power':('algebra',' Введи результат и все запреты исходной записи; здесь 0^0 не определено.',' Укажи исходную ОДЗ.'),
        'quadratic_full_roots':('roots',' Введите все различные действительные корни.',' Найди все различные действительные корни.'),
        'quadratic_graph':('curve',' Введи коэффициенты a,b,c и проверь вершину.',''),
        'absolute_quadratic_roots':('algebraic_roots',' Введи все различные действительные корни.',' Найди все различные действительные корни.'),
        'quadratic_irrational_inequality':('algebraic_intervals',' Введи всё множество решений с точными границами.',' Найди все решения с точными границами.'),
        'quadratic_intersection':('algebraic_intervals',' Введи полное множество.',''),
        'quadratic_union':('algebraic_intervals',' Введи полное множество.',''),
        'modulus_substitution':('algebraic_roots',' Введи все действительные корни после проверки допустимости замены.',' Найди все действительные корни; проверь допустимость замены.'),
        'rational_sum':(None,' Ответ можно записать обыкновенной дробью.',''),
        'systems_pair_intersection':('pair',' Ответ x;y.',''),
        'units_scientific':('pair',' Ответ a;n.',''),
        'errors_pair':('pair',' Ответ Δ;δ.',''),
        'round_scientific':('pair',' Ответ a;n.',''),
        'scientific_sum':('pair',' Ответ c;n.',''),
        'volume_units':('pair',' Ответ c;n.',''),
        'axes_pair':('pair',' Ответ x₀;y₀.',''),
        'frequency_pair':('pair',' Ответ n₁;n₂.',''),
        'root_and_equation':('pair',' Ответ корень;сумма.',''),
        'monomial_quotient':('expression',' Ответ запишите одним произведением степеней.',' Упрости до произведения степеней.'),
        'cube_expand':('expression',' и введи весь многочлен.','.'),
        'cubes_factor':('expression','; введи оба многочленных множителя.','; найди оба множителя.'),
        'rational_interval':('interval',' Запишите весь ответ одним интервалом.',''),
        'intersection_interval':('interval',' Запишите весь ответ одним интервалом.',''),
        'biquadratic_filtered':('algebraic_roots',' Используй замену, вернись к x и введи все действительные корни без повторов.',' Найди все различные действительные корни методом замены.'),
        'rational_domain_filter':('algebraic_roots',' Сокращение не отменяет исходную ОДЗ; введи только допустимые корни.',' Найди все корни с учётом исходной ОДЗ.'),
        'quadratic_exceptional_inequality':('algebraic_intervals',' Учти двойной корень либо отсутствие нулей; ответ может быть R, ∅ или отдельной точкой.',''),
        'rational_inequality_poles':('algebraic_intervals',' У знаменателя два разных полюса; введи полное решение.',''),
    }
    rule=suffixes.get(family)
    if rule and kind==rule[0] and prompt.endswith(rule[1]):
        text=prompt[:-len(rule[1])]+rule[2];rows=[]
        if family in ('zero_power_domain','rational_power'):rows.append(_given('Соглашение','0⁰ не определено.'))
        if family=='rational_inequality_poles':rows.append(_given('ОДЗ','Два разных полюса знаменателя исключены.'))
        if family=='mixed_integer_powers' and text.startswith('Вычисли точно '):text='Вычисли и сократи результат: '+text[len('Вычисли точно '):]
        if family=='conjugate_product_expand':text=prompt[:-len(rule[1])].replace('Преобразуй произведение ','Раскрой произведение ',1)+' Приведи подобные члены.'
        if family in ('quadratic_full_roots','absolute_quadratic_roots'):
            equation=prompt[:-len(rule[1])].removeprefix('Решите ').removeprefix('Реши уравнение ').rstrip('.')
            text='Найди все различные действительные корни: '+equation+'.'
        return _result(text,prompt,givens=rows,help_text=[rule[1].strip()])
    if family=='coefficient_reason' and kind=='function':
        suffix='Определи взаимное положение и обоснуй его: введи разности k₁−k₂ и b₁−b₂, а затем выбери вывод.'
        if prompt.endswith(' '+suffix):return _result(prompt[:-len(suffix)]+'Определи взаимное положение; обоснуй разностями k₁−k₂ и b₁−b₂.',prompt,help_text=[suffix])
    if family=='identity_chain' and kind=='expression':
        for suffix,action in ((' Введи полный раскрытый многочлен с приведёнными подобными членами.',' Раскрой скобки и приведи подобные члены.'),(' В ответе вынеси общий множитель полностью.',' Полностью вынеси общий множитель.')):
            if prompt.endswith(suffix):return _result(prompt[:-len(suffix)]+action,prompt,help_text=[suffix.strip()])
    if family=='rational_divide' and kind=='algebra':
        suffix=' Самостоятельно найди исходные запреты, включая ненулевой делитель, и сократи ответ.'
        if prompt.endswith(suffix):return _result(prompt[:-len(suffix)]+' Сократи и укажи исходную ОДЗ, включая ненулевой делитель.',prompt,help_text=[suffix.strip()])
    if family in ('modulus_factor','modulus_square','modulus_shifted') and kind=='pair':
        suffix={
            'modulus_factor':' Введите корни по возрастанию через точку с запятой.',
            'modulus_square':' Введите все действительные корни по возрастанию.',
            'modulus_shifted':' Введите все корни по возрастанию.',
        }[family]
        if prompt.startswith('Решите ') and prompt.endswith(suffix):
            equation=prompt[len('Решите '):-len(suffix)].rstrip('.')
            return _result('Найди все действительные корни: '+equation+'.',prompt,givens=[_given('Порядок','Корни по возрастанию.')],help_text=[suffix.strip()])
    if family=='powers_nested' and kind is None:
        m=re.fullmatch(r'Упростите (.+) при x > 0\. Введите показатель результирующей степени x\.',prompt)
        if m:return _result('Найди показатель степени x в '+m[1]+' при x>0.',prompt,help_text=['Ответ — показатель результирующей степени, а не всё выражение.'])
    if family=='frequencies_pair' and kind=='pair':
        m=re.fullmatch(r'Наблюдения: (.+)\. Составьте интервальную таблицу с интервалами (.+)\. Введите обе абсолютные частоты в порядке интервалов\.',prompt)
        if m:return _result('Найди абсолютные частоты интервалов.',prompt,givens=[_given('Наблюдения',m[1]),_given('Интервалы по порядку',m[2])])
    return None


def _function_data(prompt,family):
    if family=='graph_signs':
        m=re.fullmatch(r'На рисунке фрагмент одной прямой через точки (.+) и (.+)\. По её направлению и пересечению с осью Oy укажи ОБА знака коэффициентов k и b\. За краями фрагмента прямая продолжается\.',prompt)
        if m:return _result('Укажи знаки коэффициентов k и b.',prompt,givens=[_given('Прямая','Проходит через '+m[1]+' и '+m[2]+'. Продолжается за краями фрагмента.')])
    if family in ('table_relation','graph_relation'):
        prefix='Таблица соответствия содержит пары ' if family=='table_relation' else 'График состоит только из отдельных точек '
        suffix='. Точки не соединяются. Определи, является ли всё соответствие функцией, и укажи все x с разными выходами. Найди полные D и E; даже если это не функция, здесь D и E означают все входы и все выходы данного соответствия.'
        if prompt.startswith(prefix) and prompt.endswith(suffix):
            return _result('Определи функцию, входы с разными выходами, D и E.',prompt,givens=[_given('Соответствие',prompt[len(prefix):-len(suffix)]),_given('График','Только отдельные точки, не соединённые отрезками.'),_given('Области','D — все входы; E — все выходы, даже если это не функция.')])
    if family=='formula_to_table':
        m=re.fullmatch(r'Функция y=(.+) задана ТОЛЬКО на четырёх входах (\{.+\})\. Заполни все строки таблицы, запиши полные D и E как конечные множества\. Значения между заданными входами в эту функцию не входят\.',prompt)
        if m:return _result('Заполни таблицу и найди D, E.',prompt,givens=[_given('Функция','y='+m[1]),_given('Входы',m[2]),_given('Область','Только эти четыре входа, без промежуточных значений.')])
    if family=='table_to_formula':
        m=re.fullmatch(r'Таблица содержит пары (.+)\. Известно дополнительно: искомое правило является полиномом степени не выше (\d+)\. Восстанови полное выражение от x, подходящее ко всем четырём строкам\. Без ограничения класса формулу по конечной таблице однозначно угадать нельзя\.',prompt)
        if m:return _result('Восстанови формулу функции.',prompt,givens=[_given('Таблица',m[1]),_given('Класс формул','Полином степени не выше '+m[2]+'.')])
    if family=='verbal_to_table':
        m=re.fullmatch(r'Словесное правило: «(.+)»\. Заполни четыре выхода для входов (\{.+\}) в порядке строк таблицы и запиши правило выражением от x\.',prompt)
        if m:return _result('Заполни таблицу и запиши формулу.',prompt,givens=[_given('Правило',m[1]),_given('Входы по порядку',m[2])])
    if family in ('graph_segments_ranges','graph_horizontal_ranges'):
        suffix=(' Найди все D и E как объединения промежутков. Разрыв по x не обязан давать разрыв по y; между частями график не достраивается.' if family=='graph_segments_ranges'
                else ' Найди полные D и E. Концы отрезка могут быть открыты, но его внутренние точки остаются; конечное множество можно записать в фигурных скобках.')
        prefix='График задан ровно двумя отрезками: ' if family=='graph_segments_ranges' else 'График состоит из отрезков '
        if prompt.startswith(prefix) and prompt.endswith(suffix):return _result('Найди D и E графика.',prompt,givens=[_given('График',prompt[len(prefix):-len(suffix)]),_given('Область','Только указанные отрезки и отдельные точки, без достраивания.')],help_text=[suffix.strip()])
    return None


def _rational(prompt,response,family):
    if family=='extend_fraction':
        m=re.fullmatch(r'Дана дробь (.+)\. Умножь числитель и знаменатель на (.+)\. Введи новый раскрытый числитель, знаменатель, сам множитель и все x, при которых это преобразование недопустимо\. Исходная дробь без дополнительного ограничения может иметь более широкую область\.',prompt)
        if m:return _result('Умножь числитель и знаменатель дроби на данный множитель.',prompt,givens=[_given('Дробь',m[1]),_given('Множитель',m[2]),_given('Что найти','Раскрытые числитель и знаменатель, множитель и все запрещённые x.'),_given('Область','Новый множитель должен быть ненулевым; исходная область может быть шире.')])
    if family=='rational_recognition':
        fields=response.get('fields');options=fields[0].get('options') if isinstance(fields,list) and fields and isinstance(fields[0],dict) else None
        if not isinstance(options,list) or len(options)!=3 or any(not isinstance(o,dict) or not isinstance(o.get('value'),str) or not isinstance(o.get('label'),str) for o in options):return None
        expected='Выбери запись, непосредственно имеющую вид P(x)/Q(x), где P,Q — многочлены, Q не тождественный ноль. Затем укажи все запрещённые x выбранной дроби. Варианты: '+'; '.join(o['value']+': '+o['label'] for o in options)+'.'
        if prompt==expected:return _result('Выбери алгебраическую дробь и найди запрещённые x.',prompt,givens=[_given(o['value'],o['label']) for o in options]+[_given('Алгебраическая дробь','P(x)/Q(x): P,Q — многочлены; Q не тождественный ноль.')])
    return None


def _graph_formula(prompt):
    m=re.fullmatch(r'График функции состоит только из отрезка прямой от (.+)\. Открытые концы не входят\. Найди правило — полином степени не выше 1 — и полные D, E\. Координаты концов подписаны, других точек за отрезком нет\.',prompt)
    if not m:return None
    return _result('Найди формулу функции, D и E.',prompt,givens=[_given('Отрезок','От '+m[1]),_given('Класс формул','Полином степени не выше 1.'),_given('Область','Только указанный отрезок; открытые концы не входят.')])


def _comparison(prompt):
    m=re.fullmatch(r'Сравни точно A=(.+) и B=(.+)\. Введи −1, если A<B; 0, если A=B; 1, если A>B\. Сначала сравни знаки; отрицательные числа нельзя сравнивать простым сохранением порядка их квадратов\.',prompt)
    if not m:return None
    return _result('Сравни A и B точно.',prompt,givens=[_given('A',m[1]),_given('B',m[2]),_given('Ответ','−1: A<B; 0: A=B; 1: A>B.')],help_text=['Сначала сравни знаки; отрицательные числа нельзя сравнивать простым сохранением порядка их квадратов.'])


def _observations(prompt):
    m=re.fullmatch(r'Практика самостоятельного сбора №(\d+)\. Выбери неперсональную измеряемую величину \(например, число граней упаковок, число семян в стручке или температуру воды\)\. Кратко укажи тему с единицами и метод: какие объекты, как выбирались и одинаково измерялись\. Самостоятельно запиши от (\d+) до (\d+) наблюдений, не более (\d+) разных значений\. Затем без автоподсчёта составь ВСЮ таблицу: каждый различный вариант ровно один раз, его абсолютная частота и точная доля; отдельно укажи объём\. Проверяется согласованность с твоими данными\. Сервер не может подтвердить реальное происхождение наблюдений; учебный пример не выдавай за проведённый сбор\.',prompt)
    if not m:return None
    return _result('Собери выборку и составь её таблицу частот.',prompt,givens=[_given('Измерения','Неперсональная величина; укажи единицы, объекты и единый метод отбора/измерения.'),_given('Выборка','От '+m[2]+' до '+m[3]+' наблюдений; не более '+m[4]+' разных значений.'),_given('Таблица','Все варианты по одному разу, абсолютные частоты, точные доли и объём; посчитай самостоятельно.'),_given('Происхождение','Сервер проверяет согласованность, но не подлинность сбора. Учебный пример не выдавай за реальный.')])


def _plot_data(prompt,family):
    if family=='full_table':
        m=re.fullmatch(r'Составьте полную таблицу абсолютных частот выборки: (.+)\. Заполните частоту каждого указанного значения\.',prompt)
        if m:return _result('Составь таблицу абсолютных частот.',prompt,givens=[_given('Наблюдения',m[1])])
    if family=='polygon_from_sample':
        m=re.fullmatch(r'По выборке (.+) постройте полигон абсолютных частот\. Сначала сосчитайте повторы и задайте все ординаты\.',prompt)
        if m:return _result('Построй полигон абсолютных частот.',prompt,givens=[_given('Наблюдения',m[1])])
    if family=='histogram':
        m=re.fullmatch(r'Постройте гистограмму абсолютных частот для интервалов разной ширины\. Интервал: количество наблюдений — (.+)\. Площадь каждого столбца должна равняться его частоте\. Введите все высоты \(плотности\); дроби допустимы\.',prompt)
        if m:return _result('Построй гистограмму абсолютных частот.',prompt,givens=[_given('Интервал: частота',m[1]),_given('Столбцы','Площадь равна частоте; высота — плотность.')])
    return None


def _frequency_data(prompt,family):
    if family=='frequency_table_choice':
        m=re.fullmatch(r'Данные измерений: (.+)\. Выберите полную интервальную таблицу абсолютных частот\.',prompt)
        if m:return _result('Выбери интервальную таблицу абсолютных частот.',prompt,givens=[_given('Наблюдения',m[1])])
    if family=='relative_frequency_pair':
        m=re.fullmatch(r'Данные: (.+)\. Интервалы (.+)\. Введите относительные частоты в долях единицы в порядке интервалов\.',prompt)
        if m:return _result('Найди относительные частоты интервалов.',prompt,givens=[_given('Наблюдения',m[1]),_given('Интервалы по порядку',m[2]),_given('Частоты','В долях единицы, не в процентах.')])
    return None


def _calculator(prompt,response,family):
    source=response.get('source');digits=response.get('digits')
    if not isinstance(source,str) or len(source)>256 or type(digits)!=int or not 1<=digits<=10:return None
    pivot='Вычисли '+source+' на встроенном калькуляторе. '
    if prompt.count(pivot)!=1:return None
    context,tail=prompt.split(pivot)
    expected='Он показывает10 значащих цифр с округлением ближайшего; половина округляется от нуля. Самостоятельно перепиши значащую часть и порядок записи E, затем округли исходный результат до '+str(digits)+' значащих цифр. Нуль записывается значащей частью0 и порядком0. После переноса показаний проверь единицы, порядок и точность.'
    if tail!=expected:return None
    rows=[_given('Выражение',source),_given('Дисплей','10 значащих цифр; округление к ближайшему, половина — от нуля.'),_given('Результат','Округли до '+str(digits)+' значащих цифр.')]
    if context.strip():rows.insert(0,_given('Контекст',context.strip()))
    return _result('Вычисли и округли результат.',prompt,givens=rows,help_text=[tail])


def _power_defined(prompt):
    pattern=r'Рассмотри степень (.+)\. Укажи, определена ли она в действительных числах по правилам целой степени\. Если определена, введи её точное значение как одноэлементное множество; иначе введи ∅\. В этом курсе 0\^0 не определено\. Отдельно вычисли контрольную степень (.+) и введи её значение в своём поле\.'
    m=re.fullmatch(pattern,prompt)
    if not m:return None
    return _result('Определи допустимость первой степени и вычисли обе.',prompt,givens=[_given('Первая степень',m[1]),_given('Контрольная степень',m[2]),_given('Соглашение','0⁰ не определено.')],help_text=['Если первая степень не определена, в её поле значения выбери ∅.'])


def _scientific(prompt,family):
    if not prompt.endswith(' '+_SCI_SUFFIX):return None
    body=prompt[:-len(' '+_SCI_SUFFIX)]
    if family=='scientific_normalize':
        m=re.fullmatch(r'Число задано ненормализованной записью (.+)\. Выдели значащую часть и порядок после нормализации\.',body)
        if not m:return None
        body='Запиши '+m[1]+' в стандартном виде.'
    return _result(body,prompt,givens=[_given('Стандартный вид','c·10ⁿ; 1≤|c|<10 при ненулевом c. Для нуля: c=0, n=0.')],help_text=[_SCI_SUFFIX])


def _properties(prompt,family):
    if not prompt.endswith(' '+_PROP_SUFFIX):return None
    body=prompt[:-len(' '+_PROP_SUFFIX)]
    rows=[_given('Монотонность','Включай конечную границу, если функция в ней определена.')]
    if family=='reciprocal_properties':
        sentence='Монотонность укажи отдельно на каждой связной части области: объединение двух интервалов означает две ветви, а не монотонность через разрыв.'
        if not body.endswith(' '+sentence):return None
        body=body[:-len(' '+sentence)];rows.append(_given('Ветви','Исследуй монотонность на каждой связной части области отдельно.'))
    return _result(body,prompt,givens=rows,help_text=[_PROP_SUFFIX])


def _statistics(prompt,response,family):
    if family=='repair_frequency_table':
        legend='Номера: '+'; '.join(str(i)+' — '+value for i,value in enumerate(_ERRORS,1))+'.'
        m=re.fullmatch(r'Проверь ВСЮ показанную частотную таблицу по исходным наблюдениям: (.+)\. Объём N=(\d+)\. Перечисли все нарушенные ограничения, затем введи всю исправленную таблицу \(включая уже верные ячейки\)\. '+re.escape(legend),prompt)
        if m:return _result('Исправь всю таблицу частот и отметь все нарушения.',prompt,givens=[_given('Наблюдения',m[1]),_given('Объём','N='+m[2])]+[_given(str(i),text) for i,text in enumerate(_ERRORS,1)],help_text=['Исправь также верные ячейки: в ответе нужна полная таблица.'])
    if family=='repair_histogram':
        m=re.fullmatch(r'По исходной интервальной таблице частоты трёх интервалов равны соответственно (.+)\. Показана предложенная гистограмма абсолютных частот; интервалы имеют РАЗНУЮ ширину\. Найди все неверные столбцы и введи полный исправленный набор высот; объяснение выбери через проверяемое равенство\.',prompt)
        if m:return _result('Найди ошибочные столбцы и исправь все высоты гистограммы.',prompt,givens=[_given('Частоты интервалов',m[1]),_given('Ширины интервалов','Разные; границы показаны на рисунке.')],help_text=['Подтверди объяснение выбранным равенством.'])
    if family=='analyze_histogram':
        m=re.fullmatch(r'Прочитай готовую гистограмму абсолютных частот с неравными ширинами\. Номера интервалов идут слева направо\. Границы интервалов: (.+); показанные плотности: (.+)\. Первые два интервала полуоткрытые, последний включает правую границу; порог x<(.+) объединяет первые два\. Различи наибольшую частоту и наибольшую плотность; сравнение подтверди численной разностью\.',prompt)
        if m:return _result('Исследуй гистограмму: сравни частоты и плотности.',prompt,givens=[_given('Границы интервалов',m[1]),_given('Плотности слева направо',m[2]),_given('Границы','Первые два интервала полуоткрытые; последний включает правую границу.'),_given('Порог','x<'+m[3]+' объединяет первые два интервала.')],help_text=['Подтверди сравнение численной разностью.'])
    if family=='standard_deviation_raw':
        m=re.fullmatch(r'Даны ВСЕ наблюдения генеральной совокупности: (.+)\. Найди стандартное отклонение точно\. Делитель — полное число наблюдений N, без поправки N−1\. Вводи корни как sqrt\(2\); десятичное приближение иррационального ответа не подходит\.',prompt)
        if m:return _result('Найди точное стандартное отклонение.',prompt,givens=[_given('Наблюдения',m[1]),_given('Совокупность','Генеральная; делитель N, без поправки N−1.')],help_text=[_MOVE[family][0]])
    if family=='standard_deviation_weighted':
        m=re.fullmatch(r'Дискретная генеральная совокупность задана таблицей «значение: абсолютная частота»: (.+)\. Найди стандартное отклонение точно\. Это точные варианты, НЕ интервалы и не их середины\. Используй все частоты, делитель N=Σf; нулевая частота не создаёт наблюдений\. Ответ с корнем вводи через sqrt, без десятичного приближения\.',prompt)
        if m:return _result('Найди точное стандартное отклонение.',prompt,givens=[_given('Значение: частота',m[1]),_given('Совокупность','Дискретная генеральная; точные значения, не интервалы.'),_given('Объём','N=Σf; нулевая частота не создаёт наблюдений.')],help_text=[_MOVE[family][0]])
    if family in ('analyze_table','analyze_polygon','advanced_table','advanced_polygon'):
        m=re.fullmatch(r'По готово[йму]+ (?:таблице|полигону) абсолютных частот исследуй распределение\. Значения признака могут быть отрицательными; частоты — неотрицательные числа наблюдений\. Показанные пары \(x;f\): (.+)\. Сравни группы по порогу (.+), найди все моды и подкрепи сравнение численной разностью\. Линии полигона не означают непрерывный набор наблюдений\.',prompt)
        if m:return _result('Исследуй распределение: найди моды и сравни группы.',prompt,givens=[_given('Значение; частота',m[1]),_given('Порог',m[2]),_given('Данные','Дискретные значения; соединение точек не добавляет наблюдений.')],help_text=['Подтверди сравнение численной разностью групп.'])
    return None


def _move_exact(prompt,family):
    text=prompt;moved=[]
    for sentence in _MOVE.get(family,()):
        start=text.find(sentence);end=start+len(sentence)
        if start<0 or text.find(sentence,end)>=0:continue
        if start and not text[start-1].isspace():continue
        if end<len(text) and not text[end].isspace():continue
        text=text[:start]+text[end:];moved.append(sentence)
    if not moved:return None
    text=' '.join(text.split())
    if not text:return None
    rows=[]
    if family in _VISIBLE:rows.append(_given(*_VISIBLE[family]))
    return _result(text,prompt,givens=rows,help_text=moved)


def present(question):
    """Return reviewed compact display fields, or None for unchanged wording."""
    if not isinstance(question,dict):return None
    prompt=question.get('prompt');family=question.get('family');response=question.get('response')
    if not isinstance(prompt,str) or not isinstance(family,str) or family in _WORD:return None
    if response is None:return _short_drills(prompt,None,family)
    if not isinstance(response,dict) or response.get('kind') in ('text_model','triangle_model','triangle_solver'):return None
    kind=response.get('kind')
    short=_short_drills(prompt,kind,family)
    if short:return short
    if family=='collect_own' and kind=='observations':return _observations(prompt)
    if family=='graph_to_formula' and kind=='function':return _graph_formula(prompt)
    if family=='extend_fraction' and kind=='algebra' or family=='rational_recognition' and kind=='function':return _rational(prompt,response,family)
    if family=='compare_signed_radicals' and kind=='radical':return _comparison(prompt)
    if family=='frequency_table_choice' and kind=='choice' or family=='relative_frequency_pair' and kind=='pair':return _frequency_data(prompt,family)
    if family in _SYSTEM_FAMILIES and kind=='function':return _systems(prompt,family)
    if kind=='function':
        result=_function_data(prompt,family)
        if result:return result
    if kind=='data_plot':
        result=_plot_data(prompt,family)
        if result:return result
    if family in ('rational_expression','radical_expression') and kind=='calculator':return _calculator(prompt,response,family)
    if family=='power_defined' and kind=='function':return _power_defined(prompt)
    if family in _SCIENTIFIC and kind=='function':return _scientific(prompt,family)
    if family in _PROPERTY_FAMILIES and kind=='function':return _properties(prompt,family)
    if family in ('standard_deviation_raw','standard_deviation_weighted') and kind=='radical':return _statistics(prompt,response,family) or _move_exact(prompt,family)
    if family in ('analyze_table','analyze_polygon','advanced_table','advanced_polygon','repair_frequency_table','repair_histogram','analyze_histogram') and kind=='function':return _statistics(prompt,response,family)
    return _move_exact(prompt,family) if family in _MOVE_KINDS.get(kind,()) else None
