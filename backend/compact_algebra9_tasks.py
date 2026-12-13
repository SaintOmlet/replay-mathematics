"""Reviewed grade-nine algebra wording; never inspect an answer or change a task.

Only complete known templates are replaced. New conditions appended by a future
generator therefore remain visible until the template is reviewed again.
"""
import re


TRIG_SUFFIX=' Введи выражение и ВСЕ исходные ограничения sin(...)!=0;cos(...)!=0; если исключений нет — all.'
INDUCTION_SUFFIX=(' Докажи утверждение индукцией. В полях вместо n используй x; на каждом шаге самостоятельно запиши выражение. '
                  'В предположении вводится правая часть утверждения для n, затем добавляемый член, раскрытый переход, правая часть для n+1 и их разность. '
                  'В строке раскрытого перехода нужны приведённые одночлены; точные дроби допустимы.')
PLANE_SUFFIX=(' Самостоятельно задай ВСЕ границы многочленами от x,y слева, справа уже0, и их знаки. '
              'Для системы выбери пересечение. Твой рисунок показывает только введённые неравенства: строгая граница пунктирная, нестрогая сплошная. '
              'Отдельно запиши ВСЮ проекцию области на Ox точными промежутками, включая пустую или одноточечную; корни: sqrt(2). '
              'Окно рисунка не является дополнительным ограничением задачи.')
UNIT_COMMON=' Самостоятельно отметь P обеими точными координатами и введи все четыре функции. Нулевой знаменатель означает ∅, а не 0. '
UNIT_TURNS='Полный угол разложи на целое число оборотов со знаком и остаток того же знака с модулем меньше 2π: например −13π/6=−1·2π−π/6. Отдельно укажи направление всего поворота.'
UNIT_PRINCIPAL='Восстанови также основной положительный угол: число градусов от0 включительно до360 исключительно с округлением до 0.01°; если округление дало360°, введи0°. Для каждой функции укажи её определение через x,y.'
PROPERTIES_SUFFIX=(' Все угловые границы, периоды и фазы вводи коэффициентами при π: вместо π/2 пиши 1/2. '
                   'Для каждого множества знаков и монотонности запиши промежутки одного повторения: ко ВСЕМ его точкам прибавляется kT, k — любое целое, T — твой наименьший период. '
                   'Можно сдвинуть запись на целые периоды. Для непрерывных sin/cos включай допустимые концы максимальных промежутков монотонности; полюса никогда не включай. '
                   'Пустое множество: ∅. Полюса и нули запиши одной начальной фазой и МИНИМАЛЬНЫМ положительным шагом; отрицательная фаза допустима. Множество значений вводится обычными числами.')


def row(label,text):return {'label':label,'text':text}


def result(original,prompt,givens=()):
    out={'prompt':prompt,'fullPrompt':original}
    if givens:out['givens']=list(givens)
    return out


def _trig(prompt,r,family):
    if r.get('kind')!='trig_identity':return None
    source=r.get('source');form=r.get('form');args=r.get('allowed_arguments')
    if not isinstance(source,str) or not source or len(source)>512:return None
    if args is not None and (not isinstance(args,list) or not args or any(not isinstance(a,str) or not a or len(a)>128 for a in args)):return None
    fixed={
      'reduction_all':'Убери целые обороты и приведи все аргументы к положительному x без pi-сдвига; учти чётность и смену функции.',
      'half_angle_squared':'Вырази квадрат функции половинного угла через функции только от x. Квадрат не требует выбора знака корня.',
      'sum_to_product_sine':'Преобразуй сумму/разность синусов в произведение двух функций. Полусумму и полуразность аргументов запиши точно.',
      'sum_to_product_cosine':'Преобразуй сумму/разность косинусов в произведение. Проверь минус в формуле разности.',
      'product_to_sum':'Преобразуй произведение в сумму/разность двух тригонометрических слагаемых, сохраняя полные аргументы.',
      'rational_cancellation':'Упрости до выражения без tan/cot и без тригонометрического знаменателя. ВСЕ исходные исключения сохраняются после сокращения.',
      'tangent_half':'Примени формулу половинного угла и сверни дробь в одну функцию. Сохрани точную исходную область, даже если компактная функция определена шире.',
      'cotangent_half':'Примени формулу половинного угла и сверни дробь в одну функцию. Сохрани точную исходную область, даже если компактная функция определена шире.',
    }
    head=fixed.get(family)
    if family in ('sine_addition','cosine_addition') and args and len(args)==2:
        head=('Разложи синус суммы/разности; в ответе функции должны иметь только отдельные аргументы ' if family=='sine_addition' else 'Разложи косинус суммы/разности; оставь только отдельные аргументы ')+args[0]+' и '+args[1]+'.'
    elif family=='double_angle' and args and len(args)==1:
        head='Примени формулу двойного угла; в ответе разрешён только аргумент '+args[0]+'.'
    elif family in ('tangent_addition','cotangent_addition'):
        head='Разложи функцию суммы/разности в дробь с отдельными аргументами.' if form=='arguments' else 'Сверни дробь по формуле суммы/разности в одну функцию.'
    elif family in ('tangent_double','cotangent_double'):
        head='Разложи функцию двойного угла через функцию отдельного аргумента.' if form=='arguments' else 'Сверни дробь в функцию двойного угла.'
    if not head:return None
    assumptions=r.get('assumptions')
    if assumptions is not None:
        if not isinstance(assumptions,str) or not assumptions or len(assumptions)>256:return None
        head+=' Дополнительно дано: '+assumptions+'. Эти условия являются частью исходной области задания.'
    if prompt!=head+' Исходное выражение: '+source+'.'+TRIG_SUFFIX:return None
    actions={'reduced':'Примени формулы приведения.','arguments':'Преобразуй через отдельные аргументы.','product':'Преобразуй в произведение.','sum':'Преобразуй в сумму или разность.','polynomial':'Упрости выражение.','single_function':'Сверни в одну тригонометрическую функцию.'}
    if form not in actions:return None
    givens=[row('Выражение',source)]
    if args:givens.append(row('Аргументы ответа','; '.join(args)))
    if form=='reduced':givens.append(row('В ответе','Положительный x, без π-сдвига.'))
    if form=='polynomial':givens.append(row('В ответе','Без tan/cot и тригонометрического знаменателя.'))
    if assumptions:givens.append(row('Дано',assumptions))
    givens.append(row('Область','Сохрани все исходные ограничения.'))
    return result(prompt,actions[form],givens)


def _unit(prompt,r,family):
    if r.get('kind')!='unit_circle' or family not in ('directed_radians','directed_degrees','point_values','from_function'):return None
    if r.get('mode')!={'directed_radians':'angle','directed_degrees':'angle','point_values':'point','from_function':'function'}[family] or not isinstance(r.get('given'),dict):return None
    suffix=UNIT_COMMON+(UNIT_TURNS if r.get('mode')=='angle' else UNIT_PRINCIPAL)
    if not prompt.endswith(suffix):return None
    lead=prompt[:-len(suffix)]
    patterns={
      'directed_radians':r'Изобрази на единичной окружности поворот θ=\([^\n]+\)·π радиан из точки \(1;0\)\.',
      'directed_degrees':r'Изобрази на единичной окружности поворот θ=[\d/−+.-]+° из точки \(1;0\)\.',
      'point_values':r'Точка P\([^\n]+\) принадлежит единичной окружности\. Изобрази её и восстанови угол и функции\.',
      'from_function':r'Известно [^\n]+ и положение конечной точки: (?:[IV]+ четверть|(?:Положительная|Отрицательная) полуось [xy])\. (?:Запись означает, что (?:sin|cos|tan|cot)θ не определена; множитель этого не меняет\. )?Восстанови точку на единичной окружности\.',
    }
    if not re.fullmatch(patterns[family],lead):return None
    if r.get('mode')=='angle':
        if family not in ('directed_radians','directed_degrees'):return None
        return result(prompt,'Изобрази поворот и найди точку и функции угла.',[
          row('Поворот',lead.removeprefix('Изобрази на единичной окружности поворот ').removesuffix('.')),
          row('Обороты','Полные обороты со знаком; остаток того же знака, |остаток|<2π.'),
          row('Значения','Координаты и четыре функции — точно; неопределённая функция — ∅.'),
          row('Направление','Укажи направление всего поворота.'),
        ])
    data=lead.removesuffix(' Изобрази её и восстанови угол и функции.').removesuffix(' Восстанови точку на единичной окружности.')
    return result(prompt,'Найди точку, угол и четыре тригонометрические функции.',[
      row('Дано',data),row('Угол','0≤θ<360°, точность 0.01°; округлённые 360° заменяй на 0°.'),
      row('Значения','Координаты и функции — точно; неопределённая функция — ∅. Укажи определения функций через x,y.'),
    ])


def _properties(prompt,r,family):
    if r.get('kind')!='trig_properties' or family not in ('sine','cosine','tangent','cotangent') or not prompt.endswith(PROPERTIES_SUFFIX):return None
    lead=prompt[:-len(PROPERTIES_SUFFIX)]
    if not re.fullmatch(r'Полностью исследуй f\(x\)=[^\n]+\.',lead):return None
    return result(prompt,lead.replace('Полностью исследуй','Исследуй',1),[
      row('Периодичность','Промежутки одного периода T повторяются с kT, k∈Z; сдвиг на целый период допустим.'),
      row('Границы','Для sin/cos включай допустимые концы максимальных промежутков монотонности; полюса исключены.'),
      row('Нули и полюса','Начальная фаза и минимальный положительный шаг; фаза может быть отрицательной.'),
      row('Единицы','Углы, фазы и период — в единицах π; множество значений — обычные числа.'),
    ])


def _induction(prompt,r,family):
    if r.get('kind')=='induction' and family in ('linear_sum','square_sum','cube_sum','recurrence') and prompt.endswith(INDUCTION_SUFFIX):
        lead=prompt[:-len(INDUCTION_SUFFIX)]
        if not (lead.startswith('Для каждого целого n≥') or lead.startswith('Последовательность задана ')):return None
        return result(prompt,lead,[row('Метод','Математическая индукция.'),row('Обозначение','В полях x означает n; переход — раскрытый приведённый многочлен.')])
    if r.get('kind')!='induction_extended':return None
    if family in ('power_difference','odd_power_sum'):
        m=re.fullmatch(r'Докажи математической индукцией: при каждом целом n≥(?P<start>\d+) число (?P<claim>[^\n]+?) делится на (?P<mod>\d+)\. В переходе обозначим (?P<powers>[^\n]+?); k — целый свидетель делимости при произвольном n\. При n→n\+1 (?P<step>[^\n]+?)\. Запиши свою гипотезу, полный следующий числитель, результат подстановки и новый свидетель; используй u,v,k и указанные числовые коэффициенты\. Свидетель может быть отрицательным: требуется целочисленность, а не положительность\.',prompt)
        if not m:return None
        return result(prompt,'Докажи делимость математической индукцией.',[
          row('Утверждение',m['claim']+' делится на '+m['mod']+' для каждого целого n≥'+m['start']+'.'),
          row('Обозначения',m['powers']+'; k∈Z — свидетель делимости.'),row('Переход',m['step']+'.'),
          row('Свидетель','Нужна целочисленность; отрицательные значения допустимы.'),
        ])
    if family in ('exponential_linear','exponential_square','exponential_cube','exponential_shifted_power'):
        m=re.fullmatch(r'Докажи (?P<claim>[^\n]+?)\. Докажи по индукции для всех целых n≥(?P<start>\d+)\. В обычных полях x обозначает n\. В поле shiftedGap отдельно замени n=(?P=start)\+t и используй x для t≥0\. У этого доказательства есть точный сертификат: после сдвига все коэффициенты разности неотрицательны\. Числовые примеры не заменяют общего перехода; нижнюю границу a·F\(n\) введи раскрытым многочленом\.',prompt)
        if not m:return None
        return result(prompt,'Докажи индукцией: '+m['claim']+' для всех целых n≥'+m['start']+'.',[
          row('Сдвиг','n='+m['start']+'+t, t≥0; коэффициенты разности после сдвига неотрицательны.'),
          row('Обозначения','В обычных полях x=n; в shiftedGap x=t.'),
          row('Переход','Нижняя граница a·F(n) — раскрытый многочлен; требуется общий переход.'),
        ])
    return None


_SIMPLE={
  'binomial_full':('expression',r'(?P<lead>Разложите .+ по биному Ньютона\.) Введите весь многочлен в стандартном виде\.'),
  'binomial_expansion':('expression',r'(?P<lead>Раскрой полностью бином .+ по формуле Ньютона\.) Введи многочлен с раскрытыми скобками; нулевые члены можно опустить\.'),
  'neighbor_properties':('pair',r'(?P<lead>В арифметической прогрессии .+ Найдите b₅\.) Ответ a₅;b₅\.'),
  'radians_back':('number',r'(?P<lead>Переведите угол .+ радиан в градусы\.) Ответ точной дробью или числом\.'),
  'unit_coordinates':('pair',r'(?P<lead>Точка P единичной окружности имеет .+) Укажите обе координаты P в порядке x;y\.'),
  'recursive_sequence':('function',r'(?P<lead>Последовательность задана .+ Найди a₂,a₃,a₄,a₅ и укажи способ задания\.) Не продолжай ряд по догадке: используй указанную рекурсию\.'),
  'induction_sum':('sequence',r'(?P<lead>Докажи индукцией для натурального n: .+) Упорядочи базу, предположение, переход и вывод\.'),
  'induction_odd':('sequence',r'(?P<lead>Докажи: .+) Упорядочи доказательство индукцией, начиная с базы, затем предположения\.'),
  'factorial_ratio':('number',r'(?P<lead>Вычислите .+\.) Дайте точный целый ответ\.'),
}


def _sequence_fields(prompt,r,family):
    if r.get('kind')!='function':return None
    fields=r.get('fields',[])
    if not isinstance(fields,list):return None
    keys={f.get('key') for f in fields if isinstance(f,dict)}
    if family=='binomial_term_properties' and keys=={'coefficient','term','sum','alternating'}:
        m=re.fullmatch(r'Для P\(x\)=(.+) найди коэффициент при x\^(\d+), сам член с x\^\2, сумму всех коэффициентов P и сумму коэффициентов с чередующимися знаками P\(−1\)\. Нулевые коэффициенты учитываются как нули\.',prompt)
        if m:return result(prompt,'Найди характеристики бинома.',[row('Дано','P(x)='+m[1]),row('Найди','Коэффициент и член при x^'+m[2]+'; сумма коэффициентов и чередующаяся сумма P(−1).')])
    if family=='recursive_sequence' and keys=={'a2','a3','a4','a5','mode'}:
        m=re.fullmatch(r'Последовательность задана (.+) для всех натуральных n≥1\. Найди a₂,a₃,a₄,a₅ и укажи способ задания\. Не продолжай ряд по догадке: используй указанную рекурсию\.',prompt)
        if m:return result(prompt,'Найди a₂, a₃, a₄, a₅ и способ задания.',[row('Рекурсия',m[1]+'; n≥1.')])
    if family=='explicit_sequence_increment' and keys=={'first','increment','a4','mode'}:
        m=re.fullmatch(r'Для всех n≥1 дано a_n=(.+)\. Запиши a₁, выражение для a_\(n\+1\)−a_n и a₄; в поле выражения используй x вместо индекса n\. Укажи исходный способ задания\.',prompt)
        if m:return result(prompt,'Найди a₁, a₄, aₙ₊₁−aₙ и способ задания.',[row('Дано','a_n='+m[1]+'; n≥1.'),row('Обозначение','В полях x=n.')])
    if family=='verbal_sequence_formula' and keys=={'formula','first','indexed','mode'}:
        m=re.fullmatch(r'Правило последовательности для каждого n≥1: «(.+)»\. Запиши общую формулу \(используй x вместо n\), первый член и член с номером (\d+); укажи исходный способ задания\.',prompt)
        if m:return result(prompt,'Найди формулу, a₁, a_'+m[2]+' и способ задания.',[row('Правило',m[1]+'; n≥1.'),row('Обозначение','В полях x=n.')])
    if family=='arithmetic_recursive_formula' and keys=={'formula','indexed'}:
        m=re.fullmatch(r'Последовательность задана для всех n≥1: (.+)\. Перейди от рекурсии к общей формуле a_n \(вводи x вместо n\) и найди a_(\d+)\. Нужна формула любого члена, а не только следующего\.',prompt)
        if m:return result(prompt,'Найди общую формулу aₙ и a_'+m[2]+'.',[row('Рекурсия',m[1]+'; n≥1.'),row('Обозначение','В полях x=n.')])
    return None


def _narrative_editors(prompt,r,family):
    # Preserve every narrative premise; only the exact shared editor suffixes
    # move into fullPrompt. Measurement conventions stay visible.
    if family in ('rectangle_system','work_system') and r.get('kind')=='text_model':
        suffix=(' Самостоятельно составь полную математическую модель, укажи физическую область и единицы. '
                'Для каждой связи перенеси всё влево: справа уже стоит 0. Если исходная связь дробная, умножь на знаменатели, сохранив физическую область отдельно. '
                'Допускаются равносильные раскрытые/нераскрытые формы и ненулевой постоянный множитель. Уравнения системы можно вводить в любом порядке.')
        prefix={'rectangle_system':'У прямоугольника периметр ','work_system':'Две установки при совместной постоянной работе завершают задание за '}[family]
        if prompt.startswith(prefix) and prompt.endswith(suffix) and r.get('variables')==['x','y'] and r.get('equations')==['model1','model2'] and r.get('inequality') is False:
            return result(prompt,prompt[:-len(suffix)],[row('Модель','Все связи, физические области и единицы величин; многочленная форма.')])
        return None
    if family not in ('interval_union','disk_annulus','disk_sector','similar_triangle') or r.get('kind')!='function':return None
    fields=r.get('fields')
    if not isinstance(fields,list) or {f.get('key') for f in fields if isinstance(f,dict)}!={'total','favorable','probability','assumption','measure'}:return None
    common=' Введи общую и благоприятную меры, точную вероятность и обоснование модели. Границы областей имеют нулевую меру и не меняют вероятность.'
    units={
      'interval_union':(' Меры вводи в единицах длины.','Длина в единицах условия.'),
      'disk_annulus':(' Общую и благоприятную площади введи после деления наπ, чтобы все поля были рациональными; вероятность — обычная доля.','Общая и благоприятная меры — площади, делённые на π; вероятность — обычная доля.'),
      'disk_sector':(' Введи площади после деления наπ, затем вероятность.','Общая и благоприятная меры — площади, делённые на π; вероятность — обычная доля.'),
      'similar_triangle':(' Площади вводи вм².','Площади в м².'),
    }
    instruction,unit=units[family]
    suffix=instruction+common
    starts={'interval_union':'Точку равномерно по ДЛИНЕ выбирают из [','disk_annulus':'Точку равномерно по ПЛОЩАДИ выбирают в диске радиуса ','disk_sector':'Точку равномерно по ПЛОЩАДИ выбирают в диске радиуса ','similar_triangle':'Точку равномерно по ПЛОЩАДИ выбирают внутри треугольника с основанием '}
    if prompt.startswith(starts[family]) and prompt.endswith(suffix):
        return result(prompt,prompt[:-len(suffix)],[
          row('Найди','Общую и благоприятную меры, точную вероятность; обоснуй модель.'),
          row('Меры',unit),row('Границы','Их мера равна нулю; вероятность не меняется.'),
        ])
    return None


def present(question):
    if not isinstance(question,dict):return None
    prompt=question.get('prompt');r=question.get('response') or {};family=question.get('family')
    if not isinstance(prompt,str) or not isinstance(r,dict) or not isinstance(family,str):return None
    if question.get('lang') not in (None,'ru'):return None
    # These are real narrative problems, including statistical experiments and
    # uniform-measure probability stories. Their narrative is part of the task.
    if family in ('arithmetic_budget','geometric_bounces','rectangle_model','positive_numbers','text_equation','empirical_geometric'):return None
    for handler in (_trig,_unit,_properties,_induction,_sequence_fields,_narrative_editors):
        view=handler(prompt,r,family)
        if view:return view
    if family in ('half_sine_sign','half_cosine_sign','half_tangent_sign','half_cotangent_sign') and r.get('kind')=='radical':
        m=re.fullmatch(r'Известно cos\(alpha\)=([+-]?\d+(?:/\d+)?), а alpha/2 принадлежит открытому интервалу (\(\d+\*pi/2;\d+\*pi/2\))\. Найди точное значение (sin|cos|tan|cot)\(alpha/2\), включая правильный знак\.',prompt)
        expected={'half_sine_sign':'sin','half_cosine_sign':'cos','half_tangent_sign':'tan','half_cotangent_sign':'cot'}[family]
        if m and m[3]==expected:return result(prompt,'Найди точное значение '+m[3]+'(α/2).',[row('Дано','cos(α)='+m[1]),row('Половинный угол','α/2∈'+m[2]+' — открытый интервал.')])
    if r.get('kind')=='plane_region' and family in ('single_parabola','single_circle','parabola_line','between_parabolas','disk_halfplane') and prompt.endswith(PLANE_SUFFIX):
        lead=prompt[:-len(PLANE_SUFFIX)]
        if lead.startswith(('Изобрази всю область ','Изобрази ВСЁ решение системы ')):
            if family in ('single_parabola','single_circle'):
                prefix='Изобрази всю область '
                math=lead[len(prefix):].rstrip('.')
                if re.fullmatch(r'[xy\d\s().+*/^<>=≤≥−-]+',math):
                    from .math_display import expression
                    lead='Изобрази область '+expression(math)+'.'
            return result(prompt,lead,[row('Дополнительно','Найди всю точную проекцию области на Ox. Окно рисунка не ограничивает область.')])
    if family in _SIMPLE:
        kind,pattern=_SIMPLE[family]
        if (r.get('kind') or 'number')==kind:
            m=re.fullmatch(pattern,prompt)
            if m:
                lead=m['lead']+(' Найди координаты P.' if family=='unit_coordinates' else '')
                if family=='induction_odd':lead=lead.replace('Докажи:','Докажи индукцией:',1)
                return result(prompt,lead)
    if family=='radians_from_degrees' and not r:
        m=re.fullmatch(r'Угол равен ([-\d/]+)°\. Запишите его как kπ радиан и введите число k\.',prompt)
        if m:return result(prompt,'Найди k: '+m[1]+'° = kπ рад.')
    return None
