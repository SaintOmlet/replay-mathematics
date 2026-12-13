"""Bounded immutable compass/straightedge construction graph.

Only previously created points/curves may be referenced. Intersection
coordinates are authored by the learner and checked by exact residuals.
No numerical intersection solver, floating verdict or arbitrary point exists.
"""
import json
from dataclasses import dataclass

from . import exact_radicals as E
from .grading import AnswerError

MAX_STEPS=32
MAX_RAW=8192
MODES=('midpoint','perp_bisector','perp_on','perp_off','copy_angle','angle_bisector','triangle_sss','triangle_sas','triangle_asa','divide_segment','proportional_length','angle_sine','angle_cosine','angle_tangent','angle_cotangent','regular3','regular4','regular5','regular6','regular8')
NAMES={
    'midpoint':set('AB'),'perp_bisector':set('AB'),'perp_on':set('ABP'),'perp_off':set('ABP'),
    'copy_angle':set('OABTU'),'angle_bisector':set('OAB'),
    'triangle_sss':set('TUMNRSKL'),'triangle_sas':set('OABTUMNRS'),'triangle_asa':set('OABPQRTUDE'),
    'divide_segment':set('ABU'),'proportional_length':set('TUVABMNRS'),
    **{mode:set('TUMNRS') for mode in ('angle_sine','angle_cosine','angle_tangent','angle_cotangent')},
    **{mode:set('OA') for mode in ('regular3','regular4','regular5','regular6','regular8')}}


def minus(a,b):return tuple(x-y for x,y in zip(a,b))
def dot(a,b):return a[0]*b[0]+a[1]*b[1]
def cross(a,b):return a[0]*b[1]-a[1]*b[0]
def distance2(a,b):return dot(minus(a,b),minus(a,b))
def sign(value):return 0 if value==0 else 1 if value>0 else -1


@dataclass(frozen=True)
class Object:
    kind: str
    data: tuple
    parents: tuple=()
    operation: str='given'


def number_domain(response):
    domain=response.get('numberDomain')
    if response.get('given',{}).get('mode')=='regular5':
        if domain!='pentagon':raise AnswerError('Для правильного пятиугольника нужен изолированный числовой язык pentagon.')
        from . import pentagon_exact
        return pentagon_exact
    if 'numberDomain' in response:raise AnswerError('Специальный числовой язык разрешён только в построении правильного пятиугольника.')
    return E


def coordinate(raw,domain=E):
    if not isinstance(raw,str) or not raw.strip() or len(raw)>120:raise AnswerError('Координата — непустая точная строка до120 знаков.')
    value=domain.parse(raw)
    if value < -10000 or value > 10000:raise AnswerError('Координаты ограничены диапазоном от−10000 до10000.')
    return value


def point(raw,domain=E):
    if not isinstance(raw,list) or len(raw)!=2:raise AnswerError('Точка задаётся ровно двумя точными координатами.')
    return tuple(coordinate(value,domain) for value in raw)


def source(response):
    if not isinstance(response,dict) or response.get('kind')!='compass_construction':raise AnswerError('Неизвестный формат построения циркулем и линейкой.')
    g=response.get('given');raw=response.get('source')
    if not isinstance(g,dict) or g.get('mode') not in MODES or set(g)!=({'mode','side','n'} if g.get('mode')=='divide_segment' else {'mode','side'}) or type(g.get('side')) is not int or g['side'] not in (-1,0,1):raise AnswerError('Неизвестные исходные параметры построения.')
    mode=g['mode']
    if mode=='divide_segment' and (type(g['n']) is not int or not 2<=g['n']<=7):raise AnswerError('В этом ограниченном графе деление поддерживается для n от2 до7.')
    if not isinstance(raw,dict) or set(raw)!=NAMES[mode]:raise AnswerError('Нужны все исходные точки данного построения.')
    domain=number_domain(response);points={name:point(value,domain) for name,value in raw.items()}
    if mode in ('midpoint','perp_bisector','perp_on','perp_off'):
        if points['A']==points['B']:raise AnswerError('Исходные A,B должны различаться.')
        if mode in ('perp_on','perp_off'):
            on=cross(minus(points['P'],points['A']),minus(points['B'],points['A']))==0
            if on!=(mode=='perp_on'):raise AnswerError('Положение P не соответствует исходному условию.')
    if mode in ('copy_angle','angle_bisector','triangle_sas','triangle_asa'):
        if cross(minus(points['A'],points['O']),minus(points['B'],points['O']))==0:raise AnswerError('Исходный угол должен быть невырожденным, меньше180°.')
    if mode=='triangle_asa' and cross(minus(points['Q'],points['P']),minus(points['R'],points['P']))==0:raise AnswerError('Второй исходный угол должен быть невырожденным.')
    if mode=='copy_angle' or mode.startswith('triangle_') or mode in ('proportional_length','angle_sine','angle_cosine','angle_tangent','angle_cotangent'):
        if points['T']==points['U']:raise AnswerError('Начало и направление целевого луча должны различаться.')
    segments=(('M','N'),('R','S'),('K','L')) if mode=='triangle_sss' else (('M','N'),('R','S')) if mode=='triangle_sas' else (('D','E'),) if mode=='triangle_asa' else ()
    if any(points[a]==points[b] for a,b in segments):raise AnswerError('Данный отрезок длины не может быть нулевым.')
    if mode=='divide_segment' and cross(minus(points['B'],points['A']),minus(points['U'],points['A']))==0:raise AnswerError('Отрезок AB ненулевой, а вспомогательный AU не лежит на его прямой.')
    if mode=='proportional_length':
        if cross(minus(points['U'],points['T']),minus(points['V'],points['T']))==0:raise AnswerError('Вспомогательный TV не должен лежать на целевой прямой.')
        if any(points[a]==points[b] for a,b in (('A','B'),('M','N'),('R','S'))):raise AnswerError('Все три данные длины строго положительны.')
    if mode in ('angle_sine','angle_cosine','angle_tangent','angle_cotangent'):
        first,second=distance2(points['M'],points['N']),distance2(points['R'],points['S'])
        if first==0 or second==0 or mode in ('angle_sine','angle_cosine') and first>=second:raise AnswerError('Для острого угла отношение положительно; sin/cos дополнительно строго меньше1.')
    if mode.startswith('regular') and points['O']==points['A']:raise AnswerError('Радиус исходной окружности должен быть положительным.')
    return mode,g['side'],points


def loads(raw):
    if not isinstance(raw,str) or not raw.strip() or len(raw)>MAX_RAW:raise AnswerError('Запиши собственные шаги построения, до8192 знаков.')
    def unique(pairs):
        result=dict(pairs)
        if len(result)!=len(pairs):raise AnswerError('Ключи объектов построения не должны повторяться.')
        return result
    try:result=json.loads(raw,object_pairs_hook=unique)
    except (ValueError,RecursionError):raise AnswerError('Не удалось прочитать граф построения.') from None
    if not isinstance(result,dict) or set(result)!={'steps','final'}:raise AnswerError('Нужны только собственные steps и итог final.')
    if not isinstance(result['steps'],list) or not 1<=len(result['steps'])<=MAX_STEPS:raise AnswerError('Построение содержит от1 до32 собственных шагов.')
    return result


def line_data(p,q):
    if p==q:raise AnswerError('Две совпавшие точки не задают прямую.')
    a=p[1]-q[1];b=q[0]-p[0]
    return a,b,-a*p[0]-b*p[1]


def contains(obj,p):
    if obj.kind=='line':
        a,b,c=obj.data;return a*p[0]+b*p[1]+c==0
    if obj.kind=='circle':
        center,r2=obj.data;return distance2(center,p)==r2
    return False


def finite_pair(first,second):
    if first.kind=='line' and second.kind=='line':
        a,b,_=first.data;d,e,_=second.data
        if a*e-b*d==0:raise AnswerError('Параллельные или совпадающие прямые не задают единственную точку пересечения.')
    elif first.kind=='circle' and second.kind=='circle':
        center,r2=first.data;other,s2=second.data
        if center==other:
            raise AnswerError('Совпадающие окружности имеют бесконечно много общих точек; концентрические разные окружности не пересекаются.')


def graph(raw,response):
    mode,side,points=source(response);answer=loads(raw);objects={name:Object('point',p) for name,p in points.items()}
    for index,step in enumerate(answer['steps'],1):
        identifier='s'+str(index)
        if not isinstance(step,dict) or step.get('id')!=identifier or step.get('op') not in ('line','circle','intersection'):raise AnswerError('Каждый шаг имеет собственный неизменяемый id s1,s2,… и разрешённую операцию.')
        operation=step['op'];keys={'id','op','refs'}|({'point'} if operation=='intersection' else set())
        if set(step)!=keys:raise AnswerError('В шаге '+identifier+' неизвестные или пропущенные параметры.')
        refs=step['refs'];count=3 if operation=='circle' else 2
        if not isinstance(refs,list) or len(refs)!=count or any(not isinstance(ref,str) or ref not in objects for ref in refs):raise AnswerError('Шаг '+identifier+' может ссылаться только на нужное число уже построенных объектов; ссылка вперёд запрещена.')
        inputs=[objects[ref] for ref in refs]
        if operation=='line':
            if any(obj.kind!='point' for obj in inputs):raise AnswerError('Прямая строится по двум предыдущим точкам.')
            data=line_data(inputs[0].data,inputs[1].data);obj=Object('line',data,tuple(refs),'line')
        elif operation=='circle':
            if any(obj.kind!='point' for obj in inputs):raise AnswerError('Окружность задаётся центром и двумя концами переносимого отрезка.')
            center,a,b=(obj.data for obj in inputs);r2=distance2(a,b)
            if r2==0:raise AnswerError('Радиус окружности должен быть положительным, нулевой отрезок не задаёт окружность.')
            obj=Object('circle',(center,r2),tuple(refs),'circle')
        else:
            if any(obj.kind not in ('line','circle') for obj in inputs):raise AnswerError('Пересекаются две предыдущие прямые/окружности, не точки.')
            finite_pair(*inputs);p=point(step['point'],number_domain(response))
            if not all(contains(curve,p) for curve in inputs):raise AnswerError('Шаг '+identifier+': твои точные координаты не принадлежат обоим указанным объектам. Координаты не исправляются автоматически.')
            obj=Object('point',p,tuple(refs),'intersection')
        objects[identifier]=obj
    return mode,side,points,answer,objects


def ancestor_intersection(name,objects):
    seen=set();pending=[name]
    while pending:
        current=pending.pop()
        if current in seen:continue
        seen.add(current);obj=objects[current]
        if obj.operation=='intersection':return True
        pending.extend(obj.parents)
    return False


def reference(name,kind,objects,derived=False):
    if not isinstance(name,str) or name not in objects or objects[name].kind!=kind:raise AnswerError('Итоговая ссылка должна указывать на существующий объект нужного типа.')
    obj=objects[name]
    if derived and (obj.operation!='intersection' if kind=='point' else obj.operation!='line' or not ancestor_intersection(name,objects)):raise AnswerError('Итог должен быть получен собственным пересечением/прямой с построенной точкой, а не угаданной свободной координатой.')
    return obj


def final_objects(final,keys,objects):
    if not isinstance(final,dict) or set(final)!=set(keys):raise AnswerError('Заполни все требуемые итоговые ссылки без лишних полей.')
    return {key:reference(final[key],'line' if key=='line' else 'point',objects,True) for key in keys}


def same_angle(u,v,t,w):
    if not all(dot(vector,vector)>0 for vector in (u,v,t,w)):return False
    first,second=dot(u,v),dot(t,w)
    return sign(first)==sign(second) and first*first*dot(t,t)*dot(w,w)==second*second*dot(u,u)*dot(v,v)


def matches(raw,response,target=None):
    if raw is None:return False
    mode,side,p,answer,objects=graph(raw,response);final=answer['final']
    if mode=='divide_segment':
        n=response['given']['n']
        if not isinstance(final,dict) or set(final)!={'points'} or not isinstance(final['points'],list) or len(final['points'])!=n-1:raise AnswerError('Укажи все n−1 построенные точки деления по порядку от A к B.')
        division=[reference(name,'point',objects,True).data for name in final['points']]
        return all(all(n*(value-a)==index*(b-a) for value,a,b in zip(q,p['A'],p['B'])) for index,q in enumerate(division,1))
    if mode=='proportional_length':
        q=final_objects(final,('point',),objects)['point'].data;ray=minus(p['U'],p['T']);w=minus(q,p['T'])
        return cross(ray,w)==0 and dot(ray,w)>0 and dot(w,w)*distance2(p['R'],p['S'])==distance2(p['A'],p['B'])*distance2(p['M'],p['N'])
    if mode in ('angle_sine','angle_cosine','angle_tangent','angle_cotangent'):
        result=final_objects(final,('line','point'),objects);q=result['point'].data;t=minus(p['U'],p['T']);w=minus(q,p['T']);d,c=dot(t,w),cross(t,w)
        if not contains(result['line'],p['T']) or not contains(result['line'],q) or d<=0 or c==0 or side and sign(c)!=side:return False
        first,second=distance2(p['M'],p['N']),distance2(p['R'],p['S'])
        if mode=='angle_sine':return c*c*second==first*dot(t,t)*dot(w,w)
        if mode=='angle_cosine':return d*d*second==first*dot(t,t)*dot(w,w)
        if mode=='angle_tangent':return c*c*second==first*d*d
        return d*d*second==first*c*c
    if mode.startswith('regular'):
        n=int(mode[-1])
        if not isinstance(final,dict) or set(final)!={'vertices','sides'} or not all(isinstance(final[key],list) and len(final[key])==n for key in ('vertices','sides')):raise AnswerError('Укажи все вершины и все стороны правильного многоугольника по порядку, начиная с A.')
        if final['vertices'][0]!='A':raise AnswerError('Первая вершина — заданная A на окружности.')
        vertices=[reference(name,'point',objects,index>0).data for index,name in enumerate(final['vertices'])];curves=[reference(name,'line',objects) for name in final['sides']]
        if len(set(vertices))!=n:return False
        radii=[minus(q,p['O']) for q in vertices];r2=distance2(p['O'],p['A']);cosine=(E.sqrt(5)-1)/4 if n==5 else {3:E.rational(-1)/2,4:E.rational(0),6:E.rational(1)/2,8:E.sqrt(2)/2}[n]
        orientation=sign(cross(radii[0],radii[1]))
        if not orientation or side and orientation!=side:return False
        for index,(q,radius,line) in enumerate(zip(vertices,radii,curves)):
            next_vertex=vertices[(index+1)%n];next_radius=radii[(index+1)%n]
            if dot(radius,radius)!=r2 or dot(radius,next_radius)!=r2*cosine or sign(cross(radius,next_radius))!=orientation or not contains(line,q) or not contains(line,next_vertex):return False
        return True
    if mode=='midpoint':
        obj=final_objects(final,('point',),objects)['point'];return all(2*x==a+b for x,a,b in zip(obj.data,p['A'],p['B']))
    if mode=='perp_bisector':
        obj=final_objects(final,('line',),objects)['line'];u=minus(p['B'],p['A']);middle=tuple((a+b)/2 for a,b in zip(p['A'],p['B']))
        return contains(obj,middle) and cross(obj.data[:2],u)==0
    if mode in ('perp_on','perp_off'):
        result=final_objects(final,('line','foot'),objects);line=result['line'];h=result['foot'].data;u=minus(p['B'],p['A'])
        return contains(line,p['P']) and cross(line.data[:2],u)==0 and contains(line,h) and cross(minus(h,p['A']),u)==0
    if mode in ('copy_angle','angle_bisector'):
        result=final_objects(final,('line','point'),objects);q=result['point'].data;origin=p['T'] if mode=='copy_angle' else p['O'];w=minus(q,origin)
        if not contains(result['line'],origin) or not contains(result['line'],q) or dot(w,w)==0:return False
        u,v=minus(p['A'],p['O']),minus(p['B'],p['O'])
        if mode=='copy_angle':
            t=minus(p['U'],p['T']);return same_angle(u,v,t,w) and (side==0 or sign(cross(t,w))==side)
        orientation=sign(cross(u,v))
        return sign(cross(u,w))==orientation and sign(cross(w,v))==orientation and dot(w,u)>0 and dot(w,v)>0 and dot(w,u)**2*dot(v,v)==dot(w,v)**2*dot(u,u)
    if not isinstance(final,dict) or set(final)!={'vertices','sides'}:raise AnswerError('Укажи три вершины и три построенные стороны треугольника.')
    vertices=final['vertices'];sides=final['sides']
    if not isinstance(vertices,list) or len(vertices)!=3 or not isinstance(sides,list) or len(sides)!=3:raise AnswerError('Нужны ровно три вершины и три стороны в порядке AB,BC,CA.')
    if vertices[0]!='T':raise AnswerError('Первая вершина — заданная начальная точка T.')
    a=reference(vertices[0],'point',objects).data;b=reference(vertices[1],'point',objects,True).data;c=reference(vertices[2],'point',objects,True).data
    curves=[reference(name,'line',objects) for name in sides]
    if any(not contains(curve,start) or not contains(curve,end) for curve,start,end in zip(curves,(a,b,c),(b,c,a))):return False
    ab,ac=minus(b,a),minus(c,a);ray=minus(p['U'],p['T']);orientation=sign(cross(ab,ac))
    if orientation==0 or cross(ab,ray)!=0 or dot(ab,ray)<=0 or side and orientation!=side:return False
    if mode=='triangle_sss':return distance2(a,b)==distance2(p['M'],p['N']) and distance2(a,c)==distance2(p['R'],p['S']) and distance2(b,c)==distance2(p['K'],p['L'])
    if mode=='triangle_sas':return distance2(a,b)==distance2(p['M'],p['N']) and distance2(a,c)==distance2(p['R'],p['S']) and same_angle(minus(p['A'],p['O']),minus(p['B'],p['O']),ab,ac)
    return distance2(a,b)==distance2(p['D'],p['E']) and same_angle(minus(p['A'],p['O']),minus(p['B'],p['O']),ab,ac) and same_angle(minus(p['Q'],p['P']),minus(p['R'],p['P']),minus(a,b),minus(c,b))


def describe(raw,response):
    if raw is None:return '—'
    try:
        _,_,_,answer,_=graph(raw,response)
        steps=['{}: {}({}){}'.format(step['id'],step['op'],', '.join(step['refs']),' → ('+'; '.join(step['point'])+')' if step['op']=='intersection' else '') for step in answer['steps']]
        return '; '.join(steps)+'; итог: '+json.dumps(answer['final'],ensure_ascii=False)
    except (AnswerError,TypeError,ValueError):return '—'
