"""Exact original practice connecting function representations and their sets."""

import json
from fractions import Fraction as Q
from math import inf

from .curriculum_extensions import material
from .solution_sets import normalize


TOPIC_ID = "g7-function-representations"
LEGACY_LESSONS = {}


def n(value):
    return str(Q(value))


def finite(values):
    return "{" + ";".join(n(value) for value in sorted(set(values))) + "}" if values else "∅"


def intervals(components):
    parts = []
    for left, right, closed_left, closed_right in normalize(components):
        if left == right:
            parts.append("{" + n(left) + "}")
            continue
        a = "-inf" if left == -inf else n(left)
        b = "+inf" if right == inf else n(right)
        parts.append(("[" if closed_left else "(") + a + ";" + b + ("]" if closed_right else ")"))
    return " U ".join(parts) or "∅"


def field(key, kind, label):
    result = {"key": key, "kind": kind, "label": label}
    if kind == "expression":
        result["variables"] = ["x"]
    if kind == "choice":
        result["options"] = [{"value": "yes", "label": "Да, функция"}, {"value": "no", "label": "Нет, не функция"}]
    return result


def task(prompt, values, fields, hints, steps, *, given=None, table=None):
    response = {"kind": "function", "fields": fields}
    if given is not None:
        response["given"] = given
    if table is not None:
        response["table"] = table
    assert set(values) == {entry["key"] for entry in fields}
    assert all(isinstance(value, str) for value in values.values())
    return {"ru": prompt, "en": prompt, "answer": json.dumps(values, ensure_ascii=False, sort_keys=True),
            "response": response, "hints": list(hints), "solution": list(steps)}


def pairs_text(points):
    return ", ".join(f"({n(x)};{n(y)})" for x, y in points)


def points_given(points, table):
    return {"mode": "points", "points": [[float(x), float(y)] for x, y in points], "showTable": table}


def segment(a, b, left_closed, right_closed):
    return {"from": [float(value) for value in a], "to": [float(value) for value in b],
            "leftClosed": left_closed, "rightClosed": right_closed}


def segment_text(a,b,left_closed,right_closed):
    return f"от ({n(a[0])};{n(a[1])}), {'включён' if left_closed else 'выколот'}, до ({n(b[0])};{n(b[1])}), {'включён' if right_closed else 'выколот'}"


def segment_image(a, b, left_closed, right_closed):
    if a < b:
        return a, b, left_closed, right_closed
    if a > b:
        return b, a, right_closed, left_closed
    return a, b, True, True


def set_fields(kind="interval_set"):
    return [field("domain", kind, "Область определения D"), field("range", kind, "Множество значений E")]


def relation(i, j, show_table):
    a, b, case = i-5, j-4, (i+j) % 4
    variants = (
        [(a,b), (a+1,b), (a+2,b), (a+3,b)],
        [(a,b), (a+1,b+1), (a+2,b), (a+3,b+2)],
        [(a,b), (a,b+1), (a+1,b+2), (a+1,b+3)],
        [(a,b), (a,b), (a+1,b+1), (a+2,b+2)],
    )
    points = variants[case]
    outputs = {}
    for x, y in points:
        outputs.setdefault(x, set()).add(y)
    ambiguous = [x for x, ys in outputs.items() if len(ys) > 1]
    title = "Таблица соответствия содержит пары" if show_table else "График состоит только из отдельных точек"
    return task(
        f"{title} {pairs_text(points)}. Точки не соединяются. Определи, является ли всё соответствие функцией, "
        "и укажи все x с разными выходами. Найди полные D и E; даже если это не функция, здесь D и E означают все входы и все выходы данного соответствия.",
        {"isFunction": "no" if ambiguous else "yes", "ambiguous": finite(ambiguous),
         "domain": finite([x for x,y in points]), "range": finite([y for x,y in points])},
        [field("isFunction", "choice", "Это функция?"), field("ambiguous", "roots", "Все неоднозначные входы x; если их нет, ∅"), *set_fields("roots")],
        ("Сгруппируй пары по x. Один и тот же y для разных x разрешён; одинаковая повторная пара также не создаёт второй выход.",
         "Для D собери различные первые координаты, для E — различные вторые. Между отдельными точками нет других значений."),
        (f"Различные входы: D={finite([x for x,y in points])}.",
         f"Входы, у которых есть несколько различных выходов: {finite(ambiguous)}. Поэтому соответствие {'не является' if ambiguous else 'является'} функцией.",
         f"Все достигаемые выходы, без повторов: E={finite([y for x,y in points])}; интервалы между ними не добавляем."),
        given=points_given(points, show_table))


def table_relation(i, j):
    return relation(i, j, True)


def graph_relation(i, j):
    return relation(i, j, False)


def table_fields(formula=True, sets=False):
    result = [field(f"y{index}", "number", f"Значение y в строке {index+1}") for index in range(4)]
    if formula:
        result.append(field("formula", "expression", "Правило: выражение от x без y="))
    if sets:
        result.extend(set_fields("roots"))
    return result


def polynomial_values(i, j, xs):
    h, c = Q(i-5, 2), Q(j-4, 2)
    if i % 2:
        return f"(x-({n(h)}))^2+({n(c)})", [(x-h)**2+c for x in xs], h, c
    slope = Q(i % 5-2)
    return f"({n(slope)})*x+({n(c)})", [slope*x+c for x in xs], slope, c


def verbal_to_table(i, j):
    xs = [Q(value,2)+Q(j-4,2) for value in (-4,-2,2,6)]
    formula, ys, first, c = polynomial_values(i,j,xs)
    rule = (f"Из входа вычти {n(first)}, результат возведи в квадрат и прибавь {n(c)}"
            if i % 2 else f"Умножь вход на {n(first)} и прибавь {n(c)}")
    return task(
        f"Словесное правило: «{rule}». Заполни четыре выхода для входов {finite(xs)} в порядке строк таблицы и запиши правило выражением от x.",
        {**{f"y{index}":n(value) for index,value in enumerate(ys)}, "formula":formula},
        table_fields(),
        ("Переведи словесные действия в выражение: порядок действий и скобки должны сохраниться.",
         "Примени одно и то же правило к каждому указанному x. В ответе формулы вводи выражение без y=."),
        (f"Словесный порядок действий задаёт правило {formula}.",
         f"Для входов {', '.join(n(x) for x in xs)} вычисляем все четыре значения по этому правилу.",
         f"Получаются выходы {', '.join(n(y) for y in ys)} в указанном порядке; каждое значение относится к своей строке."),
        table={"x":[float(x) for x in xs], "fields":[f"y{index}" for index in range(4)]})


def formula_to_table(i, j):
    xs = [Q(i-5,2)+value for value in (-2,-1,1,3)]
    formula, ys, _, _ = polynomial_values(i,j,xs)
    return task(
        f"Функция y={formula} задана ТОЛЬКО на четырёх входах {finite(xs)}. Заполни все строки таблицы, "
        "запиши полные D и E как конечные множества. Значения между заданными входами в эту функцию не входят.",
        {**{f"y{index}":n(value) for index,value in enumerate(ys)}, "domain":finite(xs), "range":finite(ys)},
        table_fields(formula=False, sets=True),
        ("Подставь отдельно каждый из четырёх входов. Дополнительное ограничение области важнее естественной области полинома.",
         "D содержит все заданные x, а E — только полученные y без повторов; это не интервалы между крайними числами."),
        (f"Из условия берём ровно D={finite(xs)}.",
         f"Последовательная подстановка даёт выходы {', '.join(n(y) for y in ys)}.",
         f"Убираем повторяющиеся выходы: E={finite(ys)}. Одни и те же выходы у разных входов не мешают функции."),
        table={"x":[float(x) for x in xs], "fields":[f"y{index}" for index in range(4)]})


def table_to_formula(i, j):
    xs = [Q(i-5,2)+value for value in (-2,-1,1,3)]
    c = Q(j-4,2)
    if i % 3 == 0:
        formula, ys = n(c), [c]*4
    elif i % 3 == 1:
        m = Q(i-5,2)
        formula, ys = f"({n(m)})*x+({n(c)})", [m*x+c for x in xs]
    else:
        h = Q(i-5,2)
        formula, ys = f"(x-({n(h)}))^2+({n(c)})", [(x-h)**2+c for x in xs]
    points = list(zip(xs,ys))
    first_slope=(ys[1]-ys[0])/(xs[1]-xs[0])
    second_slope=(ys[2]-ys[1])/(xs[2]-xs[1])
    coefficient_a=(second_slope-first_slope)/(xs[2]-xs[0])
    coefficient_b=first_slope-coefficient_a*(xs[0]+xs[1])
    coefficient_c=ys[0]-coefficient_a*xs[0]**2-coefficient_b*xs[0]
    return task(
        f"Таблица содержит пары {pairs_text(points)}. Известно дополнительно: искомое правило является полиномом степени не выше 2. "
        "Восстанови полное выражение от x, подходящее ко всем четырём строкам. Без ограничения класса формулу по конечной таблице однозначно угадать нельзя.",
        {"formula":formula}, [field("formula","expression","Полином степени не выше 2, без y=")],
        ("Проверь постоянное, линейное и квадратичное правило. Четыре входа различны, поэтому полином степени не выше 2 определяется ими однозначно, если существует.",
         "Найденное выражение обязано дать все четыре выхода. Совпадения только в одной или двух строках недостаточно."),
        (f"Обозначаем правило ax²+bx+c. Наклоны между первыми двумя парами строк равны {n(first_slope)} и {n(second_slope)}.",
         f"Разность наклонов равна a·(x₂−x₀), откуда a=({n(second_slope)}−({n(first_slope)}))/({n(xs[2])}−({n(xs[0])}))={n(coefficient_a)}.",
         f"Затем b={n(coefficient_b)}, c={n(coefficient_c)}; получается выражение {formula}. Нулевые коэффициенты допустимы.",
         f"Проверяем также четвёртую строку: x={n(xs[3])} даёт y={n(ys[3])}; все четыре пары {pairs_text(points)} согласованы."),
        given=points_given(points,True))


def graph_to_formula(i, j):
    m, b = Q(i-5,2), Q(j-4,2)
    left, right = -Q(j+2,2), Q(i+2,2)
    closed_left, closed_right = i % 2 == 0, j % 2 == 0
    y_left, y_right = m*left+b, m*right+b
    formula = f"({n(m)})*x+({n(b)})"
    domain = intervals([(left,right,closed_left,closed_right)])
    image = intervals([segment_image(y_left,y_right,closed_left,closed_right)])
    return task(
        f"График функции состоит только из отрезка прямой {segment_text((left,y_left),(right,y_right),closed_left,closed_right)}. Открытые концы не входят. "
        "Найди правило — полином степени не выше 1 — и полные D, E. Координаты концов подписаны, других точек за отрезком нет.",
        {"formula":formula,"domain":domain,"range":image},
        [field("formula","expression","Линейное или постоянное выражение от x"),*set_fields()],
        ("Вычисли наклон по двум подписанным концам, затем свободный член. Открытый конец всё равно задаёт положение прямой.",
         "Спроецируй график на обе оси. При отрицательном наклоне левый конец даёт верхнюю границу E; у горизонтального отрезка E — одно число."),
        (f"Наклон по концам равен ({n(y_right)}−({n(y_left)}))/({n(right)}−({n(left)}))={n(m)}.",
         f"Подстановка конца даёт b={n(b)}, поэтому правило {formula}.",
         f"Проекции с учётом включённых концов: D={domain}, E={image}."),
        given={"mode":"segments","segments":[segment((left,y_left),(right,y_right),closed_left,closed_right)],"showTable":False})


def graph_segments_ranges(i, j):
    left, base = Q(i-5,2), Q(j-4,2)
    split, start, right = left+2, left+(2 if j%2 else 3), left+5
    c1, c2, c3, c4 = i%2==0, False, False, j%3==0
    a,b,c,d = base, base+(i%3-1)*2, base+1, base+(j%3-1)*2
    domain = intervals([(left,split,c1,c2),(start,right,c3,c4)])
    image = intervals([segment_image(a,b,c1,c2),segment_image(c,d,c3,c4)])
    segments=[segment((left,a),(split,b),c1,c2),segment((start,c),(right,d),c3,c4)]
    return task(
        f"График задан ровно двумя отрезками: {segment_text((left,a),(split,b),c1,c2)}; {segment_text((start,c),(right,d),c3,c4)}. "
        "Найди все D и E как объединения промежутков. Разрыв по x не обязан давать разрыв по y; между частями график не достраивается.",
        {"domain":domain,"range":image},set_fields(),
        ("Сначала выпиши проекции каждого отдельного отрезка на ось x и на ось y.",
         "Затем объедини проекции. Если одно y достигается внутри другого отрезка, открытый конец первого отрезка не исключает это y из E."),
        (f"Проекции частей на Ox объединяются в D={domain}.",
         "Для каждого негоризонтального отрезка определяем меньшую и большую ординаты с соответствующими флагами; горизонтальный даёт одно достигнутое число.",
         f"Объединение обеих проекций на Oy даёт E={image}; общие значения не повторяем."),
        given={"mode":"segments","segments":segments,"showTable":False})


def affine_interval_ranges(i, j):
    m,b = Q(i-5,2), Q(j-4,2)
    left,right = -Q(j+2,2), Q(i+2,2)
    cl,cr = i%2==0,j%2==0
    domain = intervals([(left,right,cl,cr)])
    image = intervals([segment_image(m*left+b,m*right+b,cl,cr)])
    return task(
        f"Функция y=({n(m)})*x+({n(b)}) определена только при x∈{domain}. Найди полные D и E. "
        "Если правило постоянно, множество выходов всё равно непусто при непустой области.",
        {"domain":domain,"range":image},set_fields(),
        ("При положительном коэффициенте правило возрастает, при отрицательном убывает. При нулевом коэффициенте все входы дают одно число.",
         "Для убывающего правила поменяй порядок значений границ и их открытость. Константа достигается и внутри открытого интервала."),
        (f"Дополнительное ограничение задаёт D={domain}.",
         f"Значения на границах по формуле: {n(m*left+b)} и {n(m*right+b)}; наклон равен {n(m)}.",
         f"С учётом направления изменения и достижимости концов получаем E={image}."))


def quadratic_image(h,c,domain):
    images=[]
    for left,right,cl,cr in domain:
        yl,yr=(left-h)**2+c,(right-h)**2+c
        max_y=max(yl,yr)
        max_closed=yl==max_y and cl or yr==max_y and cr
        if left < h < right or left==h and cl or right==h and cr:
            min_y,min_closed=c,True
        else:
            min_y=min(yl,yr)
            min_closed=yl==min_y and cl or yr==min_y and cr
        images.append((min_y,max_y,bool(min_closed),bool(max_closed)))
    return images


def quadratic_interval_ranges(i,j):
    h,c=Q(i-5,2),Q(j-4,2)
    case=(i+j)%5
    cl,cr=i%2==0,j%2==0
    domains=(
        [(h-2,h+3,cl,cr)],
        [(h-4,h-1,cl,cr)],
        [(h+1,h+4,cl,cr)],
        [(h-2,h,cl,False),(h,h+2,False,cr)],
        [(h-2,h+1,cl,False),(h+1,h+2,False,cr)],
    )
    domain_parts=domains[case]
    domain=intervals(domain_parts)
    image=intervals(quadratic_image(h,c,domain_parts))
    return task(
        f"Функция y=(x-({n(h)}))^2+({n(c)}) определена только при x∈{domain}. Найди полные D и E. "
        "Учти вершину, выколотые входы и возможность получить одинаковый выход при двух разных x.",
        {"domain":domain,"range":image},set_fields(),
        ("Вершина имеет абсциссу h. Проверь, входит ли она в заданную область; нельзя всегда искать минимум только на концах.",
         "У симметричных входов h−t и h+t одинаковый выход. Исключение одного из них не убирает y, если второй вход остаётся."),
        (f"Ограничение из условия даёт D={domain}, вершина O({n(h)};{n(c)}).",
         f"Для каждой части области сравниваем квадраты расстояний от h; значение {n(c)} достигается только если h входит в D.",
         f"Объединяя достигаемые выходы обеих ветвей и проверяя альтернативные прообразы выколотых точек, получаем E={image}."))


def graph_horizontal_ranges(i,j):
    a,b=Q(i-5,2),Q(j-4,2)
    y2,y3=b+i%3,b+j%3
    cl,cr=i%2==0,j%2==0
    segments=[segment((a,b),(a+2,b),cl,cr),segment((a+3,y2),(a+5,y2),False,False)]
    point=(a+6,y3)
    domain=intervals([(a,a+2,cl,cr),(a+3,a+5,False,False),(a+6,a+6,True,True)])
    image=finite([b,y2,y3])
    return task(
        f"График состоит из отрезков {segment_text((a,b),(a+2,b),cl,cr)}; {segment_text((a+3,y2),(a+5,y2),False,False)} "
        f"и отдельной закрашенной точки ({n(point[0])};{n(point[1])}). "
        "Найди полные D и E. Концы отрезка могут быть открыты, но его внутренние точки остаются; конечное множество можно записать в фигурных скобках.",
        {"domain":domain,"range":image},set_fields(),
        ("На оси x учитываются обе части и изолированная точка. Одиночное значение записывай как {a}.",
         "Каждый непустой горизонтальный отрезок даёт ровно одну ординату, даже если оба конца выколоты. Повторяющиеся ординаты указывай один раз."),
        (f"Проекции на Ox и отдельный вход точки дают D={domain}.",
         f"Горизонтальные части дают выходы {n(b)} и {n(y2)}, отдельная точка — {n(y3)}.",
         f"После удаления повторов E={image}; интервал между разными ординатами не заполнен."),
        given={"mode":"segments","segments":segments,"points":[[float(point[0]),float(point[1])]],"showTable":False})


def reciprocal_interval_ranges(i,j):
    h,b=Q(i-5,2),Q(j-4,2)
    a=Q((i%4+1)*(-1 if i%2 else 1))
    left,right=h-Q(j+2,2),h+Q(i+2,2)
    cl,cr=i%2==0,j%2==0
    restricted=intervals([(left,right,cl,cr)])
    domain=intervals([(left,h,cl,False),(h,right,False,cr)])
    yl,yr=a/(left-h)+b,a/(right-h)+b
    images=[(-inf,yl,False,cl),(yr,inf,cr,False)] if a>0 else [(yl,inf,cl,False),(-inf,yr,False,cr)]
    image=intervals(images)
    return task(
        f"Для y=({n(a)})/(x-({n(h)}))+({n(b)}) разрешены только входы x∈{restricted}. "
        "Найди полные D и E с учётом нуля знаменателя. Бесконечность не включается в промежуток.",
        {"domain":domain,"range":image},set_fields(),
        ("Сначала исключи x=h из разрешённого интервала: в этой точке знаменатель равен нулю.",
         "По разные стороны полюса значения уходят к разным бесконечностям. Найди значения на внешних границах и учти, включены ли эти границы."),
        (f"Знаменатель обращается в нуль при x={n(h)}, поэтому D={domain}.",
         f"На внешних границах получаем {n(yl)} и {n(yr)}; знак числителя {n(a)} определяет направление неограниченного изменения каждой ветви.",
         f"Объединяем образы двух ветвей: E={image}. Значение {n(b)} не достигается, поскольку ненулевой числитель не даёт нулевую дробь."))


BODY=material(
    "Функцию можно описать словами, формулой, таблицей и графиком. Связывай эти способы, проверяй единственность выхода и находи все допустимые входы и все достигаемые выходы.",
    ("Функция каждому входу x из области определения D сопоставляет ровно один выход y. Разным входам разрешено иметь одинаковый выход, в том числе у постоянной функции. Повтор одной и той же пары не нарушает определение, но два различных y у одного x нарушают.",
     "На графике вертикальная прямая x=a не должна пересекать заданное множество более чем в одной точке. У отдельного набора точек между ними нет графика: соединять их можно только по явно заданному правилу. D — проекция графика на Ox, E — на Oy.",
     "Четыре способа задания: словесное правило переводится в формулу с сохранением порядка действий; подстановка входов даёт таблицу; пара (x;y) из таблицы становится точкой графика; по графику читают допустимые входы, выходы и форму зависимости.",
     "По конечной таблице без дополнительных условий нельзя единственным образом восстановить формулу для всех x. Через те же точки проходят разные функции. Указанный класс, например полином степени не выше 2 при трёх и более различных входах, делает восстановление определённой задачей.",
     "Ограничение области в условии обязательно: формула полинома может допускать все действительные x, но если функция задана только на четырёх входах, D и E конечны. Множества записывают без повторов: {−1;0;2}; пустое множество — ∅.",
     "На интервале круглая скобка исключает границу, квадратная включает. Для возрастающей прямой порядок выходов границ сохраняется, для убывающей меняется. У постоянной функции на любом непустом интервале E={c}, даже если оба конца открыты.",
     "У параболы y=(x−h)²+c минимум c достигается в вершине, только если x=h разрешён. На ограниченной области учитывай и концы, и вершину. Если один из входов h±t исключён, второй может по-прежнему давать тот же выход c+t²; дырка в D не обязательно создаёт дырку в E.",
     "Для нескольких частей графика объединяй их проекции. Открытый конец одной части не исключает выход, достигнутый внутри другой. Горизонтальный отрезок даёт одну ординату, изолированная точка — один дополнительный вход и выход.",
     "У y=a/(x−h)+b при a≠0 запрещён x=h. Ограниченный интервал, пересекающий полюс, распадается на две части; их образы могут быть неограниченными. Значение b не достигается. Бесконечные границы всегда открыты."),
    (("Правило «умножь вход на −2 и прибавь 3» задано только на входах −1,0,2. Перейди от слов к формуле, таблице и графику.",
      "Сначала умножаем, затем прибавляем: y=−2x+3. Скобки вокруг −2x+3 целиком не требуются; порядок действий уже задан.",
      "Подставляем каждый вход: при x=−1 выход 5, при x=0 выход 3, при x=2 выход −1. Таблица: (−1;5),(0;3),(2;−1).",
      "График данной функции состоит ровно из этих трёх отдельных точек: D={−1;0;2}, E={−1;3;5}. Соединять их нельзя: только если отдельно разрешить все действительные входы, то же правило даст полную прямую."),
     ("Восстанови полином степени не выше 2 по таблице (−1;6),(0;3),(1;2),(2;3).",
      "Пишем ax²+bx+c. Строка x=0 даёт c=3; строки x=−1 и x=1 дают a−b=3 и a+b=−1.",
      "Складываем уравнения: 2a=2, поэтому a=1. Из a+b=−1 следует b=−2. Получается y=x²−2x+3.",
      "Проверяем четвёртую строку: при x=2 получаем 4−4+3=3. Единственность относится только к указанному классу полиномов, а не ко всем возможным функциям."),
     ("Пары (1;4),(2;4),(3;5): функция ли это и каковы D,E?",
      "Все три входа различны, каждому назначен ровно один выход. Повтор выхода 4 допустим.",
      "D={1;2;3}; между отдельными входами дополнительных точек нет.",
      "E={4;5}, соответствие является функцией. Если добавить (2;7), у входа 2 возникнут разные выходы и функция перестанет задаваться."),
     ("Найди D,E для y=−2x+3 при x∈(−1;2].",
      "Область уже ограничена: D=(−1;2]. При x=−1 получился бы выход 5, но этот вход не включён.",
      "При x=2 достигается выход −1. Правило убывает, поэтому порядок выходов границ меняется.",
      "E=[−1;5). Нижняя граница достигается, верхняя нет."),
     ("Найди E для y=x² при D=[−2;1) U (1;2].",
      "Вход 1 исключён, но вход −1 остаётся и даёт тот же выход 1.",
      "Вершина x=0 включена: минимум 0 достигается. Входы −2 и 2 дают максимум 4.",
      "Все промежуточные выходы достигаются: E=[0;4]. Если вместо 1 исключить вершину 0, диапазон станет (0;4]."),
     ("Найди D,E для y=1/x при разрешённых x∈[−2;2].",
      "Ноль знаменателя исключаем: D=[−2;0) U (0;2].",
      "Левая ветвь даёт (−inf;−1/2], правая — [1/2;+inf).",
      "Итак, E=(−inf;−1/2] U [1/2;+inf); между −1/2 и 1/2 подходящих выходов нет.")),
    (("Два одинаковых y запрещают функцию.","Запрещены разные y у одного и того же x, а одинаковые выходы у разных входов разрешены."),
     ("Заменяю конечный набор точек сплошным графиком.","Отдельные точки не соединяются без дополнительного правила; D и E остаются конечными."),
     ("Смотрю только на концы параболы.","Проверь вершину внутри области и альтернативные прообразы выколотого входа."),
     ("Выколотый конец всегда убирает соответствующий y.","Этот y может достигаться в другой точке графика или внутри горизонтального отрезка."),
     ("Угадываю единственную формулу по нескольким строкам таблицы.","Нужен указанный класс правил; иначе существует много разных продолжений.")),
    (("Пары (0;2),(1;2),(2;2) задают функцию? Каково E?","Да. E={2}; постоянная функция разрешена."),
     ("У y=3 на x∈(0;1) выход 3 достигается?","Да, в каждой внутренней точке. E={3}."),
     ("У y=x² на [−2;2] исключили только x=1. Исчезло ли y=1?","Нет, его даёт x=−1."),
     ("У y=(x−1)²+2 область (1;3]. Достигается ли 2?","Нет, вершина исключена. E=(2;6].")))

TOPICS=[{"id":TOPIC_ID,"grade":7,"section":"Функции и множества","title":"Функция: таблица, график и множества значений",
         "description":BODY["intro"],"formula":r"$x\in D\ \mapsto\ y=f(x)\in E$","lesson":BODY,"order":340,
         "sat":"","satReady":False,"prerequisites":["g7-course-functions"]}]
FAMILIES={TOPIC_ID:(table_relation,graph_relation,verbal_to_table,formula_to_table,table_to_formula,graph_to_formula,
                    graph_segments_ranges,affine_interval_ranges,quadratic_interval_ranges,graph_horizontal_ranges,reciprocal_interval_ranges)}
LEVELS_BY_TOPIC={TOPIC_ID:("easy","easy","medium","medium","hard","medium","hard","medium","hard","medium","hard")}
GOAL_EVIDENCE=[
    {"subject":"algebra","code":"7.4.1.1","topic":TOPIC_ID,"status":"F","evidence":"Самостоятельно классифицируются соответствия по таблице и несоединённым точкам, указываются все неоднозначные входы, допускаются постоянные функции и повторяющиеся выходы."},
    {"subject":"algebra","code":"7.4.1.2","topic":TOPIC_ID,"status":"F","evidence":"Есть переходы словесное правило→формула/таблица, формула→таблица, таблица→формула в явно ограниченном классе полиномов и график→формула; вводятся все значения и полные выражения."},
    {"subject":"algebra","code":"7.4.1.3","topic":TOPIC_ID,"status":"F","evidence":"Полностью вводятся D и E конечных соответствий, прямых/горизонтальных и составных графиков, ограниченных парабол с выколотыми входами и дробной функции с полюсом. Учитываются вершина, отдельные точки и несколько прообразов выхода."},
]
