"""Authored universal derivations of circular lengths and areas.

The target sector formula is never an axiom of its own proof. Congruence and
finite additivity establish rational fractions of a turn. Nested rational
sectors plus an Archimedean error bound establish every real fraction. Segment
areas are then derived from the geometric decomposition and the independently
accepted triangle-area theorem. All algebra is an exact polynomial identity.
"""
import json
from fractions import Fraction as Q

from .curriculum_extensions import material
from .expressions import Expression, polynomial_syntax, add, multiply
from .grading import AnswerError

TOPIC_ID='g9-authored-circle-area-derivations';LEGACY_LESSONS={}
MODES=('rational_area','rational_arc','real_area','real_arc','minor_segment','reflex_segment','boundaries')


def fail(text='Не удалось проверить общий вывод формулы круга.'):
    raise AnswerError(text)


def variables(mode):
    if mode.startswith('rational'):return ('r','m','n','x','y')
    if mode.startswith('real'):return ('r','k','n','t','x')
    if mode=='boundaries':return ('r','u')
    return ('r','t','s','p','y','z')


def field(key,label,mode):return {'key':key,'kind':'expression','label':label,'variables':list(variables(mode)),'polynomialOnly':True}
def choice(key,label,items):return {'key':key,'kind':'choice','label':label,'options':[{'value':value,'label':title} for value,title in items]}


def schema(mode):
    result=[]
    def expr(key,label):result.append(field(key,label,mode))
    if mode.startswith('rational'):
        expr('piece','Равенство разбиения полного круга/окружности: левая часть =0')
        expr('joined','Равенство объединения выбранных частей: левая часть =0')
        expr('pieceWeight','Множитель первого равенства для исключения x')
        expr('joinedWeight','Множитель второго равенства для исключения x')
        expr('conclusion','Результирующее равенство без x: левая часть =0')
        result.append(choice('basis','Что позволяет записать первые два равенства?', [('congruence_additivity','Равные поворотом части имеют равную величину; конечная аддитивность при разбиении без перекрытий внутренних частей'),('target_formula','Сразу предположить доказываемую формулу сектора'),('picture','Достаточно похожего рисунка')] ))
        result.append(choice('denominator','Почему можно разделить итог на n?', [('positive_integer','n — произвольное положительное целое, поэтому n≠0'),('finite_trials','Проверено для n=10'),('any_number','На любое число можно делить')] ))
    elif mode.startswith('real'):
        for key,label in [('lower','Нижняя рациональная граница: левая часть ≥0'),('upper','Верхняя рациональная граница: левая часть ≥0'),('angleLower','Нижняя граница доли оборота: левая часть ≥0'),('angleUpper','Верхняя граница доли оборота: левая часть >0'),('positiveWeight','Общий положительный множитель угловых неравенств'),('errorLower','Сумма lower + positiveWeight·angleUpper: левая часть ≥0'),('errorUpper','Сумма upper + positiveWeight·angleLower: левая часть ≥0'),('conclusion','Разность x и выведенной общей формулы; докажи, что она равна 0'),('meshDenominator','Положительный знаменатель оценки абсолютной ошибки'),('limit','Предел оценки ошибки при n→∞')]:expr(key,label)
        result.append(choice('extension','Как обоснован переход к произвольной действительной доле оборота?', [('all_n_squeeze','Вложение секторов даёт монотонность; рациональные границы верны для КАЖДОГО n, оценка ошибки стремится к0 — принцип сжатия/Архимеда'),('finite_grid','Достаточно проверить тысячу углов'),('target_formula','Подставить общую формулу, которую требуется доказать')] ))
    elif mode=='boundaries':
        for key,label in [('emptyArc','Коэффициент при π длины пустой дуги'),('emptyArea','Коэффициент при π площади пустого сектора/сегмента'),('halfArc','Коэффициент при π длины полуокружности'),('halfArea','Коэффициент при π площади полукруга'),('fullArc','Коэффициент при π длины полной окружности'),('fullArea','Коэффициент при π площади полного круга'),('triangle','Площадь вырожденного треугольника при углах0,180,360°')]:expr(key,label)
        result.append(choice('basis','Обоснование граничных областей', [('empty_half_full','Пустая область имеет нулевую величину; две равные половины образуют целое; при диаметре и совпадении радиусов треугольник вырожден'),('subtract_anyway','Всегда вычесть положительный треугольник'),('exclude','Нулевой и полный оборот нельзя определить')] ))
    else:
        for key,label in [('triangle','Левая часть равенства для удвоенной НЕОТРИЦАТЕЛЬНОЙ площади y треугольника'),('joined','Левая часть равенства разложения выбранной области через z,y и сектор'),('triangleWeight','Множитель равенства triangle для исключения y'),('joinedWeight','Множитель равенства joined для исключения y'),('conclusion','Итоговая левая часть равенства для площади сегмента z')]:expr(key,label)
        result.append(choice('sineSign','Знак s=sinθ в заданном открытом диапазоне', [('positive','s>0'),('negative','s<0'),('zero','s=0')] ))
        result.append(choice('decomposition','Как связаны геометрические области?', [('sector_is_sum','Малый сектор — объединение малого сегмента и треугольника без перекрытия внутренних частей'),('segment_is_sum','Большой сегмент — объединение большого сектора и треугольника без перекрытия внутренних частей'),('always_subtract','При любой дуге вычитать положительную площадь треугольника')] ))
        result.append(choice('direction','К какой дуге относится θ?', [('selected','К выбранной направленной дуге; для другой дуги заменить θ на 2π−θ и сменить знак sinθ'),('minor_always','θ всегда обозначает только меньший угол'),('ignore','Направление дуги не влияет на сегмент')] ))
    result.append(choice('units','Размерность результата', [('area','Квадрат единицы длины'),('length','Единица длины'),('angle','Градусы или радианы')] ))
    return result


def source(response):
    if not isinstance(response,dict) or response.get('kind')!='circle_derivation':fail('Неизвестный формат вывода формул круга.')
    g=response.get('given')
    if not isinstance(g,dict) or set(g)!={'mode','a','b'} or g.get('mode') not in MODES or any(type(g[k]) is not int or not 1<=g[k]<=10 for k in ('a','b')):fail('Неверные параметры общего вывода.')
    if response.get('fields')!=schema(g['mode']):fail('Нужен полный исходный состав полей доказательства.')
    return g['mode'],g['a'],g['b']


def polynomial(raw,names):
    value=Expression(raw,names)
    if not polynomial_syntax(value):fail('Вводи многочлены: деление на переменные и неположительные степени переменного основания запрещены.')
    numerator,denominator=value.value;zero=(0,)*len(names)
    if set(denominator)!={zero} or not denominator[zero]:fail('Допускается только ненулевой числовой знаменатель.')
    result={powers:coefficient/denominator[zero] for powers,coefficient in numerator.items() if coefficient}
    if len(result)>64 or any(sum(powers)>5 or max(v.numerator.bit_length(),v.denominator.bit_length())>160 for powers,v in result.items()):fail('Сертификат ограничен64 слагаемыми, степенью5 и короткими точными коэффициентами.')
    return result


def parse(raw,response):
    mode,_,_=source(response)
    if not isinstance(raw,str) or not raw.strip() or len(raw)>4096:fail('Заполни все поля вывода; общий размер до4096 знаков.')
    def unique(pairs):
        result={}
        for key,value in pairs:
            if key in result:fail('Поля доказательства нельзя повторять.')
            result[key]=value
        return result
    try:text=json.loads(raw,object_pairs_hook=unique)
    except (ValueError,RecursionError):fail('Не удалось прочитать поля доказательства.')
    if not isinstance(text,dict) or set(text)!={f['key'] for f in schema(mode)} or any(not isinstance(v,str) or not v.strip() or len(v)>160 for v in text.values()):fail('Нужны все поля без лишних; каждое — непустая строка до160 знаков.')
    values={}
    for f in schema(mode):
        key=f['key']
        if f['kind']=='expression':values[key]=polynomial(text[key],variables(mode))
        else:
            if text[key] not in {o['value'] for o in f['options']}:fail('Выбери предусмотренное геометрическое обоснование.')
            values[key]=text[key]
    return text,values


def formulas(mode,a,b):
    factor=f'{a*a}*r^2' if mode.endswith('area') else f'{2*a}*r'
    if mode.startswith('rational'):
        return {'piece':f'{b}*n*x-({factor})','joined':f'y-{b}*m*x','pieceWeight':'m','joinedWeight':'n','conclusion':f'n*y-m*({factor})','basis':'congruence_additivity','denominator':'positive_integer','units':'area' if mode.endswith('area') else 'length'}
    if mode.startswith('real'):
        return {'lower':f'{b}*n*x-k*({factor})','upper':f'(k+1)*({factor})-{b}*n*x','angleLower':f'{b}*n*t-k','angleUpper':f'k+1-{b}*n*t','positiveWeight':factor,'errorLower':f'{b}*n*(x-t*({factor}))+({factor})','errorUpper':f'({factor})-{b}*n*(x-t*({factor}))','conclusion':f'x-t*({factor})','meshDenominator':f'{b}*n','limit':'0','extension':'all_n_squeeze','units':'area' if mode.endswith('area') else 'length'}
    if mode=='boundaries':
        radius=f'({a}*r+{b}*u)'
        return {'emptyArc':'0','emptyArea':'0','halfArc':radius,'halfArea':f'{radius}^2/2','fullArc':f'2*{radius}','fullArea':f'{radius}^2','triangle':'0','basis':'empty_half_full','units':'area'}
    sector=f'{a*a}/{b}*r^2*t*p';signed=f'{a*a}*r^2*s';minor=mode=='minor_segment'
    return {'triangle':f'2*y-'+signed if minor else f'2*y+'+signed,'joined':f'z-({sector})'+('+' if minor else '-')+'y','triangleWeight':'-1/2' if minor else '1/2','joinedWeight':'1','conclusion':f'z-({sector})+({signed})/2','sineSign':'positive' if minor else 'negative','decomposition':'sector_is_sum' if minor else 'segment_is_sum','direction':'selected','units':'area'}


def scaled(actual,expected):
    """Equivalent authored equalities may have any nonzero rational scale."""
    if not expected:return not actual
    pivot=next(iter(expected));ratio=actual.get(pivot,Q(0))/expected[pivot]
    return bool(ratio) and actual=={powers:v*ratio for powers,v in expected.items()}


def matches(raw,response,target=None):
    if raw is None:return False
    mode,a,b=source(response);_,actual=parse(raw,response);spec=formulas(mode,a,b);names=variables(mode)
    expected={f['key']:polynomial(spec[f['key']],names) if f['kind']=='expression' else spec[f['key']] for f in schema(mode)}
    if mode.startswith('rational') or mode.endswith('segment'):
        first,second=('piece','joined') if mode.startswith('rational') else ('triangle','joined')
        weight_first='pieceWeight' if mode.startswith('rational') else 'triangleWeight'
        # The submitted base equalities must express the geometric givens.
        # The student's weights must actually eliminate the intermediate;
        # matching the final formula alone cannot pass this certificate.
        if not all(scaled(actual[key],expected[key]) for key in (first,second,'conclusion')):return False
        combination=add(multiply(actual[first],actual[weight_first]),multiply(actual[second],actual['joinedWeight']))
        if combination!=actual['conclusion']:return False
        excluded={'pieceWeight','triangleWeight','joinedWeight',first,second,'conclusion'}
    elif mode.startswith('real'):
        for key in ('lower','upper','angleLower','angleUpper','positiveWeight'):
            if actual[key]!=expected[key]:return False
        if add(actual['lower'],multiply(actual['positiveWeight'],actual['angleUpper']))!=actual['errorLower']:return False
        if add(actual['upper'],multiply(actual['positiveWeight'],actual['angleLower']))!=actual['errorUpper']:return False
        excluded={'errorLower','errorUpper'}
    else:excluded=set()
    return all(actual[key]==value for key,value in expected.items() if key not in excluded)


def describe(raw,response):
    try:
        text,_=parse(raw,response)
        return '; '.join(f['label']+': '+(next(o['label'] for o in f['options'] if o['value']==text[f['key']]) if f['kind']=='choice' else text[f['key']]) for f in response['fields'])
    except (AnswerError,ValueError,TypeError,KeyError):return '—'


def make(i,j,mode):
    a,b=i+1,j+1;answer=formulas(mode,a,b)
    if mode.startswith('rational'):
        quantity='площадь, делённая на π' if mode.endswith('area') else 'длина дуги, делённая на π'
        context=f'R={a}r, r>0. Раздели полный оборот на {b}n равных углов; n — произвольное положительное целое. Возьми {b}m соседних частей, где m — любое целое от0 доn. x — {quantity} одной части, y — та же величина объединения. Разрешены только поворотная равность частей, конечная аддитивность и уже известные длина окружности 2πR/площадь круга πR². Формула сектора НЕ является посылкой. '
        action='Сам запиши два исходных равенства, их множители и тождественную линейную комбинацию, исключающую x. В каждом равенстве вводится только левая часть, справа уже0. Итог должен иметь переменные n,m,y,r без x. Допускаются ненулевые числовые масштабы исходных равенств при согласованных множителях. Случаи m=0 и m=n входят в тот же вывод.'
    elif mode.startswith('real'):
        quantity='площадь сектора, делённая на π' if mode.endswith('area') else 'длина дуги, делённая на π'
        context=f'R={a}r, r>0. t — произвольная ДЕЙСТВИТЕЛЬНАЯ доля оборота, 0<t<1; x — {quantity}. Для КАЖДОГО положительного целого n выбери k=floor({b}nt), тогда k≤{b}nt<k+1. Дуги/секторы с долями k/({b}n),t,(k+1)/({b}n) вложены. Рациональный случай предварительно доказан разбиением, а общая действительная формула ещё НЕ известна. '
        action='Введи нижнюю/верхнюю границы x после умножения на положительное '+str(b)+'n и обе угловые границы. Угловые неравенства умножь на своё выражение positiveWeight>0 и сложи с границами x перекрёстно, получив две оценки ошибки. В conclusion введи разность x и предполагаемой общей формулы. В meshDenominator — знаменатель оценки |conclusion|≤positiveWeight/meshDenominator; в limit — предел этой оценки. Все неравенства записываются только левой частью ≥0 (angleUpper строго>0). Объясни, почему оценка для всех n вынуждает conclusion=0. Это вывод непрерывности через сжатие, а не числовые пробы. Края t=0,1 разбираются отдельно.'
    elif mode=='boundaries':
        context=f'R={a}r+{b}u, где r>0,u>0 — произвольные длины. Рассмотри выбранные дуги с углами0,180,360° (или0,π,2π радиан). '
        action='Выведи длины и площади из пустой области, двух равных половин и целого круга. Для длин и площадей вводятся коэффициенты при π, а в triangle — сама площадь. Площадь полукруга также является площадью каждого из двух сегментов с диаметром. Граничные области0/360° определены как пустая/полная; здесь не вычитается положительная площадь треугольника. В units выбери размерность именно полей площади; поля дуг имеют единицу длины.'
    else:
        minor=mode=='minor_segment';interval=f'0<t<{b}/2' if minor else f'{b}/2<t<{b}'
        context=f'R={a}r,r>0; θ=360t/{b}°=2πt/{b} рад — угол ВЫБРАННОЙ дуги A→B, {interval}. s=sinθ; p обозначает π как формальный символ в тождестве. y — неотрицательная площадь треугольника OAB, z — площадь выбранного '+('малого' if minor else 'большого')+' сегмента. Формула сектора уже выведена рациональным разбиением и сжатием; формула сегмента ещё НЕ известна. Разрешена ранее доказанная площадь треугольника ab·sinγ/2 для его внутреннего углаγ. '
        action='Сам запиши равенство для 2y с правильным знаком s, равенство геометрического разложения и их множители, исключающие y. Итоговая conclusion — левая часть равенства для z, справа0. Для рефлексного θ внутренний угол треугольника2π−θ, поэтому sinγ=−s, а y всегда≥0. Система проверяет исходные геометрические связи и точное тождество комбинации, а не только итоговую формулу. Ненулевые числовые масштабы равенств допустимы с согласованными множителями.'
    prompt=context+action+' Все буквы формальны в указанной области; нужны общие многочлены со знаком * и степенью ^, без переменных в знаменателях. Числовые дроби допустимы. Свободный текст доказательства не распознаётся; проверяется ограниченный полный сертификат.'
    response={'kind':'circle_derivation','given':{'mode':mode,'a':a,'b':b},'fields':schema(mode)}
    return {'ru':prompt,'en':prompt,'response':response,'answer':json.dumps(answer,separators=(',',':')),
            'hints':['Не используй доказываемую формулу как исходную посылку. Сначала равенство частей и аддитивность, затем исключение промежуточной величины.','Для действительного угла нужны оценки при каждом n, а не при одном большом n. Положительный знаменатель растёт без ограничения.','У большого сегмента знак sinθ отрицателен; положительная площадь треугольника прибавляется к большому сектору.'],
            'solution':['Повороты сохраняют длину и площадь; одинаковые соседние части без перекрытия внутренних частей складываются. Поэтому для рациональной доли m/n величина равна m/n величины целого. Это не применение целевой формулы.','Для любого0<t<1 выбираем k=floor(Nt), N=bn. Рациональные области вложены, их величины ограничивают x. Из k≤Nt<k+1 получаем две оценки |x−tF|≤F/N, где F=R² для площади/π и F=2R для длины/π.','F>0 фиксировано, N→∞, поэтому F/N→0. Если разность была бы ненулевой, Архимедово свойство дало бы N с F/N меньше её модуля — противоречие. Так доказаны все действительные углы;0 и полный оборот задаются пустой/полной областью.','Малый сектор есть сумма малого сегмента и треугольника; большой сегмент есть сумма большого сектора и треугольника. T=R²|sinθ|/2. Подстановка со знаком даёт Sсегмента=θR²/2−R²sinθ/2 при радианной θ; в градусах первое слагаемоеπR²θ/360.','Один сертификат: '+json.dumps(answer,ensure_ascii=False)+'. Эквивалентные раскрытые формы, согласованные масштабы и множители также принимаются.']}


def rational_area(i,j):return make(i,j,'rational_area')
def rational_arc(i,j):return make(i,j,'rational_arc')
def real_area(i,j):return make(i,j,'real_area')
def real_arc(i,j):return make(i,j,'real_arc')
def minor_segment(i,j):return make(i,j,'minor_segment')
def reflex_segment(i,j):return make(i,j,'reflex_segment')
def boundaries(i,j):return make(i,j,'boundaries')


BODY=material('Выведи формулу сам: от одинаковых частей круга через рациональные границы к любому действительному углу и к обеим областям сегмента.',
 ('Известны длина окружности2πR и площадь кругаπR². Поворот сохраняет величины, а конечная аддитивность складывает области без перекрытия внутренних частей. Формулы сектора не считаются посылками собственного вывода.',
  'Для доли оборота m/n делим окружность/круг на n равных частей. Каждая имеет1/n величины целого, m соседних — m/n целого. В заданиях разбиение дополнительно уточняется на b частей; это не меняет результат. Равенства и исключающие множители вводятся самостоятельно.',
  'Для произвольной действительной доли0<t<1 положим N=bn, k=floor(Nt). Тогда k/N≤t<(k+1)/N. Вложенные рациональные дуги и секторы ограничивают нужную величину по монотонности — следствию аддитивности и неотрицательности.',
  'Пусть x — площадь/π, F=R²; для дуги x — длина/π, F=2R. Из границ получается |x−tF|≤F/N при каждом n. Поскольку F фиксировано и N→∞, принцип сжатия даёт x=tF. Это обоснование непрерывного перехода, а не предположение общей формулы.',
  'В радианах t=θ/(2π): длина дугиRθ, площадь сектораR²θ/2. В градусах t=α/360: длинаπRα/180 и площадьπR²α/360. Угол относится к выбранной дуге; противоположная дуга имеет2π−θ.',
  'Для0<θ<π сектор состоит из треугольника и малого сегмента. T=R²sinθ/2>0, значит сегмент равен сектору−T. Дляπ<θ<2π большой сегмент состоит из большого сектора и треугольника с внутренним углом2π−θ; T=−R²sinθ/2>0, значит складываем сектор+T.',
  'Единая формула выбранного сегментаS=R²(θ−sinθ)/2 сохраняет знак sinθ. Приθ=π треугольник вырожден, оба сегмента — полукруги; при0 и2π определены пустая область и целый круг. Длины имеют размерность длины, площади — её квадрата.',
  'Это ограниченный формальный сертификат: он проверяет авторские исходные равенства, каждый полиномиальный переход, обе оценки и геометрическое обоснование. Он не распознаёт произвольный свободный текст. Отдельные числовые задания на области и точные площади находятся в предыдущей теме.'),
 (('Выведи площадь сектора доли m/n.','x — площадь одной части/π, y — площадь выбранной области/π. nx−R²=0, y−mx=0.','Умножим первое равенство на m, второе на n; суммаny−mR²=0.','Так как n>0, y=mR²/n; множительπ возвращает площадь.'),
  ('Как перейти от рациональных к произвольному t?','N>0, k=floor(Nt). Nx−kF≥0 и(k+1)F−Nx≥0.','Добавляем F(k+1−Nt)>0 к первой границе и F(Nt−k)≥0 ко второй. Получаем ±N(x−tF)+F≥0.','Отсюда|x−tF|≤F/N→0 при всех N нужной сетки, значит x=tF.'),
  ('Большая дугаθ=3π/2.','sinθ=−1, T=R²/2. Большой сектор имеет площадь3πR²/4.','Большой сегмент — объединение сектора и треугольника.','S=3πR²/4+R²/2; постоянное слагаемое положительно.'),
  ('Как проверить нецикличность?','Нельзя начать с S=πR²t, если это цель.','Сначала доказываем рациональные отношения через разбиение.','Затем сжатие даёт реальные отношения; только после этого используем сектор в выводе сегмента.')),
 (('Проверил1000 углов и объявил доказательство.','Нужны общие равенства и оценки при каждом положительном n.'),('В большой дуге вычитаю |sinθ|.','Большой сегмент содержит сектор и треугольник: положительная площадь прибавляется.'),('Сокращаю n/n в авторском поле.','Здесь нужен многочлен; положительный n используется отдельным логическим обоснованием.'),('Путаю градусы и радианы.','Доля оборотаα/360 илиθ/(2π); числа360 и2π не взаимозаменяемы.')),
 (('Нужна ли заранее непрерывность формулы сектора?','Нет. Монотонные рациональные границы и Архимедово свойство обосновывают сам переход.'),('Можно взять другую выбранную дугу?','Да: заменитьθ на2π−θ; sinменяет знак, сегменты дополняют круг.'),('Почему T=0 при диаметре?','Радиусы и хорда коллинеарны, треугольник вырожден.')))
TOPICS=[{'id':TOPIC_ID,'grade':9,'section':'Вывод площадей круга','title':'Общий вывод сектора и сегмента','description':BODY['intro'],'formula':'','lesson':BODY,'order':405,'sat':'','satReady':False,'prerequisites':['g9-authored-sector-segment-regions']}]
FAMILIES={TOPIC_ID:(rational_area,rational_arc,real_area,real_arc,minor_segment,reflex_segment,boundaries)}
LEVELS_BY_TOPIC={TOPIC_ID:('hard',)*7}
ARC_GOAL_EVIDENCE={'subject':'geometry','code':'9.1.1.1','topic':TOPIC_ID,'status':'F','evidence':'В rational_arc ученик выводит длину рациональной доли окружности из равенства частей и аддитивности; в real_arc вводит обе рациональные оценки, положительные множители и Архимедово сжатие для произвольной действительной доли. Проверяются все авторские промежуточные равенства, градусная/радианная формулы и размерность. Числовые применения сохранены в прежних темах; язык сертификатов ограничен.'}
GOAL_EVIDENCE=[ARC_GOAL_EVIDENCE,{'subject':'geometry','code':'9.1.1.2','topic':TOPIC_ID,'status':'F','evidence':'Самостоятельные общие полиномиальные сертификаты выводят рациональные секторные отношения из равенства частей и аддитивности; обе рациональные границы и Архимедово сжатие дают все действительные углы без циклической посылки целевой формулы. Собственные равенства разложения и исключающие множители выводят малый/рефлексный сегмент с точным знаком sin, отдельно0/180/360°, deg/rad и размерности. Применение, выбор направленной области и точные площади проверяются предыдущими600 заданиями circle_regions_stage4. Ограниченный язык не распознаёт свободный текст доказательств.'}]
