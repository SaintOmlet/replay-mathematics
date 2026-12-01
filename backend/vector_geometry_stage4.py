"""Complete geometric vectors and common-origin angle constructions."""
from decimal import Decimal, ROUND_HALF_UP
from fractions import Fraction as Q
import json
import math

from .curriculum_extensions import material
from .grading import AnswerError, parse_number

TOPIC_ID='g9-geometric-vectors-and-angles'
LEGACY_LESSONS={}
YES=[('yes','Да'),('no','Нет')]
KINDS=[('zero','Нулевой'),('unit','Единичный'),('other','Ненулевой, не единичный')]
ANGLE_KINDS=[('undefined','Не определён'),('zero','Нулевой'),('acute','Острый'),('right','Прямой'),('obtuse','Тупой'),('straight','Развёрнутый')]
def n(value):return str(Q(value))
def number(key,label):return {'key':key,'kind':'number','label':label}
def choice(key,label,options):return {'key':key,'kind':'choice','label':label,'options':[{'value':v,'label':text} for v,text in options]}
def sub(a,b):return (a[0]-b[0],a[1]-b[1])
def add(a,b):return (a[0]+b[0],a[1]+b[1])
def dot(a,b):return a[0]*b[0]+a[1]*b[1]
def cross(a,b):return a[0]*b[1]-a[1]*b[0]
def kind(u):return 'zero' if dot(u,u)==0 else 'unit' if dot(u,u)==1 else 'other'
def angle_kind(u,v):
    if not dot(u,u) or not dot(v,v):return 'undefined'
    product=dot(u,v)
    if not cross(u,v):return 'zero' if product>0 else 'straight'
    return 'right' if product==0 else 'acute' if product>0 else 'obtuse'
def angle(u,v):
    if not dot(u,u) or not dot(v,v):return None
    if cross(u,v)==0:return Q(0 if dot(u,v)>0 else 180)
    if dot(u,v)==0:return Q(90)
    value=math.degrees(math.atan2(float(abs(cross(u,v))),float(dot(u,v))))
    return Q(Decimal(str(value)).quantize(Decimal('.01'),rounding=ROUND_HALF_UP))

def vectors(i,j):
    case=(10*i+j)%9
    u,v=[((0,0),(1,2)),((Q(3,5),Q(4,5)),(Q(3,5),Q(4,5))),((2,1),(-4,-2)),((2,1),(-1,2)),((2,1),(1,3)),((2,-1),(-1,3)),((1,2),(3,6)),((0,0),(0,0)),((i-5,j-4),(j-3,3-i))][case]
    u,v=tuple(map(Q,u)),tuple(map(Q,v))
    if case==8:
        if u==(0,0):u=(Q(1),Q(2))
        if v==(0,0):v=(Q(-2),Q(1))
    def rotate(w):
        x,y=w
        if i%2:x=-x
        for _ in range(j%4):x,y=-y,x
        return x,y
    return rotate(u),rotate(v)
def source(i,j):
    u,v=vectors(i,j);a=(Q(i-4,2),Q(j-5,2));c=(Q(j-4,2),Q(3-i,2));o=(Q(i-5,2),Q(j-4,2))
    return {'A':a,'B':add(a,u),'C':c,'D':add(c,v),'O':o},u,v
def base_task(i,j,mode,values,fields,steps):
    points,_,_=source(i,j)
    return {'ru':'Даны направленные отрезки u=AB, v=CD: '+', '.join(name+'('+n(p[0])+';'+n(p[1])+')' for name,p in points.items())+'. '+
                 ('Из заданного начала O самостоятельно построй равный u вектор OQ и противоположный ему OR; обе координаты каждого конца вводятся тобой. Определи вид исходного u, его квадрат длины и наличие направления.' if mode=='copy' else
                  'Сравни смещённые стрелки по всем указанным отношениям. Нулевой вектор коллинеарен любому; у нулевого нет направления, сонаправленность здесь требует двух ненулевых векторов. Нулевой вектор равен своему противоположному.' if mode=='relations' else
                  'Самостоятельно перенеси ОБА вектора к O: задай концы OQ=u и OR=v. Вычисли скалярное произведение, оба квадрата длин и меньший угол от0°до180°. Угол округли до0.01° обычным правилом; остальные числа вводи точно. Если хотя бы один вектор нулевой, угол не определён: введи ∅ и выбери соответствующие пункты. Отметка угла строится только по твоим Q,R и выбору дуги.')+f' Вариант №{10*i+j+1}.',
            'en':'Classify and construct full geometric vectors, including common-origin angles.',
            'answer':json.dumps(values,ensure_ascii=False),'response':{'kind':'vector_geometry','mode':mode,'source':{name:list(map(n,p)) for name,p in points.items()},'fields':fields,'angleDecimals':2},
            'hints':['Вектор задаётся разностью конец−начало. Его можно перенести, сохранив обе компоненты; положение начала не определяет равенство.',
                     'Для ненулевых векторов угол — меньший между направлениями, а не произвольный поворот. У нулевого вектора направления нет.'], 'solution':steps}

def copy_vector(i,j):
    points,u,_=source(i,j);o=points['O'];q=add(o,u);r=sub(o,u)
    values={'xQ':n(q[0]),'yQ':n(q[1]),'xR':n(r[0]),'yR':n(r[1]),'kind':kind(u),'norm2':n(dot(u,u)),'direction':'yes' if dot(u,u)>0 else 'no'}
    fields=[number(key,key+' конца построенного вектора') for key in ('xQ','yQ','xR','yR')]+[choice('kind','Вид u',KINDS),number('norm2','|u|²'),choice('direction','У u есть направление?',YES)]
    return base_task(i,j,'copy',values,fields,[f'u=B−A=({n(u[0])};{n(u[1])}).',
                     'Равный вектор из O заканчивается в Q=O+u; противоположный — в R=O−u. При нулевом u обе конечные точки совпадают с O.',
                     f'Квадрат длины {n(dot(u,u))}. Нулевая длина даёт нулевой вектор, длина1 — единичный, прочие положительные длины — иной ненулевой.'])
def pair_relations(i,j):
    _,u,v=source(i,j);uu,vv=dot(u,u),dot(v,v);nonzero=bool(uu and vv)
    values={'kindU':kind(u),'kindV':kind(v),'equal':'yes' if u==v else 'no','opposite':'yes' if u==(-v[0],-v[1]) else 'no','collinear':'yes' if cross(u,v)==0 else 'no','codirectional':'yes' if nonzero and cross(u,v)==0 and dot(u,v)>0 else 'no','right':'yes' if nonzero and dot(u,v)==0 else 'no','normU':n(uu),'normV':n(vv)}
    fields=[choice('kindU','Вид u',KINDS),choice('kindV','Вид v',KINDS)]+[choice(key,label,YES) for key,label in [('equal','u=v?'),('opposite','u=−v?'),('collinear','Коллинеарны (включая нулевой случай)?'),('codirectional','Сонаправлены как два ненулевых?'),('right','Оба ненулевые и угол между ними90°?')]]+[number('normU','|u|²'),number('normV','|v|²')]
    return base_task(i,j,'relations',values,fields,[f'Компоненты u=({n(u[0])};{n(u[1])}), v=({n(v[0])};{n(v[1])}). Сравниваем компоненты, а не положения стрелок.',
                     f'Определитель {n(cross(u,v))}, скалярное произведение {n(dot(u,v))}. Нулевой определитель означает коллинеарность; для сонаправленности ещё нужны ненулевые длины и положительное произведение.',
                     'Равенство требует одинаковых компонент, противоположность — их смены знака. Квадраты длин '+n(uu)+' и '+n(vv)+'. При двух нулевых одновременно верны равенство и противоположность.'])
def common_origin_angle(i,j):
    points,u,v=source(i,j);q=add(points['O'],u);r=add(points['O'],v);theta=angle(u,v)
    values={'xQ':n(q[0]),'yQ':n(q[1]),'xR':n(r[0]),'yR':n(r[1]),'dot':n(dot(u,v)),'normU':n(dot(u,u)),'normV':n(dot(v,v)),'angleKind':angle_kind(u,v),'angle':'∅' if theta is None else n(theta),'arc':'undefined' if theta is None else 'minor'}
    fields=[number(key,key+' конца перенесённого вектора') for key in ('xQ','yQ','xR','yR')]+[number('dot','u·v'),number('normU','|u|²'),number('normV','|v|²'),choice('angleKind','Вид меньшего угла',ANGLE_KINDS),number('angle','Угол в градусах до0.01°; при нулевом векторе ∅'),choice('arc','Какую область угла ты отмечаешь?',[('minor','Меньший угол от0°до180°'),('reflex','Поворот более180°'),('undefined','Угол не определён')])]
    return base_task(i,j,'angle',values,fields,[f'Переносим компоненты u=({n(u[0])};{n(u[1])}), v=({n(v[0])};{n(v[1])}) к одному O, сохраняя направления и длины.',
                     f'u·v={n(dot(u,v))}, |u|²={n(dot(u,u))}, |v|²={n(dot(v,v))}. Для ненулевых cosθ=(u·v)/(|u||v|).',
                     'Угол не определён, поскольку у нулевого вектора нет направления.' if theta is None else f'Меньший угол θ={n(theta)}° после требуемого округления. Знак скалярного произведения различает острый/прямой/тупой, коллинеарность отдельно даёт0°или180°.'])

def parse(raw,response):
    if not isinstance(raw,str) or not raw or len(raw)>512:raise AnswerError('Заполни все поля векторного чертежа; предел512 знаков.')
    def unique(pairs):
        result={}
        for key,value in pairs:
            if key in result:raise AnswerError('Названия полей не должны повторяться.')
            result[key]=value
        return result
    try:value=json.loads(raw,object_pairs_hook=unique)
    except (ValueError,RecursionError):raise AnswerError('Не удалось прочитать векторный чертёж.') from None
    fields=response['fields']
    if not isinstance(value,dict) or set(value)!={field['key'] for field in fields}:raise AnswerError('Нужны все поля без лишних.')
    result={}
    for field in fields:
        raw=value[field['key']]
        if not isinstance(raw,str) or not raw.strip() or len(raw)>64:raise AnswerError('Заполни каждое поле точным числом или предложенным вариантом.')
        if field['kind']=='number':
            if field['key']=='angle' and raw.strip()=='∅':result['angle']=None;continue
            number=parse_number(raw)
            if number is None or abs(number)>100000:raise AnswerError('Числа должны быть по модулю не больше100000.')
            result[field['key']]=number
        else:
            if raw not in {item['value'] for item in field['options']}:raise AnswerError('Выбери один из предложенных пунктов.')
            result[field['key']]=raw
    return result
def matches(raw,response,target=None):
    if raw is None:return False
    value=parse(raw,response);points={name:tuple(map(Q,p)) for name,p in response['source'].items()};u=sub(points['B'],points['A']);v=sub(points['D'],points['C']);mode=response['mode']
    def point(name):return (value['x'+name],value['y'+name])
    if mode in ('copy','angle'):
        if point('Q')!=add(points['O'],u) or point('R')!=(sub(points['O'],u) if mode=='copy' else add(points['O'],v)):return False
    if mode=='copy':return value['kind']==kind(u) and value['norm2']==dot(u,u) and value['direction']==('yes' if dot(u,u)>0 else 'no')
    if mode=='angle':return value['dot']==dot(u,v) and value['normU']==dot(u,u) and value['normV']==dot(v,v) and value['angleKind']==angle_kind(u,v) and value['angle']==angle(u,v) and value['arc']==('undefined' if angle(u,v) is None else 'minor')
    if mode=='relations':
        uu,vv=dot(u,u),dot(v,v);nonzero=bool(uu and vv)
        expected={'kindU':kind(u),'kindV':kind(v),'equal':'yes' if u==v else 'no','opposite':'yes' if u==(-v[0],-v[1]) else 'no','collinear':'yes' if cross(u,v)==0 else 'no','codirectional':'yes' if nonzero and cross(u,v)==0 and dot(u,v)>0 else 'no','right':'yes' if nonzero and dot(u,v)==0 else 'no','normU':uu,'normV':vv}
        return value==expected
    raise AnswerError('Неизвестная векторная задача.')
def describe(raw,response):
    try:
        value=parse(raw,response)
        return '; '.join(field['label']+': '+('∅' if value[field['key']] is None else n(value[field['key']]) if field['kind']=='number' else next(option['label'] for option in field['options'] if option['value']==value[field['key']])) for field in response['fields'])
    except (AnswerError,ValueError,TypeError):return '—'

BODY=material('Работай с направленными отрезками как с полными геометрическими векторами: переносом, противоположностью и отмеченным меньшим углом.',
 ('Вектор AB имеет компоненты B−A, длину и направление. Начало можно переносить: вектор из O с теми же компонентами заканчивается в O+(B−A). Противоположный имеет компоненты с обратным знаком и конец O−(B−A).',
  'Нулевой вектор имеет длину0, начала и конец совпадают; направления нет. Он равен своему противоположному. Единичный имеет длину1, в том числе при наклонных компонентах3/5,4/5. Проверяй сумму квадратов, а не каждую компоненту отдельно.',
  'Равные векторы имеют одинаковые компоненты, противоположные — противоположные. Коллинеарность означает нулевой определитель; по принятой конвенции нулевой коллинеарен любому. Сонаправленность здесь требует двух ненулевых коллинеарных и положительного скалярного произведения.',
  'Чтобы геометрически найти угол двух ненулевых векторов, перенеси оба к общему началу, не меняя компоненты. Отметь меньший угол0°≤θ≤180°. Соединять произвольные исходные начала вместо переноса нельзя.',
  'cosθ=(u·v)/(|u||v|). Положительное произведение даёт острый угол, нулевое у двух ненулевых —90°, отрицательное — тупой. Коллинеарные сонаправленные дают0°, противоположные180°. Если один вектор нулевой, угол не определён, деление на длину запрещено.',
  'В задаче угол записывается в градусах с округлением до0.01°; координаты, скалярное произведение и квадраты длин остаются точными дробями. Выбранная дуга и оба конца перенесённых стрелок — части ответа, одного числового угла недостаточно.'),
 (('AB: A(2;1),B(5;5). Из O(−1;2) построй равный и противоположный.',
   'u=(3;4), |u|²=25. Положение A не входит в определение равного вектора.',
   'Равный OQ имеет конец Q=(−1;2)+(3;4)=(2;6). Противоположный OR заканчивается в R=(−4;−2).',
   'Обе полные стрелки проверяются по разностям концов; длина каждой5.'),
  ('Найди меньший угол u=(2;1),v=(1;3).',
   'Переноси к одному началу и отметь угол между лучами с этими направлениями.',
   'u·v=5, |u|²=5, |v|²=10; cosθ=5/√50. Оба ненулевые.',
   'θ=45°. Для u=(0;0) тот же вопрос не имел бы определённого угла, а не давал0°.')),
 (('Равные стрелки обязаны начинаться в одной точке.','Равенство определяется компонентами; начала могут различаться.'),('Нулевой угол и нулевой вектор — одно и то же.','У ненулевых сонаправленных угол0°; у нулевого вектора угол не определён.'),('Достаточно правильного числа градусов.','Нужны также оба правильно перенесённых вектора и отметка меньшей области.')),
 (('Противоположен ли нулевой самому себе?','Да.'),('Вектор(3/5;4/5) единичный?','Да, сумма квадратов1.'),('Какие углы у ненулевых противоположных?','180°.')))
TOPICS=[{'id':TOPIC_ID,'grade':9,'section':'Геометрические векторы','title':'Равные и противоположные векторы, весь угол','description':BODY['intro'],'formula':r'$\cos\theta=\frac{u\cdot v}{|u||v|}$','lesson':BODY,'order':405,'sat':'','satReady':False,'prerequisites':[]}]
FAMILIES={TOPIC_ID:(copy_vector,pair_relations,common_origin_angle)}
LEVELS_BY_TOPIC={TOPIC_ID:('medium','hard','hard')}
GOAL_EVIDENCE=[{'subject':'geometry','code':code,'topic':TOPIC_ID,'status':'F','evidence':text} for code,text in (
 ('9.1.4.1','По смещённым стрелкам самостоятельно определяются нулевые/единичные, равные/противоположные/коллинеарные/сонаправленные случаи; строятся оба конца равного и противоположного из заданной точки, включая нулевую и наклонную единичную конфигурации.'),
 ('9.1.3.5','Оба вектора самостоятельно переносятся к общему началу, вводятся компоненты концов, скалярное произведение и квадраты длин; отмечается меньшая область угла, вычисляется величина до0.01°. Разные четверти, наклонные,0/90/180°, острые/тупые и неопределённость у нулевого проверяются.'),
 ('9.1.4.5','Геометрическое определение реализовано переносом ОБОИХ полных векторов к общей точке и собственной отметкой меньшего угла; одного готового числа недостаточно, нулевой случай отделён.'))]
