"""Whole planar inequalities: authored boundaries, strictness and projection."""
import json
from fractions import Fraction as Q
from itertools import permutations
from . import algebraic_sets as sets,exact_radicals as exact
from .curriculum_extensions import material
from .function_answers import _fields,_decode
from .grading import AnswerError
from .model_answers import polynomial,scale
from .irrational_curriculum import quadratic_inequality

TOPIC_ID='g9-authored-plane-regions';LEGACY_LESSONS={}
OPS=(('lt','<'),('le','≤'),('gt','>'),('ge','≥'))
REVERSE={'lt':'gt','le':'ge','gt':'lt','ge':'le'}
REAL=((sets.NEGATIVE_INFINITY,sets.POSITIVE_INFINITY,False,False),)


def parse(raw,response):
    fields=_fields(response);values=_decode(raw,fields);result={}
    for field in fields:
        key=field['key']
        if key.startswith('boundary'):result[key]=polynomial(values[key],['x','y'])
        elif key=='projection':result[key]=sets.parse_intervals(values[key])
        else:
            if values[key] not in {o['value'] for o in field['options']}:raise AnswerError('Выбери заданный знак или способ объединения.')
            result[key]=values[key]
    return values,result


def matches(raw,response,target):
    if raw is None:return False
    _,actual=parse(raw,response);_,expected=parse(target,response)
    if actual['projection']!=expected['projection']:return False
    count=response['boundaryCount']
    if count==2 and actual['combine']!='and':return False
    for order in permutations(range(1,count+1)):
        valid=True
        for a,b in enumerate(order,1):
            ratio=scale(actual['boundary'+str(a)],expected['boundary'+str(b)])
            if ratio is None or actual['sign'+str(a)]!=(expected['sign'+str(b)] if ratio>0 else REVERSE[expected['sign'+str(b)]]):
                valid=False;break
        if valid:return True
    return False


def describe(raw,response):
    try:
        text,value=parse(raw,response)
        parts=[text['boundary'+str(k)]+' '+dict(OPS)[value['sign'+str(k)]]+' 0' for k in range(1,response['boundaryCount']+1)]
        return ' И '.join(parts)+'; проекция на Ox: '+sets.format_intervals(value['projection'])
    except (AnswerError,TypeError,ValueError,KeyError):return '—'


def task(prompt,boundaries,projection,window,steps):
    fields=[];answer={}
    for k,(expression,operation) in enumerate(boundaries,1):
        fields += [{'key':'boundary'+str(k),'label':f'Граница {k}: многочлен слева (справа 0)','kind':'expression'},
                   {'key':'sign'+str(k),'label':f'Знак неравенства {k} с нулём','kind':'choice','options':[{'value':v,'label':t} for v,t in OPS]}]
        answer['boundary'+str(k)]=expression;answer['sign'+str(k)]=operation
    if len(boundaries)==2:
        fields.append({'key':'combine','kind':'choice','label':'Как соединяются обе области?','options':[{'value':'and','label':'Пересечение: оба условия одновременно'},{'value':'or','label':'Объединение: хотя бы одно условие'}]});answer['combine']='and'
    fields.append({'key':'projection','label':'Вся проекция области на Ox (точные промежутки)','kind':'interval_set'})
    answer['projection']=sets.format_intervals(projection)
    return {'ru':prompt+' Самостоятельно задай ВСЕ границы многочленами от x,y слева, справа уже0, и их знаки. '
                  'Для системы выбери пересечение. Твой рисунок показывает только введённые неравенства: строгая граница пунктирная, нестрогая сплошная. '
                  'Отдельно запиши ВСЮ проекцию области на Ox точными промежутками, включая пустую или одноточечную; корни: sqrt(2). '
                  'Окно рисунка не является дополнительным ограничением задачи.',
            'en':prompt,'answer':json.dumps(answer,ensure_ascii=False),'response':{'kind':'plane_region','fields':fields,'boundaryCount':len(boundaries),'window':window},
            'hints':['Переноси все члены влево; при умножении на отрицательное число знак меняется.',
                     'Проекция содержит те x, для которых существует хотя бы одно подходящее y. Точки касания включаются только при выполнении всех нестрогих границ.'],
            'solution':steps+['Все границы: '+' И '.join(expr+' '+dict(OPS)[op]+' 0' for expr,op in boundaries)+'.',
                              'Проекция на Ox: '+answer['projection']+'. Ограничение окна рисунка в ответ не входит.']}


def single_parabola(i,j):
    a=(-1 if i%2 else 1)*(i%3+1);h=i-5;k=j-4;op=('lt','le','gt','ge')[(i+j)%4]
    return task(f'Изобрази всю область y {dict(OPS)[op]} {a}*(x-({h}))^2+({k}).',[(f'y-({a})*(x-({h}))^2-({k})',op)],REAL,
                [h-6,h+6,k-6,k+6],['Граница — вся парабола; знак выбирает сторону относительно неё, строгость определяет включение границы.',
                                    'При любом действительном x можно взять y выше или ниже конечного значения параболы, поэтому проекция — вся прямая.'])


def single_circle(i,j):
    h=i-5;k=j-4;r2=i%5+1;op=('lt','le','gt','ge')[(i+j)%4];inside=op in ('lt','le');closed=op=='le'
    radius=exact.sqrt(Q(r2));projection=((h-radius,h+radius,closed,closed),) if inside else REAL
    return task(f'Изобрази всю область (x-({h}))^2+(y-({k}))^2 {dict(OPS)[op]} {r2}.',[(f'(x-({h}))^2+(y-({k}))^2-{r2}',op)],projection,
                [h-4,h+4,k-4,k+4],['Сравнение квадрата расстояния с r² задаёт внутренность или внешность окружности.',
                                    'Для внутренности проекция от h−r до h+r; крайние точки требуют нестрогой окружности. У внешности при любом x существуют достаточно большие |y|.'])


def parabola_line(i,j):
    h=i-5;k=j-4;a=i%3+1;m=j-4;c=k+i-3;lower='gt' if (i+j)%2 else 'ge';upper='lt' if j%3==0 else 'le'
    strict=lower=='gt' or upper=='lt'
    projection=quadratic_inequality(Q(a),Q(-2*a*h-m),Q(a*h*h+k-c),'<' if strict else '<=')
    return task(f'Изобрази ВСЁ решение системы y {dict(OPS)[lower]} {a}*(x-({h}))^2+({k}); y {dict(OPS)[upper]} {m}*x+({c}).',
                [(f'y-{a}*(x-({h}))^2-({k})',lower),(f'y-({m})*x-({c})',upper)],projection,[h-6,h+6,k-6,k+8],
                ['Решение — пересечение области над параболой и под прямой, а не одна пробная точка.',
                 'Допустимые x требуют нижнюю высоту не больше верхней. Если хоть одна граница строгая, равенство высот не подходит.'])


def between_parabolas(i,j):
    h=i-5;k=j-4;a=i%3+1;b=j%3+1;gap=i-3;lower='gt' if j%2 else 'ge';upper='lt' if j%3==0 else 'le';strict=lower=='gt' or upper=='lt'
    projection=quadratic_inequality(Q(a+b),Q(-2*(a+b)*h),Q((a+b)*h*h-gap),'<' if strict else '<=')
    return task(f'Изобрази ВСЁ решение системы y {dict(OPS)[lower]} {a}*(x-({h}))^2+({k}); y {dict(OPS)[upper]} -{b}*(x-({h}))^2+({k+gap}).',
                [(f'y-{a}*(x-({h}))^2-({k})',lower),(f'y+{b}*(x-({h}))^2-({k+gap})',upper)],projection,[h-5,h+5,k-6,k+8],
                ['Строятся обе параболы с противоположными направлениями ветвей; решение заполняет только их общую часть.',
                 'Сравни нижнее и верхнее значения y. Отрицательный зазор даёт пустое множество, нулевой может дать одну точку лишь при двух нестрогих условиях.'])


def disk_halfplane(i,j):
    h=i-5;k=j-4;r2=i%5+1;c=h+j-4;op='gt' if i%2 else 'ge';diskop='lt' if j%2 else 'le';closed=diskop=='le';radius=exact.sqrt(Q(r2))
    projection=sets.intersect(((h-radius,h+radius,closed,closed),),((exact.rational(c),sets.POSITIVE_INFINITY,op=='ge',False),))
    return task(f'Изобрази ВСЁ решение системы (x-({h}))^2+(y-({k}))^2 {dict(OPS)[diskop]} {r2}; x {dict(OPS)[op]} {c}.',
                [(f'(x-({h}))^2+(y-({k}))^2-{r2}',diskop),(f'x-({c})',op)],projection,[h-4,h+5,k-4,k+4],
                ['Нужно одновременно находиться внутри диска и справа от вертикальной границы; вне общего участка решений нет.',
                 'Пересекаем горизонтальную проекцию диска с полупрямой. При касании точка остаётся только при включении обеих границ.'])


BODY=material('Сдай всю двумерную область: её уравнения границ, стороны, строгость и полную проекцию, а не одну удовлетворяющую точку.',
 ('Неравенство F(x,y)>0 выбирает все точки положительного знака; граница F=0 не включается. Для ≥0 граница включается. Умножение на отрицательную константу меняет знак.',
  'У y≥f(x) выбирается область над графиком; y≤g(x) выбирает под графиком. Система требует ОБА условия, поэтому её область — пересечение.',
  'Окружность (x−h)²+(y−k)²=r² ограничивает диск. Знак<задаёт внутренность без границы,≤включает границу;>и≥задают внешность.',
  'Проекция наOx — множество всехx, для которых существует хоть одноy в области. Для полосы f(x)≤y≤g(x) решают f(x)≤g(x); если одна вертикальная граница строгая, в сравнении высот нужен строгий знак.',
  'Касание верхней и нижней кривой может дать единственную точку. Она существует лишь при двух нестрогих неравенствах; при хотя бы одном строгом проекция пуста.',
  'У диска проекция[h−r;h+r]или открытый аналог; вертикальная полуплоскость обрезает её. У внешности диска проекция всяR, так как при любомx можно уйти достаточно далеко поy.',
  'Редактор рисует область приближённо только по собственным выражениям и знакам. Точные ответы и промежутки сохраняются отдельно. Граница окна не входит в математическое условие; непустота картинки не доказывает полноту области.'),
 (('y≥x²−1,y≤3.','Границы — парабола и горизонталь, обе включены.','Сечения возможны приx²−1≤3, то есть−2≤x≤2.','Нужна вся область между кривыми; проекция[-2;2], а не одна точка(0;0).'),
  ('y>x²,y≤0.','Парабола лежит не ниже0.','Приx=0 высоты совпадают, но нижняя граница строгая:0<y≤0 невозможно.','Решение и проекция пусты. При замене>на≥остаётся одна точка(0;0).'),
  ('x²+y²≤2,x≥1.','Диск пересекается с правой полуплоскостью.','Проекция диска[-√2;√2], полуплоскости[1;+inf).','Пересечение[1;√2]; обе крайние точки включены.')),
 (('Проверяю одну точку вместо всей области.','Нужны все границы и их стороны.'),('Для системы выбираю объединение.','Одновременно означает пересечение.'),('Считаю окно рисунка частью условия.','Математическая область может продолжаться за окном.')),
 (('Как рисуется строгая граница?','Пунктиром, без включения.'),('Проекция y>x² наOx?','ВсяR, для любогоx существуют подходящиеy.')))
TOPICS=[{'id':TOPIC_ID,'grade':9,'section':'Неравенства на плоскости','title':'Вся область: границы, пересечение и точная проекция','description':BODY['intro'],'formula':'','lesson':BODY,
         'order':498,'sat':'','satReady':False,'prerequisites':['g8-irrational-solution-sets']}]
FAMILIES={TOPIC_ID:(single_parabola,single_circle,parabola_line,between_parabolas,disk_halfplane)};LEVELS_BY_TOPIC={TOPIC_ID:('medium','medium','hard','hard','hard')}
GOAL_EVIDENCE=[{'subject':'algebra','code':code,'topic':TOPIC_ID,'status':'F','evidence':'Самостоятельно задаются все полные многочленные границы, строгие/нестрогие стороны и пересечение; редактор штрихует собственную двумерную область. Проверяется вся точная проекция с иррациональными концами, пустыми/одноточечными и касательными случаями. Парабола, круг/внешность, две параболы и вертикальная полуплоскость представлены.'} for code in ('9.2.2.3','9.2.2.4')]
