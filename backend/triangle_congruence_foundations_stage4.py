"""Universal congruence foundations from motions, rays and incidence.

No target criterion is a rule in its own proof. SSS uses an explicitly derived
SAS perpendicular-bisector lemma, never circle-intersection uniqueness or
Pythagoras. HL uses angle order and the SAS isosceles lemma, not squared lengths.
"""
import json

from .curriculum_extensions import material
from .expressions import Expression,polynomial_syntax,add,multiply
from .grading import AnswerError

TOPIC_ID='g7-universal-congruence-foundations';LEGACY_LESSONS={}
MODES=('sas','asa','sss','hl','ha','la_adjacent','la_opposite','ssa_counterexample')
PRIMITIVES=('plane_isometry','angle_ray_uniqueness','positive_ray_distance_uniqueness','line_incidence','angle_measure_and_crossbar','midpoint_and_perpendicular','straight_and_triangle_angle_sums')


def fail(message='Не удалось проверить общий вывод признака равенства.'):
    raise AnswerError(message)


def points(p,q):return [name+str(10*(p-1)+q-1) for name in 'ABCDEF']


def fields(mode,p,q):
    a,b,c,d,e,f=points(p,q);out=[]
    def text(key,label,kind='fact'):out.append({'key':key,'label':label,'kind':kind})
    def expr(key,label,names):out.append({'key':key,'label':label,'kind':'expression','variables':list(names)})
    def choose(key,label,options):out.append({'key':key,'label':label,'kind':'choice','options':[{'value':v,'label':s} for v,s in options]})
    if mode=='ssa_counterexample':
        for key,label,names in [('reflectionX','x отражения точки (x,y) относительно вертикали через A',('u','x')),('reflectionY','y того же отражения',('y',)),('firstBase','BC при порядке B–C–D',('w',)),('secondBase','BD при том же порядке',('u','w')),('baseDifference','BD−BC',('u',)),('firstCross','Положительный cross(BC,BA)',('u','v','w')),('secondCross','Положительный cross(BD,BA)',('u','v','w'))]:expr(key,label,names)
        choose('equalSides','Почему AC=AD без вычисления квадратов?',[('reflection','Отражение фиксирует A и меняет C,D; изометрия сохраняет длину'),('sss','Потому что уже известен SSS для целевых треугольников')])
        choose('equalAngles','Почему данный угол при B одинаков?',[('same_ray','Порядок B–C–D означает ray(B,C)=ray(B,D); AB общий'),('included','Этот угол находится между двумя данными сторонами в каждом треугольнике')])
        choose('conclusion','Что доказывает этот общий контрпример?',[('ssa_false','u,v,w>0 дают два невырожденных треугольника, AB общий, AC=AD и одинаковый угол при B, но BD−BC>0. Изометрия с этим соответствием обязана сохранять все стороны, поэтому исходный SSA недостаточен'),('ssa_true','Двух сторон и любого угла всегда достаточно')])
        return out
    text('correspondence','Собственное соответствие A:D,B:E,C:F по фактическим именам условия','correspondence')
    choose('domain','Область общего утверждения',[('noncollinear','Два произвольных невырожденных треугольника; все стороны положительны, все внутренние углы строго между0° и180°; сохраняются указанные соответствия'),('degenerate','Коллинеарные тройки тоже допустимы без дополнительных условий')])
    choose('alignment','Первый разрешённый примитив — наложение равной стороны',[('ordered_same_halfplane','Движением совместить соответствующие УПОРЯДОЧЕННЫЕ концы равной стороны; при необходимости отразить в её прямой, чтобы третьи вершины оказались в одной открытой полуплоскости. Длины и углы сохраняются; совпадение третьих вершин ещё не заявляется'),('target_congruent','Применить доказываемый признак к исходным треугольникам и объявить их равными')])
    for key,target,origin in [('imageA',a,d),('imageB',b,e),('imageC',c,f)]:text(key,f'Равенство образа вершины: T({origin})={target}; обоснуй все три ниже')
    if mode=='sas':
        expr('base','Общая длина совмещённой стороны AB',('x',));expr('radialDistance','Общая длина AC и образа DF',('y',));expr('includedAngle','Общий угол МЕЖДУ AB и AC',('u',))
        text('rayA',f'Полученное равенство лучей: ray({a},T({f}))=ray({a},{c})')
        choose('uniqueness','Обоснование совпадения третьей вершины',[('ray_distance','В выбранной открытой полуплоскости равный угол при общем начале и базовом луче задаёт единственный луч; на нём одна точка на данном положительном расстоянии. Поэтому T(F)=C. Это вывод из аксиом луча/длины, не SAS как посылка'),('sas_target','Применяем SAS к исходным треугольникам'),('ssa','Любой равный угол с двумя сторонами подходит')])
    elif mode=='asa':
        expr('base','Общая длина стороны AB между углами',('x',));expr('angleA','Общий внутренний угол при A,D',('u',));expr('angleB','Общий внутренний угол при B,E',('v',))
        text('rayA',f'Равенство лучей при первом конце: ray({a},T({f}))=ray({a},{c})');text('rayB',f'Равенство лучей при втором конце: ray({b},T({f}))=ray({b},{c})')
        choose('uniqueness','Обоснование совпадения третьей вершины',[('two_rays','Углы в одной выбранной полуплоскости однозначно задают оба луча из разных концов общей стороны. Эти лучи не лежат на одной прямой из-за невырожденности; две различные прямые имеют не более одной общей точки. Их третьи вершины совпадают'),('asa_target','Сразу применяем ASA'),('one_angle','Одного из двух лучей всегда достаточно')])
    elif mode=='sss':
        expr('base','Общая длина AB',('x',));expr('sideA','Общая длина AC и образа DF',('y',));expr('sideB','Общая длина BC и образа EF',('w',))
        expr('halfAngle','Половина угла при равноудалённой точке X в лемме XQ=XR',('t',));expr('bisectorSide','Общая положительная сторона XM в двух половинах леммы',('d',));expr('equalRadii','Общие XQ=XR в той же лемме',('l',))
        expr('midpointBalance','После SAS: MQ=MR=h, QR=k; баланс =0',('h','k'));expr('adjacentBalance','После SAS смежные равные углы при M равны z; баланс =0',('z',));expr('adjacentWeight','Множитель смежного баланса для z−90',('z',));expr('perpendicularBalance','Вывод z−90: левая часть =0',('z',))
        choose('lemma','Некруговой вывод серединного перпендикуляра',[('bisector_sas','Для XQ=XR и неколлинеарных X,Q,R внутренний луч половины угла QXR пересекает QR в M по аксиомам угловой меры/порядка. XQ=XR,XM общий, углы при X равны: ранее выведенный SAS даёт MQ=MR и равные смежные углы при M; значит M — середина, XM⊥QR. Ни SSS, ни Пифагор не использованы'),('circle_unique','Пересечение двух окружностей в полуплоскости единственно по самому SSS'),('pythagoras','Используем Пифагор, чтобы доказать SSS в7классе')])
        choose('uniqueness','Почему предполагаемые различные C и T(F) невозможны?',[('bisector_separation','Они лежат в одной открытой полуплоскости AB. Если различны, A и B равноудалены от этой пары; с каждым пара неколлинеарна, иначе равные положительные расстояния на одном луче уже дали бы совпадение или противоположные полуплоскости. По выведенной лемме A,B лежат на одном серединном перпендикуляре пары. Единственность прямой через A,B делает AB этим перпендикуляром; концы пары тогда лежат в противоположных полуплоскостях AB — противоречие'),('sss_target','Три стороны позволяют сразу применить доказываемый SSS'),('circle_axiom','Единственность пересечения двух окружностей принимается без доказательства')])
    elif mode=='hl':
        expr('rightAngle','Оба прямых угла C,F',('u',));expr('leg','Общая длина совмещённого катета AC',('x',));expr('hypotenuse','Общая длина гипотенуз AB,DE',('y',))
        text('rayC',f'Единственный перпендикулярный луч в выбранной полуплоскости: ray({c},T({e}))=ray({c},{b})')
        expr('nearInterior','Если вершины различны, N — ближняя на луче, K — дальняя: угол ANC при ∠CAN=pu>0',('u',));expr('nearExterior','Смежный угол ANK',('u',));expr('farAngle','Угол AKN из равных гипотенуз AN=AK',('u',));expr('triangleResidual','После подстановки в сумму углов ANK и ∠NAK=qv>0: левая часть =0',('u','v'))
        choose('isoscelesLemma','Почему AN=AK даёт равные углы при N,K?',[('sas_swap','SAS, уже выведенный из наложения лучей: сравниваем ANK и AKN, AN=AK,AK=AN и один и тот же угол между ними при A. Соответствующие основания равны; HL и SSS не используются'),('hl_target','Это следует из доказываемого HL'),('pythagoras','Восстановим недостающий катет по Пифагору')])
        choose('uniqueness','Почему вершины на перпендикулярном луче совпадают?',[('positive_angle_contradiction','Если различны, назовём ближнюю N, дальнюю K (это охватывает оба порядка). В прямоугольном ANC угол ANC=90°−pu, поэтому ANK=90°+pu. По SAS-лемме AKN=90°+pu. Сумма углов ANK даёт2pu+qv=0, невозможное при u,v>0. Следовательно вершины совпадают'),('hl_target','Сразу применяем HL к исходным треугольникам')])
    else:
        expr('rightAngle','Оба прямых угла C,F',('u',));expr('givenAcute','Данный общий острый угол',('u',))
        if mode=='ha':expr('hypotenuse','Общая длина гипотенуз AB,DE',('y',))
        else:expr('leg','Общая длина катетов AC,DF',('x',))
        if mode in ('ha','la_opposite'):
            expr('otherAcute','Восстановленный другой острый угол',('u',));expr('complementBalance','Баланс острых углов pu+w−90=0',('u','w'));expr('complementWeight','Множитель баланса для получения w−(90−pu)',('u','w'));expr('derivedBalance','Левая часть вывода для второго острого угла',('u','w'))
        choose('reduction','На какой УЖЕ ВЫВЕДЕННЫЙ общий признак сводится доказательство?',[('proved_asa','ASA, доказанный через единственность двух лучей: для HA равная гипотенуза и оба острых угла при её концах; для LA равный катет и углы при его концах (острый и прямой). Если дан острый угол напротив катета, сначала восстановить второй из суммы90°'),('target_right','Применить сам доказываемый специальный признак'),('right_only','Двух прямых углов уже достаточно')])
    choose('conclusion','Почему это доказательство равенства, а не готовая конкретная congruent-посылка?',[('isometry_definition','Одно явно построенное движение переводит все три соответствующие вершины, значит весь треугольник и его стороны совпадают с другим: это определение равенства. Доказываемый признак нигде не был правилом своего вывода'),('congruent_given','Равенство исходных треугольников берём как готовый факт')])
    return out


def formulas(mode,p,q):
    if mode=='ssa_counterexample':return dict(reflectionX=f'{2*p}*u-x',reflectionY='y',firstBase='w',secondBase=f'w+{2*p}*u',baseDifference=f'{2*p}*u',firstCross=f'{q}*v*w',secondCross=f'{q}*v*(w+{2*p}*u)',equalSides='reflection',equalAngles='same_ray',conclusion='ssa_false')
    a,b,c,d,e,f=points(p,q)
    v=dict(correspondence=f'{a}:{d},{b}:{e},{c}:{f}',domain='noncollinear',alignment='ordered_same_halfplane',imageA=f'T({d})={a}',imageB=f'T({e})={b}',imageC=f'T({f})={c}',conclusion='isometry_definition')
    if mode=='sas':v.update(base=f'{p}*x',radialDistance=f'{q}*y',includedAngle=f'{p}*u',rayA=f'ray({a},T({f}))=ray({a},{c})',uniqueness='ray_distance')
    elif mode=='asa':v.update(base=f'{p}*x',angleA=f'{p}*u',angleB=f'{q}*v',rayA=f'ray({a},T({f}))=ray({a},{c})',rayB=f'ray({b},T({f}))=ray({b},{c})',uniqueness='two_rays')
    elif mode=='sss':v.update(base=f'{p}*x',sideA=f'{q}*y',sideB='w',halfAngle='t/2',bisectorSide='d',equalRadii='l',midpointBalance='2*h-k',adjacentBalance='2*z-180',adjacentWeight='1/2',perpendicularBalance='z-90',lemma='bisector_sas',uniqueness='bisector_separation')
    elif mode=='hl':v.update(rightAngle='90',leg=f'{p}*x',hypotenuse=f'{q}*y',rayC=f'ray({c},T({e}))=ray({c},{b})',nearInterior=f'90-{p}*u',nearExterior=f'90+{p}*u',farAngle=f'90+{p}*u',triangleResidual=f'{2*p}*u+{q}*v',isoscelesLemma='sas_swap',uniqueness='positive_angle_contradiction')
    else:
        v.update(rightAngle='90',givenAcute=f'{p}*u',reduction='proved_asa')
        if mode=='ha':v['hypotenuse']=f'{q}*y'
        else:v['leg']=f'{p}*x'
        if mode in ('ha','la_opposite'):v.update(otherAcute=f'90-{p}*u',complementBalance=f'{p}*u+w-90',complementWeight='1',derivedBalance=f'w-(90-{p}*u)')
    return v


def source(response):
    if not isinstance(response,dict) or response.get('kind')!='congruence_foundations':fail('Неизвестный формат общих признаков равенства.')
    g=response.get('given')
    if not isinstance(g,dict) or set(g)!={'mode','p','q','primitives'} or g.get('mode') not in MODES or g.get('primitives')!=list(PRIMITIVES) or any(type(g[k]) is not int or not 1<=g[k]<=10 for k in ('p','q')) or response.get('fields')!=fields(g['mode'],g['p'],g['q']):fail('Неверные параметры, примитивы или поля общего доказательства.')
    return g['mode'],g['p'],g['q']


def polynomial(raw,names):
    value=Expression(raw,names)
    if not polynomial_syntax(value):fail('Нужен многочлен без переменных знаменателей или неположительных степеней.')
    numerator,denominator=value.value;zero=(0,)*len(names)
    if set(denominator)!={zero}:fail('Разрешён только ненулевой числовой знаменатель.')
    out={k:v/denominator[zero] for k,v in numerator.items() if v}
    if len(out)>96 or any(sum(k)>4 or max(v.numerator.bit_length(),v.denominator.bit_length())>192 for k,v in out.items()):fail('Нужны степень≤4, не более96 членов и точные короткие коэффициенты.')
    return out


def correspondence(raw):
    pairs=[tuple(part.split(':')) for part in raw.replace(' ','').split(',')]
    if len(pairs)!=3 or any(len(pair)!=2 or not all(pair) for pair in pairs) or len(set(pairs))!=3:fail('Запиши три пары вершин через двоеточие и запятые.')
    return frozenset(pairs)


def parse(raw,response):
    mode,p,q=source(response)
    if not isinstance(raw,str) or not raw.strip() or len(raw)>8192:fail('Нужен полный сертификат до8192 знаков.')
    def unique(pairs):
        out={}
        for k,v in pairs:
            if k in out:fail('Повторяющиеся поля запрещены.')
            out[k]=v
        return out
    try:values=json.loads(raw,object_pairs_hook=unique)
    except (ValueError,RecursionError):fail('Не удалось прочитать общий сертификат.')
    schema=fields(mode,p,q)
    if not isinstance(values,dict) or set(values)!={f['key'] for f in schema} or any(not isinstance(v,str) or not v.strip() or len(v)>160 for v in values.values()):fail('Заполни все поля без лишних; каждое — строка до160 знаков.')
    actual={}
    for f in schema:
        key=f['key'];v=values[key]
        if f['kind']=='choice':
            if v not in {o['value'] for o in f['options']}:fail('Выбери допустимое основание.')
            actual[key]=v
        elif f['kind']=='expression':actual[key]=polynomial(v,f['variables'])
        elif f['kind']=='correspondence':actual[key]=correspondence(v)
        else:actual[key]=''.join(v.split())
    return values,actual


def matches(raw,response,target=None):
    if raw is None:return False
    mode,p,q=source(response);values,actual=parse(raw,response);expected=formulas(mode,p,q)
    for f in fields(mode,p,q):
        key=f['key'];kind=f['kind'];v=expected[key]
        if kind=='expression':wanted=polynomial(v,f['variables'])
        elif kind=='correspondence':
            wanted=correspondence(v)
            if actual[key] in (wanted,frozenset((b,a) for a,b in wanted)):continue
        else:wanted=v
        if actual[key]!=wanted:return False
    if mode=='sss':return multiply(actual['adjacentWeight'],actual['adjacentBalance'])==actual['perpendicularBalance']
    if mode in ('ha','la_opposite'):return multiply(actual['complementWeight'],actual['complementBalance'])==actual['derivedBalance']
    if mode=='hl':
        names=('u','v')
        near=polynomial(values['nearExterior'],names);far=polynomial(values['farAngle'],names)
        straight=add(polynomial(values['nearInterior'],names),near)
        residual=add(add(near,far),polynomial(f'{q}*v-180',names))
        return near==far and straight==polynomial('180',names) and residual==actual['triangleResidual']
    return True


def describe(raw,response):
    try:
        values,_=parse(raw,response)
        return '; '.join(f['label']+': '+(next(o['label'] for o in f['options'] if o['value']==values[f['key']]) if f['kind']=='choice' else values[f['key']]) for f in response['fields'])
    except (AnswerError,ValueError,TypeError,KeyError):return '—'


def make(i,j,mode):
    p,q=i+1,j+1;a,b,c,d,e,f=points(p,q)
    common=f'Два произвольных невырожденных треугольника {a}{b}{c} и {d}{e}{f}, соответствие нужно записать самому. '
    if mode=='sas':context=common+f'Даны AB=DE={p}x>0,AC=DF={q}y>0,∠BAC=∠EDF={p}u∈(0°,180°). AB обозначает фактическую пару {a}{b}, и аналогично остальные. Докажи САМ SAS из движений и единственности точки на луче; SAS как правило запрещён. Совмести AB и DE.'
    elif mode=='asa':context=common+f'Даны AB=DE={p}x>0,∠A=∠D={p}u>0,∠B=∠E={q}v>0, {p}u+{q}v<180°. Сторона находится МЕЖДУ данными углами. Совмести AB и DE. Докажи ASA через два однозначных луча и их пересечение; ASA как правило запрещён.'
    elif mode=='sss':context=common+f'Даны AB=DE={p}x>0,AC=DF={q}y>0,BC=EF=w>0. Совмести AB и DE. Докажи САМ SSS. Для предполагаемых разных C и T(F) сначала докажи лемму серединного перпендикуляра через ранее выведенный SAS: XQ=XR=l>0, половина ∠QXR равна t/2, внутренний луч встречает QR в M, XM=d>0, после SAS MQ=MR=h,QR=k,∠XMQ=∠XMR=z. Выведи середину и90°. Затем A,B лежат на одном таком перпендикуляре, что противоречит выбранной общей открытой полуплоскости. SSS, готовая единственность пересечения окружностей и Пифагор запрещены.'
    elif mode=='hl':context=common+f'Оба угла C,F прямые; катеты AC=DF={p}x>0, гипотенузы AB=DE={q}y>0. Совмести катеты AC,DF, не гипотенузы. Образы B,E лежат на одном перпендикулярном луче из C. Если они различны, назови ближнюю N, дальнюю K; AN=AK из данных гипотенуз. В прямоугольном ANC угол CAN={p}u>0, а в ANK угол NAK={q}v>0. Докажи равенство углов основания ANK через SAS со сменой порядка N,K; выведи противоречие сумме180°. HL и Пифагор запрещены.'
    elif mode=='ha':context=common+f'Оба угла C,F прямые; гипотенузы AB=DE={q}y>0 и острые углы A,D равны {p}u∈(0°,90°). Совмести гипотенузы. Сам восстанови углы B,E и сведи HA к уже выведенному через лучи ASA. В complementBalance w — неизвестный второй острый угол, не длина. HA как правило запрещён.'
    elif mode=='la_adjacent':context=common+f'Оба угла C,F прямые; катеты AC=DF={p}x>0 и прилежащие к ним острые углы A,D равны {p}u∈(0°,90°). Совмести AC и DF. Докажи LA через уже выведенный ASA при концах катета, не через LA.'
    elif mode=='la_opposite':context=common+f'Оба угла C,F прямые; катеты AC=DF={p}x>0 и ПРОТИВОЛЕЖАЩИЕ им острые углы B,E равны {p}u∈(0°,90°). Совмести AC и DF. Сначала восстанови A,D, затем ASA при концах катета. В complementBalance w — неизвестный второй острый угол. Сам LA как правило запрещён.'
    else:context=f'Построй ОБЩИЙ контрпример SSA без координатной формулы расстояния: C=(0,0),D=({2*p}u,0),A=({p}u,{q}v),B=(−w,0),u,v,w>0. Отражение в вертикали через A меняет C,D и фиксирует A, поэтому AC=AD. AB общий и лучи BC,BD совпадают. Сам запиши отражение, две разные длины BC,BD и положительные cross для невырожденности. Докажи, почему эти два треугольника с одинаковыми SSA-данными не совмещаются с соответствием A↔A,B↔B,C↔D. SSS для доказательства равенства не разрешён.'
    primitives='Разрешённые основания: движение совмещает упорядоченные концы равных отрезков и сохраняет длины/углы; отражение выбирает общую открытую полуплоскость. При заданном угле∈(0°,180°) в этой полуплоскости луч единственен; на луче точка заданной положительной длины единственна. Две разные прямые имеют не более одной общей точки. Полумера угла задаёт внутренний луч, а аксиомы порядка выпуклого треугольника дают его пересечение с противоположной стороной. Середина отрезка и перпендикуляр существуют единственно; смежные углы дают180°, сумма треугольника180°. Эти основания не утверждают равенство двух целевых треугольников. '
    prompt=context+' '+primitives+'Все величины формальны, не конкретные измерения. A…F в описании обозначают соответствующие фактические имена из первой строки. Пиши собственные численные множители, точные многочлены и факты T(D)=A/ray(...)=ray(...) с фактическими именами. Умножение через*, степень через^; переменные знаменатели запрещены. Это ограниченный общий сертификат, не свободный язык доказательств.'
    response={'kind':'congruence_foundations','given':{'mode':mode,'p':p,'q':q,'primitives':list(PRIMITIVES)},'fields':fields(mode,p,q)};answer=formulas(mode,p,q)
    return {'ru':prompt,'en':prompt,'response':response,'answer':json.dumps(answer,separators=(',',':')),'hints':['Не используй доказываемый признак как собственную посылку. Нужны все три образа вершин одного движения.','SAS: единственность точки на луче. ASA: единственность пересечения двух лучей. SSS: сначала SAS-лемма серединного перпендикуляра, затем противоречие полуплоскостей.','HL: различие вершин на одном луче дало бы два равных тупых угла. HA и оба расположения LA сводятся к доказанному ASA.'],
        'solution':[context,primitives,'Полный авторский сертификат: '+json.dumps(answer,ensure_ascii=False)+'. Каждая схема относится ко всем треугольникам с её строгими предпосылками, а не к нескольким числовым примерам.']}


def sas(i,j):return make(i,j,'sas')
def asa(i,j):return make(i,j,'asa')
def sss(i,j):return make(i,j,'sss')
def hl(i,j):return make(i,j,'hl')
def ha(i,j):return make(i,j,'ha')
def la_adjacent(i,j):return make(i,j,'la_adjacent')
def la_opposite(i,j):return make(i,j,'la_opposite')
def ssa_counterexample(i,j):return make(i,j,'ssa_counterexample')


BODY=material('Докажи сами признаки равенства из наложения, единственности луча и точки; не подменяй общий вывод конкретным congruent.',
    ('Исходные примитивы явно ограничены движениями, аксиомами длины/угловой меры, порядка и инцидентности. Невырожденность обязательна. Ни один признак не разрешён как правило в собственной семье.',
     'SAS: совместим одну равную сторону с сохранением порядка концов, отразим при необходимости в её прямой. Равный заключённый угол в одной полуплоскости совмещает лучи к третьим вершинам; равная положительная длина на этом луче совмещает сами вершины. Это прямой вывод из аксиом.',
     'ASA: после наложения стороны два данных угла задают одни и те же лучи из её концов. Невырожденность исключает общую прямую; их единственная точка пересечения — третья вершина. Нельзя заменить оба прилежащих угла одним.',
     'Лемма для SSS: XQ=XR. Проведём внутренний луч половины угла X до M на QR. По уже выведенному SAS треугольники XQM,XRM равны: MQ=MR и смежные углы при M равны, то есть90°. Значит X лежит на серединном перпендикуляре QR. Эта лемма не использует SSS, Пифагор или готовое пересечение окружностей.',
     'SSS: наложим равную базу, третьи вершины C,C′ в одной открытой полуплоскости. Если они различны, оба конца базы равноудалены от C,C′, а значит лежат на одном серединном перпендикуляре CC′. Тогда прямая базы разделяет C,C′ по разным сторонам — противоречие. Поэтому они совпадают.',
     'HL без Пифагора: совместим равные катеты и прямые углы в одной полуплоскости. Если другие вершины различны, на одном перпендикулярном луче есть ближняя N и дальняя K. Равные гипотенузы AN=AK дают равные углы основания по SAS (сравнение ANK и AKN). Ближний угол смежен с острым углом прямоугольного треугольника, поэтому тупой; оба равных основания тупые, что противоречит сумме180°.',
     'HA: оба прямых угла и один равный острый дают второй острый через сумму90°. Гипотенуза и два угла при её концах дают уже выведенный ASA. LA: равный катет и острый угол; если угол прилежит катету, сразу ASA при концах катета, если противолежит — сначала дополнение до90°. Два катета и прямой угол — частный SAS.',
     'Ложный SSA: возьмём равнобедренный ACD и точку B на продолжении CD за C. В ABC и ABD общая AB,AC=AD и один угол при B (лучи BC,BD совпадают), но BC≠BD. Изометрия с заданным соответствием не может сохранить разные третьи стороны.',
     'Принимается ограниченный сертификат с собственными отображениями вершин, лучами, точными балансами и выбранными обоснованиями. Произвольный текст/произвольные аксиоматические системы не распознаются. Общие основания дополняют прежние конкретные применения и проверку ложного SSA.'),
    (('Как доказать SSS без самого SSS?','Сначала из SAS выводим лемму: равноудалённая точка лежит на серединном перпендикуляре.','После наложения базы разные третьи вершины заставили бы её прямую стать серединным перпендикуляром к соединяющему их отрезку.','Они оказались бы по разные стороны базы, хотя заранее выбрана одна открытая полуплоскость. Противоречие даёт совпадение.'),
     ('Докажи HL, не используя Пифагор и сам HL.','Совместим равные катеты AC,DF упорядоченными концами и выберем одну открытую полуплоскость. Прямые углы при C,F задают один и тот же перпендикулярный луч для B и образа E.',
      'Если эти вершины различны, назовём ближнюю N, дальнюю K. Гипотенузы равны: AN=AK. В прямоугольном ANC положим∠CAN=α>0, тогда∠ANC=90°−α, а смежный∠ANK=90°+α.',
      'SAS, ранее выведенный из единственности точки на луче, сравнивает ANK и AKN: пары сторон AN=AK,AK=AN и общий заключённый угол при A. Поэтому∠AKN=∠ANK=90°+α.',
      'С третьим положительным угломγ сумма треугольника ANK дала бы180°+2α+γ=180°, то есть2α+γ=0 приα,γ>0. Противоречие охватывает оба возможных порядка вершин. Значит вершины совпадают, все три образа одного движения доказаны и равенство следует по определению.')),
    (('Пишу congruent как данное.','Нужно доказать образы всех трёх вершин одним движением.'),('Для SSS принимаю пересечение окружностей единственным.','Единственность надо вывести SAS-леммой и разделением полуплоскостей.'),('Доказываю HL через Пифагор в7классе.','Используй наложение катетов, SAS-лемму равнобедренного треугольника и сумму углов.'),('Для LA путаю прилежащий и противолежащий угол.','Второй случай требует сначала дополнения до90°.')),
    (('Можно ли SAS использовать внутри SSS?','Да: SAS здесь отдельно выведен из аксиом; SSS не используется при собственном доказательстве.'),('Нужна ли одинаковая ориентация рисунков?','Нет: отражение ставит третьи вершины в одну выбранную полуплоскость.'),('Почему SSA недостаточен?','Общий отражательный контрпример сохраняет две стороны и незаключённый угол, но меняет третью сторону.')))
TOPICS=[{'id':TOPIC_ID,'grade':7,'section':'Общие основания равенства треугольников','title':'Докажи SAS, ASA, SSS и прямоугольные признаки','description':BODY['intro'],'formula':'','lesson':BODY,'order':433,'sat':'','satReady':False,'prerequisites':['g7-authored-triangle-congruence']}]
FAMILIES={TOPIC_ID:(sas,asa,sss,hl,ha,la_adjacent,la_opposite,ssa_counterexample)}
LEVELS_BY_TOPIC={TOPIC_ID:('hard',)*8}
GOAL_EVIDENCE=[{'subject':'geometry','code':code,'topic':TOPIC_ID,'status':'F','evidence':evidence} for code,evidence in (
    ('7.1.1.21','Общие авторские SAS/ASA/SSS выводятся из наложения упорядоченной базы, одной открытой полуплоскости, единственности луча/точки/пересечения прямых. SSS использует отдельно выведенную SAS-лемму серединного перпендикуляра и противоречие полуплоскостей, не SSS, не готовое пересечение окружностей и не Пифагор. Проверяются собственное соответствие, все три образа одного движения, полумера/балансы леммы и общий отражательный контрпример SSA; прежние конкретные применения сохраняются.'),
    ('7.1.1.25','Общий HL выводится наложением катета и прямого угла, одним перпендикулярным лучом, SAS-леммой равных оснований и противоречием двух тупых углов при любых разных ближней/дальней вершинах. Пифагор и HL как посылки запрещены. HA и LA при обоих расположениях острого угла сводятся к ранее выведенному ASA с собственным восстановлением дополнения до90°. Это bounded общий сертификат, не свободный текст.'))]
