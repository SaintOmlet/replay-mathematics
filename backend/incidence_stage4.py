"""Authored points and lines: exact incidence, order and parallel construction."""
from fractions import Fraction as Q
import json

from .curriculum_extensions import material
from .function_answers import _decode, _fields
from .grading import AnswerError, parse_number

TOPIC_ID = 'g7-authored-points-lines-order'
LEGACY_LESSONS = {}


def add(p, v, t=1): return tuple(x+t*y for x,y in zip(p,v))
def sub(p, q): return tuple(x-y for x,y in zip(p,q))
def cross(p, q): return p[0]*q[1]-p[1]*q[0]
def dot(p, q): return sum(x*y for x,y in zip(p,q))
def line(p, q):
    x,y = sub(q,p)
    if not (x or y): raise AnswerError('Две точки прямой должны быть различны.')
    return y,-x,x*p[1]-y*p[0]
def evaluate(coefficients, p): return coefficients[0]*p[0]+coefficients[1]*p[1]+coefficients[2]
def point(values, name): return values['x'+name], values['y'+name]
def point_fields(name, label):
    return [{'key':axis+name,'kind':'number','label':label+': '+axis} for axis in ('x','y')]
def choice(key,label,options):
    return {'key':key,'kind':'choice','label':label,'options':[{'value':v,'label':t} for v,t in options]}
COEFFICIENTS = [{'key':k,'kind':'number','label':'Твоя прямая ax+by+c=0: '+k} for k in ('a','b','c')]
RELATIONS = [('intersect','Пересекаются в одной точке'),('parallel','Параллельны и различны'),('coincident','Совпадают')]


def decode(raw,response):
    values = _decode(raw,_fields(response)); result={}
    for field in response['fields']:
        key=field['key']; text=values[key].strip()
        if field['kind']=='choice':
            if text not in {o['value'] for o in field['options']}: raise AnswerError('Выбери предложенный вариант.')
            result[key]=text
        elif text=='∅': result[key]=None
        else:
            value=parse_number(text)
            if value is None or abs(value)>10000: raise AnswerError('Введи число или дробь по модулю не больше 10000.')
            result[key]=value
    return result


def matches(raw,response,target=None):
    if raw is None: return False
    values=decode(raw,response)
    source={key:tuple(map(Q,p)) for key,p in response['source'].items()}
    a,b=source['A'],source['B']; direction=sub(b,a); ab=line(a,b); mode=response['mode']
    def on(p): return p is not None and None not in p and cross(direction,sub(p,a))==0
    def along(p): return dot(sub(p,a),direction)/dot(direction,direction)
    if mode in ('line','intersection','parallel'):
        coefficients=tuple(values[k] for k in ('a','b','c'))
        if None in coefficients or coefficients[:2]==(0,0): return False
        if mode!='parallel' and (evaluate(coefficients,a) or evaluate(coefficients,b)): return False
    if mode=='line':
        p,q=point(values,'P'),point(values,'Q')
        return (on(p) and None not in q and not on(q)
                and values['belongs']==('on' if on(source['C']) else 'off'))
    if mode=='intersection':
        second=line(source['C'],source['D']); det=ab[0]*second[1]-ab[1]*second[0]
        relation='intersect' if det else 'coincident' if not evaluate(ab,source['C']) else 'parallel'
        count={'intersect':'1','coincident':'many','parallel':'0'}[relation]
        if values['relation']!=relation or values['count']!=count: return False
        p=point(values,'X')
        return (None not in p and evaluate(ab,p)==evaluate(second,p)==0) if det else p==(None,None)
    if mode=='parallel':
        c=source['C']; d=point(values,'D')
        return (evaluate(coefficients,c)==0 and coefficients[0]*ab[1]==coefficients[1]*ab[0]
                and None not in d and d!=c and evaluate(coefficients,d)==0 and values['count']=='1')
    if mode=='order':
        t=along(source['C']); middle='A' if t<0 else 'C' if t<1 else 'B'
        m,n=point(values,'M'),point(values,'N')
        return values['middle']==middle and on(m) and 0<along(m)<1 and on(n) and along(n)>1
    if mode=='separation':
        p,q=source['P'],source['Q']; sp,sq=evaluate(ab,p),evaluate(ab,q)
        opposite=sp*sq<0; r,s,t=point(values,'R'),point(values,'S'),point(values,'T')
        if (None in r or None in s or evaluate(ab,r)*sp<=0 or evaluate(ab,s)*sp>=0
                or values['sides']!=('opposite' if opposite else 'same')
                or values['meets']!=('yes' if opposite else 'no')): return False
        if not opposite:return t==(None,None)
        pq=sub(q,p)
        return None not in t and evaluate(ab,t)==0 and cross(pq,sub(t,p))==0 and 0<dot(sub(t,p),pq)<dot(pq,pq)
    raise AnswerError('Неизвестный вид построения прямых.')


def describe(raw,response):
    try:
        values=decode(raw,response);result=[]
        for field in response['fields']:
            value=values[field['key']]
            text=next(o['label'] for o in field['options'] if o['value']==value) if field['kind']=='choice' else '∅' if value is None else str(value)
            result.append(field['label']+': '+text)
        return '; '.join(result)
    except (AnswerError,TypeError,ValueError,KeyError): return '—'


def make(i,j,mode):
    a=(Q(i-5),Q(j-5)); vectors=((0,1),(1,0),(1,2),(2,-1),(-1,3))
    v=tuple(map(Q,vectors[(i+j)%5])); normal=(-v[1],v[0]); b=add(a,v,2)
    source={'A':a,'B':b}; lines=[['A','B']]; answer={}; fields=[]
    ab=line(a,b)
    if mode in ('line','intersection'): fields=list(COEFFICIENTS);answer.update(zip(('a','b','c'),map(str,ab)))
    if mode=='line':
        c=add(add(a,v,Q(j+1,3)),normal,0 if i%2 else Q(1,2));source['C']=c
        fields+=point_fields('P','Твоя точка P на прямой')+point_fields('Q','Твоя точка Q вне прямой')
        fields+=[choice('belongs','Принадлежит ли заданная C прямой AB?',[('on','Принадлежит'),('off','Не принадлежит')])]
        points={'P':add(a,v,Q(1,3)),'Q':add(a,normal)};answer['belongs']='on' if not evaluate(ab,c) else 'off'
        prompt='Построй прямую через различные точки A и B: введи три коэффициента ax+by+c=0. Отметь свою P на этой прямой и свою Q вне неё. Отдельно классифицируй заданную C.'
    elif mode=='intersection':
        relation=j%3;c=add(a,v,Q(j+1,3))
        if relation!=0:c=add(c,normal)
        d=add(c,normal if relation==2 else v)
        source.update(C=c,D=d);lines.append(['C','D'])
        fields+=point_fields('X','Общая точка X; если не единственная, ∅')
        fields+=[choice('relation','Взаимное положение AB и CD',RELATIONS),choice('count','Сколько общих точек?',[('0','Ни одной'),('1','Одна'),('many','Бесконечно много')])]
        second=line(c,d);det=ab[0]*second[1]-ab[1]*second[0]
        points={'X':((ab[1]*second[2]-second[1]*ab[2])/det,(ab[2]*second[0]-second[2]*ab[0])/det)} if det else {'X':(None,None)}
        answer.update(relation=('coincident','parallel','intersect')[relation],count=('many','0','1')[relation])
        prompt='Введи уравнение AB. Определи взаимное положение прямых AB и CD и число общих точек. Если общая точка единственная, построй её обеими координатами; иначе введи ∅ в обеих координатах X. Совпавшие прямые не считай различными параллельными.'
    elif mode=='parallel':
        c=add(add(a,v,Q(j+1,3)),normal);source['C']=c;coefficients=line(c,add(c,v))
        fields=list(COEFFICIENTS)+point_fields('D','Твоя точка D на новой прямой, отличная от C')
        fields+=[choice('count','Сколько прямых через C параллельно AB?',[('0','Ни одной'),('1','Одна'),('many','Бесконечно много')])]
        answer.update(zip(('a','b','c'),map(str,coefficients)));answer['count']='1';points={'D':add(c,v)}
        prompt='Через внешнюю точку C построй прямую, параллельную AB: введи её уравнение ax+by+c=0 и свою вторую точку D, отличную от C. Укажи число возможных прямых. Вертикальная прямая тоже допускается.'
    elif mode=='order':
        t=(Q(-2),Q(-1),Q(1,3),Q(2),Q(3),Q(1,2))[j%6];source['C']=add(a,sub(b,a),t)
        fields=[choice('middle','Какая из трёх заданных точек лежит между двумя другими?',[(key,key) for key in ('A','B','C')])]
        fields+=point_fields('M','Твоя M строго между A и B')+point_fields('N','Твоя N на луче AB за точкой B')
        answer['middle']='A' if t<0 else 'C' if t<1 else 'B';points={'M':add(a,v),'N':add(a,v,3)}
        prompt='Точки A, B, C различны и лежат на одной прямой. Укажи среднюю из них. Самостоятельно отметь M строго внутри отрезка AB и N на луче AB за точкой B. Концы отрезка в качестве M не подходят.'
    else:
        p=add(add(a,v,Q(1,3)),normal);q=add(add(a,v,Q(j+1,2)),normal,-1 if j%2 else 2)
        source.update(P=p,Q=q);opposite=j%2==1
        fields=point_fields('R','Твоя R в той же открытой полуплоскости, что P')+point_fields('S','Твоя S в противоположной открытой полуплоскости')
        fields+=[choice('sides','Расположение P и Q относительно AB',[('same','В одной полуплоскости'),('opposite','В разных полуплоскостях')]),choice('meets','Пересекает ли отрезок PQ прямую AB?',[('yes','Да'),('no','Нет')])]
        fields+=point_fields('T','Точка пересечения отрезка PQ и AB; иначе ∅')
        pq=sub(q,p);t=-evaluate(ab,p)/(ab[0]*pq[0]+ab[1]*pq[1])
        points={'R':add(p,v),'S':add(p,normal,-2),'T':add(p,pq,t) if opposite else (None,None)}
        answer.update(sides='opposite' if opposite else 'same',meets='yes' if opposite else 'no')
        prompt='Прямая AB делит плоскость на две открытые полуплоскости. Построй свою R в полуплоскости P и свою S в противоположной. Определи положение P и Q. Если отрезок PQ пересекает AB, построй T; иначе введи ∅ в обеих координатах T. Точка на самой AB не принадлежит открытой полуплоскости.'
    for name,p in points.items():answer.update({axis+name:'∅' if value is None else str(value) for axis,value in zip(('x','y'),p)})
    response={'kind':'incidence_construction','mode':mode,'source':{key:list(map(str,p)) for key,p in source.items()},'lines':lines,'fields':fields}
    prompt+=' Исходные точки: '+', '.join(name+'=('+(';'.join(map(str,p)))+')' for name,p in source.items())+'.'
    return {'ru':prompt,'en':prompt,'response':response,'answer':json.dumps(answer,ensure_ascii=False),
            'hints':['Прямая задаётся ax+by+c=0, где a и b не равны нулю одновременно. Подстановка координат проверяет принадлежность.',
                     'Для порядка проверь коллинеарность и положение между концами. Умножение всех коэффициентов прямой на одно ненулевое число её не меняет.'],
            'solution':['Используем только исходные координаты. Через две различные точки проходит ровно одна прямая; совпадение всех трёх коэффициентов с образцом не требуется.',
                        'У вектора AB=(dx;dy) нормаль (dy;−dx), поэтому уравнение dy(x−xA)−dx(y−yA)=0 включает и вертикальные случаи.',
                        'Для параллельной прямой сохраняем нормаль и подставляем заданную C. Общую точку ищем из двух уравнений; при совпадении прямых общих точек бесконечно много.',
                        'Точка A+t(B−A) лежит строго между A и B при 0<t<1 и на продолжении луча за B при t>1. Знаки ax+by+c у двух точек различаются ровно для разных открытых полуплоскостей.',
                        'Один из допустимых наборов точных координат и коэффициентов: '+describe(json.dumps(answer,ensure_ascii=False),response)+'. Другие точки, удовлетворяющие тем же условиям, также принимаются.']}


def construct_line(i,j):return make(i,j,'line')
def intersections(i,j):return make(i,j,'intersection')
def parallel(i,j):return make(i,j,'parallel')
def order(i,j):return make(i,j,'order')
def separation(i,j):return make(i,j,'separation')

BODY=material('Строй свои точки и прямые и проверяй принадлежность, порядок и параллельность по их точным координатам.',
 ('Точка задаёт положение, прямая продолжается в обе стороны без конца. Через две различные точки проходит ровно одна прямая. Условие a=b=0 не задаёт прямую.',
  'На каждой прямой есть хотя бы две различные точки; на плоскости есть точки вне неё. Две различные прямые имеют не больше одной общей точки; совпавшие прямые имеют бесконечно много общих точек.',
  'В уравнении ax+by+c=0 точка принадлежит прямой тогда и только тогда, когда её координаты дают нуль. Умножение всех коэффициентов на одно ненулевое число сохраняет прямую. У вертикальной прямой b=0, например x=3.',
  'Для трёх различных точек одной прямой ровно одна лежит между двумя другими. На отрезке AB: A+t(B−A), 0≤t≤1. Внутри отрезка неравенства строгие. На луче AB допускается любое t≥0; за B требуется t>1.',
  'Через точку вне данной прямой проходит ровно одна параллельная ей прямая. Её направление то же; для ax+by+c=0 сохраняем a,b и находим новый c по точке. Параллельность не ограничена наклонными прямыми.',
  'Прямая разделяет плоскость на две открытые полуплоскости. В каждой знак ax+by+c постоянен. У точек разных полуплоскостей знаки противоположны, и соединяющий их отрезок пересекает прямую. Точки самой прямой не входят ни в одну открытую полуплоскость.'),
 (('A=(2;−1), B=(2;4). Построй прямую и две точки относительно неё.','Уравнение x−2=0; допустимо и 3x−6=0.','Например, P=(2;0) принадлежит прямой, Q=(3;0) не принадлежит.','Знаменатель углового коэффициента был бы нулевым, но общее уравнение работает.'),
  ('Через C=(−1;3) построй параллель к 2x−y+5=0.','Сохраняем нормаль: новая прямая 2x−y+c=0.','Подставляем C: −2−3+c=0, значит c=5. Здесь C на исходной прямой, поэтому условие «внешняя» не выполнено.','Для внешней C=(−1;4) получаем c=6 и другую параллельную прямую. Всегда проверяй исходные предпосылки.'),
  ('A=(0;0), B=(4;0), C=(6;0). Укажи порядок и построй свои точки.','Между A и C лежит B.','Например M=(1;0) строго внутри AB, N=(5;0) на луче AB за B.','Любые другие координаты с теми же строгими отношениями также подходят.')),
 (('Считаю 0x+0y+0=0 прямой.','Это вся плоскость, у нормали должна быть ненулевая компонента.'),('Считаю совпавшие прямые различными параллельными.','У совпавших прямых все точки общие.'),('Ставлю M на конец отрезка.','Для строгого расположения между концами нужно 0<t<1.')),
 (('Как записать вертикальную прямую через (3;2)?','x−3=0.'),('Сколько общих точек у различных непараллельных прямых?','Одна.'),('Можно ли выбрать любой ненулевой масштаб коэффициентов?','Да, если все три умножены на один и тот же множитель.')))
TOPICS=[{'id':TOPIC_ID,'grade':7,'section':'Точки, прямые и порядок','title':'Свои точки, прямые и полуплоскости','description':BODY['intro'],'formula':'','lesson':BODY,'order':480,'sat':'','satReady':False,'prerequisites':['g7-course-axioms']}]
FAMILIES={TOPIC_ID:(construct_line,intersections,parallel,order,separation)}
LEVELS_BY_TOPIC={TOPIC_ID:('medium',)*5}
GOAL_EVIDENCE=[{'subject':'geometry','code':code,'topic':TOPIC_ID,'status':'F','evidence':'Собственные точные точки и коэффициенты прямой: принадлежность/непринадлежность, единственность линии через две различные точки, одно/ноль/бесконечно много пересечений, вертикальные и совпавшие прямые. Самостоятельные точки внутри отрезка и за концом луча, порядок трёх точек, обе открытые полуплоскости и пересечение отрезком. Параллель через внешнюю точку и её собственная вторая точка проверяются семантически, допускаются разные верные построения и масштабы уравнений.'} for code in ('7.1.1.1','7.1.1.2','7.1.2.1','7.1.2.2')]
