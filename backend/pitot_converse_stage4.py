"""A bounded universal proof of the convex converse of Pitot.

Choose a shortest side before constructing a circle from two internal
bisectors. This makes all three initial contacts genuine segment contacts.
Pitot and two right triangles then force the fourth orthogonal foot to lie
strictly on its side. No fourth tangent is constructed or presumed to meet
an extension in a convenient order. The same polynomial proof is instantiated
in four explicit cyclic minimum-side scopes; ties are allowed.
"""
import json
from fractions import Fraction as Q

from .curriculum_extensions import material
from .expressions import Expression, polynomial_syntax, add, multiply
from .grading import AnswerError

TOPIC_ID = 'g9-pitot-converse-proof'
LEGACY_LESSONS = {}
LIMITS = {'raw': 8192, 'expression': 240}
CASES = (('bc', 'BC', 'ABCD', 'abcd', 1),
         ('cd', 'CD', 'BCDA', 'bcda', -1),
         ('da', 'DA', 'CDAB', 'cdab', 1),
         ('ab', 'AB', 'DABC', 'dabc', -1))
SOURCES = (
    {'title': 'Hans Humenberger, Mathematics in School, May 2023, pp. 26-27',
     'url': 'https://homepage.univie.ac.at/hans.humenberger/Aufsaetze/MiS_May%202023-HH.pdf'},
    {'title': 'Alexander Bogomolny, When A Quadrilateral Is Inscriptible? (flaw analysis)',
     'url': 'https://www.cut-the-knot.org/proofs/InscriptibleQuadrilateral.shtml'},
)


def fail(message='Не удалось проверить общее доказательство обратной теоремы Пито.'):
    raise AnswerError(message)


def fields():
    out = []

    def e(key, label, variables, group='algebra'):
        out.append({'key': key, 'label': label, 'kind': 'expression',
                    'variables': list(variables), 'group': group})

    def c(key, label, options, group='geometry'):
        out.append({'key': key, 'label': label, 'kind': 'choice',
                    'options': [{'value': value, 'label': text} for value, text in options],
                    'group': group})

    for key, side, _, _, _ in CASES:
        for local in 'abcd':
            e(key + '_' + local, 'Случай ' + side + ': локальная сторона ' + local + ' через исходные стороны', 'abcd', key)
        e(key + '_pitot', 'Случай ' + side + ': множитель исходного остатка a+c-b-d после переименования', 'abcd', key)
    e('radiusNum', 'Построение: числитель радиуса через b,k,l', 'bkl', 'construction')
    e('radiusDen', 'Построение: общий положительный знаменатель радиуса и двух касательных частей', 'bkl', 'construction')
    e('firstNum', 'Построение: числитель первой касательной части X при этом знаменателе', 'bkl', 'construction')
    e('secondNum', 'Построение: числитель второй касательной части Y при этом знаменателе', 'bkl', 'construction')
    e('middle', 'Остаток X+Y=b; X=p*x, Y=q*y: левая часть =0', 'bxy')
    e('pitot', 'Локальное исходное условие Пито: левая часть =0', 'abcd')
    e('u', 'Оставшаяся касательная часть u=AE через a,x', 'ax')
    e('v', 'Оставшаяся касательная часть v=DG через c,y', 'cy')
    e('positiveU', 'Та же u как неотрицательная разность a-b плюс строго положительная часть', 'aby')
    e('positiveV', 'Та же v как неотрицательная разность c-b плюс строго положительная часть', 'bcx')
    e('balance', 'Остаток d-u-v, выраженный через a,c,d,x,y', 'acdxy')
    e('middleWeight', 'Множитель middle для получения balance', 'abcdxy')
    e('pitotWeight', 'Множитель pitot для получения balance', 'abcdxy')
    e('powerA', 'Квадрат OA через прямоугольный треугольник AEO', 'axr')
    e('powerD', 'Квадрат OD через прямоугольный треугольник DGO', 'cyr')
    e('projectionNum', 'Числитель знаковой проекции AH=(OA²-OD²+d²)/(2d)', 'acdxyr')
    e('projectionDen', 'Положительный знаменатель знаковой проекции AH', 'd')
    e('projectionFactor', 'Множитель balance в тождестве projectionNum-projectionDen*u', 'acdxy')
    e('AH', 'Знаковая длина AH после balance=0', 'ax')
    e('HD', 'Знаковая длина HD после balance=0', 'cy')
    e('radiusSquare', 'Квадрат OH после AH=u; собственное выражение', 'axr')
    c('construction', 'Почему первый круг существует без предположения об окружности четырёхугольника?', (
        ('internal_bisectors', 'Пересечение внутренних биссектрис B,C: их половинные углы лежат в (0,90°); положительные cot k,l дают r=b/(k+l)>0'),
        ('assume_incircle', 'Сразу взять вписанную окружность ABCD'),
        ('external_bisectors', 'Взять произвольное пересечение внешних биссектрис')))
    c('cover', 'Почему проверенные четыре области покрывают каждый исходный четырёхугольник?', (
        ('minimum_with_ties', 'Конечный набор сторон имеет минимум; циклически переносим его на BC; нестрогие неравенства включают равные минимумы'),
        ('only_BC', 'Можно всегда считать исходную BC кратчайшей без переименования'),
        ('unique_minimum', 'У четырёхугольника всегда единственная кратчайшая сторона')))
    c('firstContacts', 'Почему E,F,G строго на первых трёх сторонах?', (
        ('minimum_positive_parts', 'X,Y>0, X+Y=b≤a,c: BE=BF=X<a, CF=CG=Y<c; F строго между B,C'),
        ('three_lines', 'Касания трёх прямых автоматически принадлежат отрезкам'),
        ('pitot_converse', 'Это следует из доказываемой обратной теоремы Пито')))
    c('projection', 'Основание формулы для AH до доказанного касания AD', (
        ('orthogonal_foot', 'Сначала опустить перпендикуляр на полную прямую AD; вычесть два равенства Пифагора с направленной проекцией'),
        ('fourth_tangent', 'Провести вторую касательную и считать её пересечение лежащим на нужном луче'),
        ('already_tangent', 'AD уже касательная, поэтому AH=u')))
    c('lastContact', 'Почему четвёртый контакт принадлежит действительной стороне AD?', (
        ('positive_AH_HD', 'AH=u>0 и HD=v>0, AH+HD=d; OH²=r² и перпендикулярность дают контакт строго внутри AD'),
        ('line_only', 'Равенства расстояний до прямой достаточно независимо от положения H'),
        ('squared_lengths', 'Из AH²=u² сразу следует AH=u без проверки знака')))
    c('interior', 'Как исключить круг по внешнюю сторону четвёртой опоры AD?', (
        ('strict_E_halfplane', 'E лежит в открытой AB, поэтому при строгой выпуклости строго внутри полуплана AD. Если O на расстоянии r снаружи AD, весь диск по Коши лежит во внешнем замкнутом полуплане, что противоречит E на окружности'),
        ('assume_inside', 'Считать O внутренней точкой по рисунку'),
        ('equal_distances', 'Любая равноудалённая от четырёх прямых точка находится внутри')))
    c('disk', 'Почему построен один вписанный круг, а не только четыре равных расстояния?', (
        ('four_internal_supports', 'Первые три внутренние опоры следуют из построения, четвёртая из отдельного полуплоскостного довода. При r>0 весь один диск внутри всех четырёх полупланов и имеет четыре доказанных контакта на сторонах'),
        ('three_sides', 'Достаточно оставить только три касания'),
        ('extensions', 'Допустимы контакты продолжений вместо сторон')))
    return out


def descriptor(p, q):
    return {'kind': 'pitot_converse_proof',
            'given': {'mode': 'strict_convex', 'p': p, 'q': q},
            'limits': dict(LIMITS), 'fields': fields(),
            'cases': [{'id': key, 'minimum': side, 'order': list(order),
                       'assumptions': [letters[1] + '≤' + letters[index] for index in (0, 2, 3)]}
                      for key, side, order, letters, _ in CASES],
            'sources': [dict(source) for source in SOURCES]}


def source(response):
    if not isinstance(response, dict) or response.get('kind') != 'pitot_converse_proof':
        fail('Неизвестный формат обратной теоремы Пито.')
    given = response.get('given')
    if not isinstance(given, dict) or set(given) != {'mode', 'p', 'q'} or given.get('mode') != 'strict_convex' or any(type(given.get(key)) is not int or not 1 <= given[key] <= 10 for key in ('p', 'q')):
        fail('Неверные параметры общего доказательства.')
    p, q = given['p'], given['q']
    if response != descriptor(p, q):
        fail('Области случаев, переменные и геометрические основания должны совпадать с источником.')
    return p, q


def polynomial(raw, variables):
    value = Expression(raw, variables)
    if not polynomial_syntax(value):
        fail('Переменные знаменатели и неположительные степени переменных запрещены: запиши числитель и знаменатель в отдельных полях.')
    numerator, denominator = value.value
    zero = (0,) * len(variables)
    if set(denominator) != {zero}:
        fail('Знаменатель многочлена должен быть ненулевым числом.')
    out = {power: coefficient / denominator[zero] for power, coefficient in numerator.items() if coefficient}
    if len(out) > 96 or any(sum(power) > 4 or max(coefficient.numerator.bit_length(), coefficient.denominator.bit_length()) > 192 for power, coefficient in out.items()):
        fail('Нужен многочлен степени до 4, до 96 членов и с короткими точными коэффициентами.')
    return out


def decode(raw, response):
    source(response)
    if not isinstance(raw, str) or not raw.strip() or len(raw) > 8192:
        fail('Заполни собственное общее доказательство до 8192 знаков.')

    def unique(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                fail('Повторяющиеся поля запрещены.')
            result[key] = value
        return result

    try:
        value = json.loads(raw, object_pairs_hook=unique)
    except (ValueError, RecursionError):
        fail('Не удалось прочитать сертификат.')
    schema = fields()
    if not isinstance(value, dict) or set(value) != {field['key'] for field in schema} or any(not isinstance(item, str) or not item.strip() or len(item) > 240 for item in value.values()):
        fail('Нужны все поля четырёх случаев и общего доказательства, без лишних; каждое до 240 знаков.')
    actual = {}
    for field in schema:
        key = field['key']
        if field['kind'] == 'choice':
            if value[key] not in {option['value'] for option in field['options']}:
                fail('Выбери предусмотренное геометрическое основание.')
            actual[key] = value[key]
        else:
            actual[key] = polynomial(value[key], field['variables'])
    return value, actual


def formulas(p, q):
    X, Y = f'{p}*x', f'{q}*y'
    u, v = f'a-({X})', f'c-({Y})'
    result = {}
    for key, _, _, letters, sign in CASES:
        result.update({key + '_' + local: original for local, original in zip('abcd', letters)})
        result[key + '_pitot'] = str(sign)
    result.update(radiusNum='b', radiusDen='k+l', firstNum='b*k', secondNum='b*l',
                  middle=f'{X}+{Y}-b', pitot='a+c-b-d', u=u, v=v,
                  positiveU=f'a-b+{Y}', positiveV=f'c-b+{X}',
                  balance=f'd-({u})-({v})', middleWeight='1', pitotWeight='-1',
                  powerA=f'({u})^2+r^2', powerD=f'({v})^2+r^2',
                  projectionNum=f'({u})^2-({v})^2+d^2', projectionDen='2*d',
                  projectionFactor=f'd-({u})+({v})', AH=u, HD=v, radiusSquare='r^2',
                  construction='internal_bisectors', cover='minimum_with_ties',
                  firstContacts='minimum_positive_parts', projection='orthogonal_foot',
                  lastContact='positive_AH_HD', interior='strict_E_halfplane',
                  disk='four_internal_supports')
    return result


def verify(raw, response):
    p, q = source(response)
    _, actual = decode(raw, response)
    schema = {field['key']: field for field in fields()}

    def same(key, expected):
        return actual[key] == polynomial(expected, schema[key]['variables'])

    def lifted(key, variables):
        original = schema[key]['variables']
        return {tuple(power[original.index(name)] if name in original else 0 for name in variables): coefficient
                for power, coefficient in actual[key].items()}

    def minus(left, right):
        return add(left, {power: -coefficient for power, coefficient in right.items()})

    # These are explicit branch binders, never additional unproved hypotheses.
    for key, _, _, letters, sign in CASES:
        if any(not same(key + '_' + local, original) for local, original in zip('abcd', letters)) or not same(key + '_pitot', str(sign)):
            return False
    X, Y = f'{p}*x', f'{q}*y'
    u, v = f'a-({X})', f'c-({Y})'
    expected = dict(middle=f'{X}+{Y}-b', pitot='a+c-b-d', u=u, v=v,
                    positiveU=f'a-b+{Y}', positiveV=f'c-b+{X}',
                    balance=f'd-({u})-({v})', powerA=f'({u})^2+r^2', powerD=f'({v})^2+r^2',
                    AH=u, HD=v, radiusSquare='r^2')
    if any(not same(key, value) for key, value in expected.items()):
        return False
    # Numerator/denominator pairs may share any positive rational scale.
    # Its sign is checked, so positivity never follows from a cancelled pole.
    scale = actual['radiusDen'].get((0, 1, 0), Q(0))
    if scale <= 0 or actual['radiusDen'] != polynomial(f'({scale})*(k+l)', 'bkl'):
        return False
    if any(not same(key, f'({scale})*({value})') for key, value in
           (('radiusNum', 'b'), ('firstNum', 'b*k'), ('secondNum', 'b*l'))):
        return False
    projection_scale = actual['projectionDen'].get((1,), Q(0)) / 2
    if projection_scale <= 0 or not same('projectionDen', f'({2*projection_scale})*d'):
        return False
    ring = tuple('abcdxy')
    combined = add(multiply(lifted('middleWeight', ring), lifted('middle', ring)),
                   multiply(lifted('pitotWeight', ring), lifted('pitot', ring)))
    if combined != lifted('balance', ring):
        return False
    ring = tuple('acdxyr')
    numerator = add(minus(lifted('powerA', ring), lifted('powerD', ring)), polynomial('d^2', ring))
    numerator = {power: projection_scale * value for power, value in numerator.items()}
    if numerator != lifted('projectionNum', ring):
        return False
    difference = minus(numerator, multiply(lifted('projectionDen', ring), lifted('u', ring)))
    if difference != multiply(lifted('balance', ring), lifted('projectionFactor', ring)):
        return False
    if minus(lifted('powerA', ring), multiply(lifted('AH', ring), lifted('AH', ring))) != lifted('radiusSquare', ring):
        return False
    # Correct algebra is not sufficient if any geometric branch is circular,
    # external, extension-only, or missing the fourth inward half-plane.
    reasons = dict(construction='internal_bisectors', cover='minimum_with_ties',
                   firstContacts='minimum_positive_parts', projection='orthogonal_foot',
                   lastContact='positive_AH_HD', interior='strict_E_halfplane', disk='four_internal_supports')
    return all(actual[key] == value for key, value in reasons.items())


def matches(raw, response, target=None):
    return False if raw is None else verify(raw, response)


def describe(raw, response):
    try:
        value, _ = decode(raw, response)
        return 'Четыре области минимума; остаток ' + value['balance'] + '; AH=' + value['AH'] + '; HD=' + value['HD'] + '; OH²=' + value['radiusSquare']
    except (AnswerError, TypeError, ValueError):
        return '—'


def converse(i, j):
    p, q = i + 1, j + 1
    response = descriptor(p, q)
    prompt = (
        'Докажи обратную теорему Пито для ЛЮБОГО строго выпуклого ABCD: a=AB,b=BC,c=CD,d=DA>0 и a+c=b+d ⇒ существует один внутренний круг, касающийся всех четырёх действительных сторон. '
        'Не предполагай эту окружность и не используй обратную теорему Пито как правило. Проверь все четыре случая кратчайшей стороны; равные минимумы допускаются. В полях случаев буквы a,b,c,d означают ИСХОДНЫЕ стороны: вырази через них четыре ЛОКАЛЬНЫЕ стороны при указанном циклическом порядке и множитель исходного остатка Пито. '
        'После этого один общий доказательный блок связан с локальными a,b,c,d: b≤a,c,d. Эти гипотезы действуют только внутри каждого отдельного случая. '
        'Построй O как пересечение внутренних биссектрис локальных B,C. Если β=∠ABC/2 и γ=∠BCD/2, то 0<β,γ<90°, k=cotβ>0,l=cotγ>0. '
        'Запиши радиус и две касательные части через собственные числители и один положительный знаменатель; это построение по трём прямым, а не готовая окружность четырёхугольника. '
        f'Положительные касательные части обозначены X={p}x,Y={q}y. E,F,G — перпендикулярные основания на BA,BC,CD; BE=BF=X,CF=CG=Y,X+Y=b. '
        'Сам докажи, что E,F,G строго на отрезках; обозначь u=AE,v=DG и выведи d=u+v линейной комбинацией исходных равенств. '
        'Затем сначала опусти перпендикуляр OH на ПОЛНУЮ прямую AD, обозначив знаковую проекцию AH. Не предполагая касания или положения H, выведи проекцию из Пифагора, покажи полиномиальный множитель, затем AH>0,HD>0 и OH²=r². '
        'Наконец отдельно докажи внутреннее положение круга относительно AD через E в открытой стороне AB и строгую выпуклость; объедини все четыре внутренние опоры. '
        'Это ограниченный универсальный сертификат, не свободный естественный язык. Вводи собственные многочлены, * для умножения, ^ для степени. Переменные знаменатели запрещены; числитель и знаменатель проекции задаются отдельно. Числовой пример не заменяет общий вывод.')
    answer = json.dumps(formulas(p, q), separators=(',', ':'))
    return {'ru': prompt, 'en': prompt, 'response': response, 'answer': answer,
            'hints': ['Сначала сделай среднюю из трёх сторон кратчайшей. Это устраняет ошибку контакта на продолжении.',
                      'u=(a-b)+Y>0,v=(c-b)+X>0. Выведи d-u-v из X+Y-b и a+c-b-d.',
                      'Знаковая проекция существует на любой прямой. Равенство d=u+v должно дать AH=u,HD=v до утверждения о касании.',
                      'Для последнего полуплана используй E на окружности и строго внутри полуплана AD; положение центра по рисунку не является основанием.'],
            'solution': ['В каждом из четырёх циклических случаев минимальная сторона становится BC; минимум может повторяться. Множитель исходного Пито чередуется +1,-1,+1,-1.',
                         'Биссектрисы B,C дают r=b/(k+l)>0,X=bk/(k+l)>0,Y=bl/(k+l)>0. Поскольку X+Y=b≤a,c, первые три контакта строго на соответствующих сторонах.',
                         'u=a-X=(a-b)+Y>0,v=c-Y=(c-b)+X>0. Остаток d-u-v равен (X+Y-b)-(a+c-b-d), значит d=u+v.',
                         'OA²=u²+r²,OD²=v²+r². Для знакового h=AH имеем 2dh=OA²-OD²+d². Разность числителя и 2du равна (d-u-v)(d-u+v)=0. Поэтому h=u>0,d-h=v>0; OH²=OA²-u²=r².',
                         'E в открытой AB лежит строго внутри полуплана AD. Если O снаружи AD на расстоянии r, весь диск расположен во внешнем замкнутом полуплане, противореча положению E. Следовательно, четвёртая опора также внутренняя. Один диск лежит внутри всех четырёх опор и касается четырёх действительных сторон.',
                         'Полный ограниченный сертификат: ' + answer]}


BODY = material(
    'Выведи обратную теорему Пито для всех строго выпуклых четырёхугольников, сохраняя реальные контакты и все случаи равных минимумов.',
    ('Дано только a+c=b+d и строгая выпуклость. Вывод — существование одного внутреннего круга, касающегося всех четырёх отрезков. Предположить этот круг в начале нельзя.',
     'Обычный довод «возьмём круг трёх прямых и проведём четвёртую касательную» может скрывать касание продолжения стороны. Здесь сначала циклически выбирается кратчайшая средняя сторона BC. Четыре случая BC,CD,DA,AB покрывают все конфигурации; равные минимумы входят в несколько областей и не исключаются.',
     'Внутренние биссектрисы B,C пересекаются: их углы с BC лежат в (0,90°), сумма меньше180°. Если k=cot(∠B/2),l=cot(∠C/2), то r=b/(k+l)>0. Полученные X=rk,Y=rl положительны и X+Y=b. Радиусы перпендикулярны трём прямым; основания лежат на нужных лучах.',
     'Кратчайшая b≤a,c даёт X<a,Y<c. Поэтому все три основания уже находятся строго на действительных сторонах. Оставшиеся u=a-X=(a-b)+Y и v=c-Y=(c-b)+X строго положительны.',
     'Пито и X+Y=b дают d=u+v. Пифагор для двух существующих радиусов даёт OA²=u²+r² и OD²=v²+r². Для перпендикулярного основания H на полной AD направленная проекция h удовлетворяет2dh=OA²-OD²+d². Тождество (OA²-OD²+d²)-2du=(d-u-v)(d-u+v) даёт h=u, а d-h=v. Только теперь H доказан внутри AD, OH²=r² и прямая AD касается круга.',
     'Нельзя пропускать внутреннее положение относительно AD. Контакт E в открытой AB строго внутри её полуплана при строгой выпуклости. Внешний круг, касающийся AD, весь находился бы в противоположном замкнутом полуплане — противоречие E на его окружности. Первые три опоры внутренние по построению; теперь весь один диск внутри четырёх опор.',
     'Алгебра проверяется точно в полиномиальном кольце для всех формальных величин; геометрические переходы имеют отдельные проверяемые основания. Это ограниченный язык доказательства, не распознавание произвольного текста. Строго выпуклые, невырожденные предпосылки существенны.'),
    (('Квадрат со стороной4: проверь все четыре контакта без предположения круга.',
      'Все четыре стороны минимальны; любой из четырёх циклических случаев допустим. β=γ=45°, k=l=1, r=4/2=2,X=Y=2.',
      'u=v=2,d=4=u+v. OA²=OD²=8; AH=(8-8+16)/8=2,HD=2,OH²=8-4=4.',
      'Четвёртый контакт строго на стороне; отдельный полуплоскостной довод помещает круг внутрь. Для вершин(0;0),(4;0),(4;4),(0;4) контакты(2;0),(4;2),(2;4),(0;2).'),
     ('Несимметричный четырёхугольник A(-4;2),B(-1;-2),C(2;-2),D(2;2).',
      'AB=5,BC=3,CD=4,DA=6, так что5+4=3+6 и BC кратчайшая. Пересечение внутренних биссектрис B,C — O(0;0), r=2. Первые контакты E(-8/5;-6/5),F(0;-2),G(2;0) дают X=1,Y=2.',
      'u=4,v=2,d=6. OA²=20,OD²=8; AH=(20-8+36)/12=4,HD=2,OH²=20-16=4. Поэтому H(0;2) строго на AD.',
      'E строго внутри полуплана y<2; круг не может лежать снаружи y≥2. Все четыре контакта принадлежат своим отрезкам; пример иллюстрирует общий вывод, а не заменяет его.')),
    (('Беру произвольный круг трёх прямых и считаю все контакты внутренними.', 'Нужен выбор кратчайшей средней стороны и строгие неравенства X<a,Y<c.'),
     ('После OH=r сразу заявляю, что круг внутри.', 'Равное расстояние допускает внешний полуплан. Нужен отдельный довод через реальный контакт E.'),
     ('Рассматриваю только единственный строгий минимум.', 'Минимум может повторяться, в частности в квадрате. Случаи используют ≤ и покрывают связи.')),
    (('Почему нельзя сразу применить равенство касательных к четвёртой стороне?', 'Её касание ещё доказывается. Сначала используется произвольная ортогональная проекция и её знаковая длина; касание следует после AH>0,HD>0,OH²=r².'),
     ('Что именно исправляет выбор кратчайшей BC?', 'X,Y>0 и X+Y=b≤a,c дают X<a и Y<c. Первые три касания лежат строго на настоящих сторонах, а E доступна для окончательного полуплоскостного довода.')))
TOPICS = [{'id': TOPIC_ID, 'grade': 9, 'section': 'Обратная теорема Пито',
           'title': 'От равенства сторон к четырём реальным касаниям',
           'description': BODY['intro'], 'formula': '', 'lesson': BODY, 'order': 416,
           'sat': '', 'satReady': False, 'prerequisites': ['g9-universal-circle-theorems']}]
FAMILIES = {TOPIC_ID: (converse,)}
LEVELS_BY_TOPIC = {TOPIC_ID: ('hard',)}
GOAL_EVIDENCE = [{'subject': 'geometry', 'code': '9.1.2.1', 'topic': TOPIC_ID, 'status': 'F',
                  'evidence': 'Общее обратное утверждение Пито для любого строго выпуклого четырёхугольника выведено из одного равенства противоположных сумм, без предположения вписанной окружности. Четыре циклические области минимума допускают связи, построение через внутренние биссектрисы и положительные части даёт три настоящих контакта, собственные точные полиномиальные выражения/множители и знаковая проекция выводят четвёртый контакт строго на отрезке; отдельный довод через E и все четыре внутренних полуплана исключает внешний круг. Ограниченный проверяемый язык дополнен двумя разобранными примерами и двумя проверками; произвольный свободный текст не заявляется.'}]
