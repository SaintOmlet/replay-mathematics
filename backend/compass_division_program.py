"""A finite, exact induction certificate for an unbounded construction loop.

n is a formal integer >= 2, never a sampled input or a list-size limit.
The learner authors two polynomial coordinate invariants and actual operation
references. Curve incidence, forward branches, finite intersections and interval
claims are checked as identities in independent b,u,n,k. The only geometric
inference beyond these identities is induction over the specified integer loops.
This is a bounded program language, not a universal constructible-number field.
"""
import json
import re
from fractions import Fraction as Q

from .curriculum_extensions import material
from .expressions import Expression, polynomial_syntax, add, multiply
from .grading import AnswerError

TOPIC_ID = 'g8-universal-compass-division-program'
LEGACY_LESSONS = {}
VARIABLES = ('b', 'u', 'n', 'k')
ZERO = (0, 0, 0, 0)
ONE = {ZERO: Q(1)}
OPERATION = re.compile(r'(line|circle|intersection)\(([A-Za-z][A-Za-z0-9]*)(?:,([A-Za-z][A-Za-z0-9]*))(?:,([A-Za-z][A-Za-z0-9]*))?\)\Z')
OPERATIONS = {
    'auxLineOp': ('line', ('A', 'U1')),
    'auxCircleOp': ('circle', ('Uk', 'A', 'U1')),
    'auxIntersectionOp': ('intersection', ('auxLine', 'auxCircle')),
    'bridgeCircle1Op': ('circle', ('U1', 'Un', 'B')),
    'bridgeCircle2Op': ('circle', ('B', 'Un', 'U1')),
    'bridgeIntersectionOp': ('intersection', ('bridgeCircle1', 'bridgeCircle2')),
    'cutLineOp': ('line', ('U1', 'W')),
    'baseLineOp': ('line', ('A', 'B')),
    'firstIntersectionOp': ('intersection', ('baseLine', 'cutLine')),
    'partCircleOp': ('circle', ('Pk', 'A', 'P1')),
    'partIntersectionOp': ('intersection', ('baseLine', 'partCircle')),
}
LABELS = {
    'auxX': 'x координата инварианта U_k',
    'auxY': 'y координата инварианта U_k',
    'bridgeX': 'x построенной точки W двух окружностей',
    'bridgeY': 'y построенной точки W двух окружностей',
    'partX': 'Числитель n·x(P_k); общий знаменатель n задан',
    'partY': 'Числитель n·y(P_k); общий знаменатель n задан',
    'auxStepSquared': '|U_(k+1)−U_k|²',
    'auxAdvance': '(U_(k+1)−U_k)·(U1−A): положительная ветвь',
    'bridgeArea': 'det(W−U1,W−B): конечное поперечное пересечение окружностей',
    'cutDet': 'det(B−A,W−U1): единственное пересечение прямых',
    'partStepSquared': '|n·P_(k+1)−n·P_k|²',
    'partAdvance': '(n·P_(k+1)−n·P_k)·(B−A): положительная ветвь',
    'startGap': '(n·P_k−n·A)·(B−A): положительно при 1≤k<n',
    'endGap': '(n·B−n·P_k)·(B−A): положительно при 1≤k<n',
    'outputCount': 'Количество внутренних построенных точек P_k, 1≤k<n',
}
OP_LABELS = {
    'auxLineOp': 'Прямая вспомогательного луча: line(точка,точка)',
    'auxCircleOp': 'Повтор для 1≤k<n: circle(центр,конец радиуса,конец радиуса)',
    'auxIntersectionOp': 'U_(k+1): intersection(две предыдущие кривые)',
    'bridgeCircle1Op': 'Первая окружность для W',
    'bridgeCircle2Op': 'Вторая окружность для W',
    'bridgeIntersectionOp': 'Построй W пересечением двух окружностей',
    'cutLineOp': 'Прямая через U1 и построенную W',
    'baseLineOp': 'Прямая исходного отрезка',
    'firstIntersectionOp': 'P1 пересечением двух построенных прямых',
    'partCircleOp': 'Повтор для 1≤k<n: окружность для следующей P_(k+1)',
    'partIntersectionOp': 'P_(k+1) пересечением прямой и окружности',
}


def fail(message='Не удалось проверить общую программу построения.'):
    raise AnswerError(message)


def fields():
    return ([dict(key=key, label=label, kind='expression', variables=list(VARIABLES), polynomialOnly=True)
             for key, label in LABELS.items()] +
            [dict(key=key, label=OP_LABELS[key], kind='operation') for key in OPERATIONS])


def frame(i, j):
    return dict(p=i + 1, q=j + 1, sx=-1 if i % 2 else 1,
                sy=-1 if j % 2 else 1, tx=i - 5, ty=j - 5)


def descriptor(i, j):
    g = frame(i, j)
    ex, vy = g['sx'] * g['p'], g['sy'] * g['q']
    return dict(kind='compass_division_program', given=g,
                source={'A': [str(g['tx']), str(g['ty'])],
                        'B': [f"{g['tx']}+({ex})*b", str(g['ty'])],
                        'U1': [str(g['tx']), f"{g['ty']}+({vy})*u"]},
                assumptions=['b>0', 'u>0', 'n is integer', 'n>=2'],
                output='P_k for every integer 1<=k<n; endpoint P_n=B',
                fields=fields())


def source(response):
    if not isinstance(response, dict) or response.get('kind') != 'compass_division_program':
        fail('Неизвестный формат общей программы построения.')
    g = response.get('given')
    keys = {'p', 'q', 'sx', 'sy', 'tx', 'ty'}
    if not isinstance(g, dict) or set(g) != keys or any(type(g[key]) is not int for key in keys):
        fail('Параметры системы координат повреждены.')
    if not 1 <= g['p'] <= 10 or not 1 <= g['q'] <= 10 or response != descriptor(g['p'] - 1, g['q'] - 1):
        fail('Исходные точки, строгие условия и поля должны совпадать с задачей.')
    return g


def polynomial(raw):
    if not isinstance(raw, str) or not raw.strip() or len(raw) > 240:
        fail('Каждое поле — непустая строка до240 знаков.')
    value = Expression(raw, VARIABLES)
    if not polynomial_syntax(value):
        fail('Нужен многочлен: знаменатель n уже задан для P_k; переменное деление запрещено.')
    numerator, denominator = value.value
    if set(denominator) != {ZERO}:
        fail('Разрешено делить только на ненулевую числовую константу.')
    result = {power: coefficient / denominator[ZERO] for power, coefficient in numerator.items() if coefficient}
    if len(result) > 96 or any(sum(power) > 4 or max(c.numerator.bit_length(), c.denominator.bit_length()) > 192 for power, c in result.items()):
        fail('Допустим многочлен степени до4 с ограниченными коэффициентами.')
    return result


def parse_operation(raw):
    if not isinstance(raw, str) or len(raw) > 240:
        fail('Операция задаётся короткой строкой line/circle/intersection с именами объектов.')
    match = OPERATION.fullmatch(re.sub(r'\s+', '', raw))
    if not match:
        fail('Запиши line(A,U1), circle(Uk,A,U1) или intersection(auxLine,auxCircle); свободных точек и parallel нет.')
    operation = match.group(1)
    refs = tuple(ref for ref in match.groups()[1:] if ref is not None)
    if len(refs) != (3 if operation == 'circle' else 2):
        fail('Неверное число ссылок операции.')
    return operation, refs


def parse(raw, response):
    source(response)
    if not isinstance(raw, str) or not raw.strip() or len(raw) > 8192:
        fail('Общий сертификат должен занимать до8192 знаков.')
    def unique(pairs):
        result = dict(pairs)
        if len(result) != len(pairs):
            fail('Повторяющиеся поля запрещены.')
        return result
    try:
        value = json.loads(raw, object_pairs_hook=unique)
    except (ValueError, RecursionError):
        fail('Не удалось прочитать общий сертификат.')
    if not isinstance(value, dict) or set(value) != set(LABELS) | set(OPERATIONS):
        fail('Нужны все координаты, операции и свидетели программы без лишних полей.')
    return value, {key: polynomial(value[key]) for key in LABELS}, {key: parse_operation(value[key]) for key in OPERATIONS}


def neg(a):
    return {power: -coefficient for power, coefficient in a.items()}


def sub(a, b):
    return add(a, neg(b))


def vector_sub(a, b):
    return tuple(sub(x, y) for x, y in zip(a, b))


def vector_scale(a, factor):
    return tuple(multiply(x, factor) for x in a)


def dot(a, b):
    return add(multiply(a[0], b[0]), multiply(a[1], b[1]))


def cross(a, b):
    return sub(multiply(a[0], b[1]), multiply(a[1], b[0]))


def substitute(poly, variable, replacement):
    """Exact polynomial substitution, used at k=0,1,n and k+1."""
    index = VARIABLES.index(variable)
    result = {}
    for powers, coefficient in poly.items():
        remaining = list(powers)
        exponent = remaining[index]
        remaining[index] = 0
        term = {tuple(remaining): coefficient}
        for _ in range(exponent):
            term = multiply(term, replacement)
        result = add(result, term)
    return result


def at(point, value):
    return tuple(substitute(coordinate, 'k', value) for coordinate in point)


def operations_valid(actual):
    # This bounded language deliberately fixes the construction skeleton, but
    # the learner supplies each actual op and its named backward references.
    # Only endpoint order / order of two intersection operands is immaterial.
    for key, (wanted, refs) in OPERATIONS.items():
        operation, provided = actual[key]
        if operation != wanted:
            return False
        if operation == 'circle':
            if provided[0] != refs[0] or sorted(provided[1:]) != sorted(refs[1:]):
                return False
        elif sorted(provided) != sorted(refs):
            return False
    return True


def matches(raw, response, target=None):
    if raw is None:
        return False
    g = source(response)
    _, actual, operations = parse(raw, response)
    if not operations_valid(operations):
        return False
    pol = polynomial
    n, k = pol('n'), pol('k')
    next_index = pol('k+1')
    A = (pol(str(g['tx'])), pol(str(g['ty'])))
    e = (pol(f"{g['sx'] * g['p']}*b"), {})
    v = ({}, pol(f"{g['sy'] * g['q']}*u"))
    B = tuple(add(a, x) for a, x in zip(A, e))
    U1 = tuple(add(a, x) for a, x in zip(A, v))
    U = (actual['auxX'], actual['auxY'])
    nextU, Un = at(U, next_index), at(U, n)
    W = (actual['bridgeX'], actual['bridgeY'])
    N = (actual['partX'], actual['partY'])  # N_k = n P_k, denominator n > 0.
    nextN, N1 = at(N, next_index), at(N, ONE)
    nA, nB, nU1 = vector_scale(A, n), vector_scale(B, n), vector_scale(U1, n)
    aux_step = vector_sub(nextU, U)
    part_step = vector_sub(nextN, N)
    bridge_direction = vector_sub(W, U1)

    # First genuine loop. Initial source points are available; each next U
    # belongs to line(A,U1) and circle(Uk,A,U1). The positive dot witness
    # selects the forward intersection, not the already known Uk-1.
    if at(U, {}) != A or at(U, ONE) != U1:
        return False
    if cross(v, vector_sub(U, A)) or cross(v, vector_sub(nextU, A)):
        return False
    if actual['auxStepSquared'] != dot(aux_step, aux_step) or actual['auxStepSquared'] != dot(v, v):
        return False
    if actual['auxAdvance'] != dot(aux_step, v) or actual['auxAdvance'] != dot(v, v):
        return False

    # Actual two-circle parallelogram construction. W is not introduced as a
    # free vector or a 'parallel' primitive. Incidences establish its origin.
    if dot(vector_sub(W, U1), vector_sub(W, U1)) != dot(vector_sub(Un, B), vector_sub(Un, B)):
        return False
    if dot(vector_sub(W, B), vector_sub(W, B)) != dot(vector_sub(Un, U1), vector_sub(Un, U1)):
        return False
    if cross(bridge_direction, vector_sub(B, Un)):
        return False
    signed_scale = g['sx'] * g['sy'] * g['p'] * g['q']
    area_expected = pol(f'{-signed_scale}*b*u*(n-1)')
    det_expected = pol(f'{-signed_scale}*b*u*n')
    if actual['bridgeArea'] != cross(vector_sub(W, U1), vector_sub(W, B)) or actual['bridgeArea'] != area_expected:
        return False
    if actual['cutDet'] != cross(e, bridge_direction) or actual['cutDet'] != det_expected:
        return False
    # b,u>0,n>=2,p,q>=1: both displayed monomials are nonzero. Thus the
    # bridge circles are distinct, have positive radii and intersect finitely
    # at W; the cut line and base line have one finite intersection.

    # First part is constructed by intersection(baseLine,cutLine). Clearing
    # only n>0 gives these exact line incidences; there are no hidden poles.
    if at(N, {}) != nA or cross(e, vector_sub(N1, nA)) or cross(bridge_direction, vector_sub(N1, nU1)):
        return False
    if cross(e, vector_sub(N, nA)) or cross(e, vector_sub(nextN, nA)):
        return False
    first_radius = dot(vector_sub(N1, nA), vector_sub(N1, nA))
    base_squared = dot(e, e)
    if first_radius != base_squared:
        return False
    # Second genuine loop: circle(Pk,A,P1) and the base line construct each
    # next point. Positive advance chooses the forward branch, including Pn.
    if actual['partStepSquared'] != dot(part_step, part_step) or actual['partStepSquared'] != first_radius:
        return False
    if actual['partAdvance'] != dot(part_step, e) or actual['partAdvance'] != base_squared:
        return False
    if at(N, n) != nB:
        return False

    # A deliberately small, sound positivity rule: compare to these explicit
    # products of positive factors, not a sampled/heuristic inequality solver.
    # In the output interval 1<=k<n, k and n-k are positive integers. This
    # proves all n-1 points strictly internal; positive advance makes them
    # distinct, ordered, and consecutive circle radii give equal part lengths.
    if actual['startGap'] != dot(vector_sub(N, nA), e) or actual['startGap'] != multiply(k, base_squared):
        return False
    if actual['endGap'] != dot(vector_sub(nB, N), e) or actual['endGap'] != multiply(pol('n-k'), base_squared):
        return False
    return actual['outputCount'] == pol('n-1')


def sample(i, j):
    g = frame(i, j)
    ex, vy = g['sx'] * g['p'], g['sy'] * g['q']
    signed_scale = ex * vy
    result = dict(auxX=str(g['tx']), auxY=f"{g['ty']}+({vy})*k*u",
                  bridgeX=f"{g['tx']}+({ex})*b", bridgeY=f"{g['ty']}+({vy})*(1-n)*u",
                  partX=f"{g['tx']}*n+({ex})*k*b", partY=f"{g['ty']}*n",
                  auxStepSquared=f'{vy * vy}*u^2', auxAdvance=f'{vy * vy}*u^2',
                  bridgeArea=f'{-signed_scale}*b*u*(n-1)', cutDet=f'{-signed_scale}*b*u*n',
                  partStepSquared=f'{ex * ex}*b^2', partAdvance=f'{ex * ex}*b^2',
                  startGap=f'{ex * ex}*k*b^2', endGap=f'{ex * ex}*(n-k)*b^2', outputCount='n-1')
    result.update({key: operation + '(' + ','.join(refs) + ')' for key, (operation, refs) in OPERATIONS.items()})
    return result


def describe(raw, response):
    try:
        value, _, _ = parse(raw, response)
        return 'Все целые n≥2: U_k=(' + value['auxX'] + ';' + value['auxY'] + '), P_k=(' + value['partX'] + ';' + value['partY'] + ')/n; два цикла и n−1 внутренних точек.'
    except (AnswerError, ValueError, TypeError):
        return '—'


def make(i, j):
    response = descriptor(i, j)
    prompt = ('Раздели отрезок AB на ЛЮБОЕ целое n≥2 посредством общей программы циркуля и линейки. '
              'n — формальный параметр без верхнего предела; не перечисляй n точек. b,u>0 — независимые длины. '
              'Даны A=' + str(response['source']['A']) + ', B=' + str(response['source']['B']) + ', U1=' + str(response['source']['U1']) + '. '
              'Если исходно дан только AB, сначала составь уже изученный граф перпендикуляра через A и перенеси на него радиус AB; он создаёт такой U1 с AU1=AB. В этих осях это положительная специализация u=p*b/q, а не получение произвольной независимой длины из AB. '
              'Напиши свои полиномиальные координатные инварианты U_k и P_k. Для P_k вводи два числителя при уже заданном знаменателе n. '
              'Программа: U0=A,U1 дан; для каждого 1≤k<n построй auxCircle с центром Uk и радиусом AU1, затем U_(k+1) пересечением с auxLine. '
              'После цикла Un доступен. Построй bridgeCircle1 с центром U1 радиусом UnB и bridgeCircle2 с центром B радиусом UnU1; их пересечение W должно дать прямую U1W, параллельную UnB. '
              'Параллель — результат двух окружностей и проверяемого определителя, не разрешённая примитивная команда. '
              'Построй cutLine и baseLine, затем P1 их пересечением. Для каждого 1≤k<n построй partCircle с центром Pk радиусом AP1 и следующую P_(k+1) пересечением с baseLine. '
              'Итог — вся семья P_k при 1≤k<n и конечное равенство P_n=B. Впиши действительные операции line/circle/intersection с доступными именами, координаты и точные свидетели. '
              'Все равенства проверяются тождественно, включая ненулевые определители, выбор продвижения вперёд и строгую внутренность. '
              'Допустимы многочлены от b,u,n,k степени≤4 и деление на числовые константы; variable/n, скрытые сокращения и числовая выборка не заменяют доказательство.')
    return dict(ru=prompt, en=prompt, response=response, answer=json.dumps(sample(i, j), separators=(',', ':')),
                hints=['Инвариант первого цикла: U_k=A+k(U1−A). Проверь базу и оба уравнения пересечения для k+1.',
                       'У W=U1+B−Un равны нужные расстояния до U1 и B. Проверяй и оба круга, и ненулевую площадь двух радиусов.',
                       'После первого пересечения инвариант второго цикла имеет знаменатель n. Строгие промежутки имеют положительные множители k и n−k.'],
                solution=['Общий сертификат, не список числовых точек: ' + json.dumps(sample(i, j), ensure_ascii=False),
                          'Композиция от одного AB: l=line(A,B),c=circle(A,A,B),C=intersection(l,c) на противоположном от B луче; d=circle(B,B,C),e=circle(C,B,C),H=intersection(d,e); h=line(A,H),U1=intersection(h,c). Здесь C=2A−B, AH⊥AB,AU1=AB>0. Это допустимый восьмишаговый префикс ранее изученного построения перпендикуляра; выбирай нужную полуплоскость. Он задаёт u=p*b/q>0, и общий сертификат применим к этому частному случаю.',
                          'Первый цикл по индукции реально строит все U_k переносом AU1 на вспомогательной прямой. Продвижение исключает возврат к предыдущей точке.',
                          'Две окружности реально строят W; ненулевая площадь исключает совпадение/касание. Определитель базы и U1W ненулевой, поэтому их точка P1 существует и единственна.',
                          'Второй цикл переносит AP1 по AB. Тождества удостоверяют P_n=B и все n−1 различные внутренние точки в порядке от A к B при любом целом n≥2.'])


def general_division(i, j):
    return make(i, j)


BODY = material('Построй и докажи программу деления на любое целое n≥2, не ограничиваясь конечным списком примеров.',
    ('n — произвольный формальный целый параметр≥2. Одна конечная запись программы задаёт два конечных для каждого n цикла, поэтому число действий растёт с n без верхнего предела.',
     'В адаптированных осях AB горизонтален, AU1 вертикален; b,u>0. Переносы и отражения не меняют циркульно-линейные операции. Исходный вспомогательный пункт U1 дан в задаче.',
     'Чтобы начать с одного ненулевого AB, составь префикс из уже изученного построения перпендикуляра: l=line(A,B),c=circle(A,A,B),C=intersection(l,c) с C=2A−B; d=circle(B,B,C),e=circle(C,B,C),H=intersection(d,e); h=line(A,H),U1=intersection(h,c). Радиус BC=2AB даёт два конечных H, линия AH перпендикулярна AB. Точка U1 реально построена и AU1=AB; выбирается любая из двух полуплоскостей. Получено восемь допустимых действий. В данной масштабированной системе это u=p*b/q>0. Общий сертификат верен при независимых положительных b,u и потому при этой специализации; произвольную независимую длину из одного AB не получают.',
     'На каждом шаге первого цикла окружность с центром U_k и радиусом AU1 пересекает вспомогательную прямую в U_(k−1) и U_(k+1). Положительное продвижение выбирает следующую точку. База U0=A,U1 дана, инвариант U_k=A+k(U1−A) доказывается по индукции.',
     'После получения Un две окружности с центрами U1,B и радиусами UnB,UnU1 дают W=U1+B−Un. Она принадлежит обоим кругам. Ненулевой определитель радиусов доказывает конечное поперечное пересечение. Прямая U1W параллельна UnB по тождеству векторов.',
     'P1 получается реальным единственным пересечением U1W и AB. Ненулевой определитель имеет множители b,u,n. Отсюда P1=A+(B−A)/n; эту формулу нельзя сдать без графа окружностей и пересечений.',
     'Второй цикл строит следующую точку пересечением AB и окружности с центром P_k радиусом AP1. Положительное продвижение и постоянный радиус дают по индукции P_k=A+k(B−A)/n и P_n=B.',
     'Для каждого целого 1≤k<n множители k,n−k,b² строго положительны: точки лежат строго внутри AB, различны, упорядочены и их ровно n−1. Между последовательными точками одна и та же положительная длина AP1.',
     'Ввод ограничен полиномиальными инвариантами и фиксированным графом программы. Проверяются точные тождества, а не числовые подстановки. Это решает общее деление отрезка, но не заявляет поддержку всех конструктивных алгебраических полей или всех возможных программ.'),
    (('A=(0,0),B=(b,0),U1=(0,u). Как разделить на произвольное n?',
      'Первый инвариант U_k=(0,k·u). Окружности circle(U1,Un,B) и circle(B,Un,U1) дают W=(b,(1−n)u).',
      'det(B−A,W−U1)=−b·u·n≠0. Пересечение U1W с AB даёт P1=(b/n,0).',
      'Второй инвариант P_k=(k·b/n,0), конечная точка P_n=B. Внутренние промежутки имеют числители k·b² и(n−k)b².'),
     ('Начни с одного A=(0,0),B=(b,0), b>0. Откуда взять U1?',
      'Построй line(A,B) и circle(A,A,B); их второе пересечение C=(−b,0). Окружности circle(B,B,C) и circle(C,B,C) имеют радиус2b.',
      'Одна их точка H=(0,sqrt(3)b) определяет перпендикуляр line(A,H). Его пересечение с первой окружностью даёт U1=(0,b). Все пункты получены разрешёнными пересечениями.',
      'Применяй общую программу при u=b. В масштабированном отражённом варианте подставляется u=p*b/q>0; никаких новых независимых длин не требуется.'),
     ('A=(2,−3),B=(2−2b,−3),U1=(2,−3+3u). Меняет ли отражение результат?',
      'U_k=(2,−3+3ku),W=(2−2b,−3+3(1−n)u). Окружности и ссылки те же; их уравнения точны.',
      'Определитель базы и секущей равен6bun≠0. Ввод числителей второго инварианта: 2n−2kb и−3n.',
      'При n=17 или1009 та же программа строит16 или1008 внутренних точек; n не подставляется в общий сертификат.')),
    (('Ввожу только P_k=A+k(B−A)/n.','Нужны обе программы переноса радиуса, реальные две окружности для W, пересечения и все свидетели.'),
     ('Выбираю обратное пересечение с окружностью.','Равного расстояния недостаточно: положительное продвижение исключает возвращение назад.'),
     ('Проверяю n=8 и n=17.','Это примеры, а не доказательство для произвольного n. Требуются полиномиальные тождества и индукция.')),
    (('Почему циклы заканчиваются при любом n?','n — конечное целое; каждый цикл выполняет ровно n−1 повторов, без общего верхнего предела.'),
     ('Почему P_n не включена в число внутренних точек?','P_n=B — конец отрезка. Строго внутренние индексы1≤k<n дают ровно n−1 точек.'),
     ('Зачем нужны два определителя?','Один доказывает настоящее поперечное пересечение окружностей для W, другой — единственное конечное пересечение базы и секущей.')))
TOPICS = [dict(id=TOPIC_ID, grade=8, section='Общие программы построения', title='Раздели отрезок на любое n: два цикла и доказательство',
               description=BODY['intro'], formula='', lesson=BODY, order=487, sat='', satReady=False,
               prerequisites=['g8-compass-authored-proportions-and-angles'])]
FAMILIES = {TOPIC_ID: (general_division,)}
LEVELS_BY_TOPIC = {TOPIC_ID: ('hard',)}
GOAL_EVIDENCE = [dict(subject='geometry', code='8.1.1.9', topic=TOPIC_ID, status='F',
    evidence='Собственная общая циркульно-линейная программа для любого формального целого n≥2: два авторских координатных инварианта и циклы переноса радиуса, явные операции и ссылки, две реальные окружности и пересечение для построения параллельной, единственное первое деление, все n−1 внутренние точки и P_n=B. Проверяются точные общие тождества, ненулевые определители, положительные ветви и интервалы, без ограничения n≤7 или перечисления точек. Язык программы ограничен; универсальные конструктивные числовые поля не заявлены.')]
