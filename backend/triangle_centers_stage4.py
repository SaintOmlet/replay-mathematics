"""Submitted digital constructions of triangle incircles/circumcircles."""
import json
from fractions import Fraction as Q

from . import exact_radicals as E
from . import triangle_constructions as C
from .curriculum_extensions import material
from .grading import AnswerError

TOPIC_ID='g7-submitted-triangle-circles';LEGACY_LESSONS={}
LOCATIONS={'inside':'Внутри треугольника','on_side':'На стороне треугольника','outside':'Снаружи треугольника','none':'Невырожденного треугольника нет'}
LABELS={'xO':'x центра O описанной окружности','yO':'y центра O описанной окружности','R':'Радиус описанной окружности R','xI':'x центра I вписанной окружности','yI':'y центра I вписанной окружности','r':'Радиус вписанной окружности r'}
def fields(mode):
    result=[{'key':'possible','kind':'choice','label':'Существует невырожденный треугольник и нужные окружности?','options':[{'value':'yes','label':'Да'},{'value':'no','label':'Нет'}]}]
    keys=('xO','yO','R','xI','yI','r') if mode=='both' else ('xO','yO','R') if mode=='circumcircle' else ('xI','yI','r')
    result += [{'key':key,'kind':'number','label':LABELS[key]+' точно; при невозможности ∅'} for key in keys]
    for center in ('O','I') if mode=='both' else ('O',) if mode=='circumcircle' else ('I',):result.append({'key':'location'+center,'kind':'choice','label':'Положение центра '+center,'options':[{'value':key,'label':value} for key,value in LOCATIONS.items()]})
    return result
def sub(a,b):return tuple(x-y for x,y in zip(a,b))
def dot(a,b):return a[0]*b[0]+a[1]*b[1]
def cross(a,b):return a[0]*b[1]-a[1]*b[0]
def norm2(a):return dot(a,a)
def distance2(a,b):return norm2(sub(a,b))
def source(response):
    if not isinstance(response,dict) or response.get('kind')!='triangle_centers' or response.get('mode') not in ('both','circumcircle','incircle'):raise AnswerError('Неизвестное построение окружностей треугольника.')
    mode=response['mode'];raw=response.get('source')
    if not isinstance(raw,dict) or set(raw)!=set('ABC') or response.get('fields')!=fields(mode):raise AnswerError('Нужны вершины A,B,C и полный набор полей построения.')
    points={}
    for name,row in raw.items():
        if not isinstance(row,list) or len(row)!=2 or any(not isinstance(value,str) or not value.strip() or len(value)>80 for value in row):raise AnswerError('Вершина задаётся двумя точными координатами.')
        value=tuple(E.parse(item) for item in row)
        if any(not -100<=item<=100 for item in value):raise AnswerError('Исходные координаты вне учебного диапазона.')
        points[name]=value
    return mode,points
def position(p,a,b,c):
    det=cross(sub(b,a),sub(c,a));u=cross(sub(b,p),sub(c,p))/det;v=cross(sub(c,p),sub(a,p))/det;w=1-u-v
    return 'outside' if min(u,v,w)<0 else 'on_side' if min(u,v,w)==0 else 'inside'
def calculate(response):
    mode,points=source(response);a,b,c=(points[name] for name in 'ABC');u,v=sub(b,a),sub(c,a);det=cross(u,v)
    result={field['key']:'no' if field['key']=='possible' else 'none' if field['key'].startswith('location') else None for field in fields(mode)}
    if det==0:return result
    result['possible']='yes'
    if mode in ('both','circumcircle'):
        d=(norm2(b)-norm2(a))/2;e=(norm2(c)-norm2(a))/2;o=((d*v[1]-u[1]*e)/det,(u[0]*e-d*v[0])/det);square=distance2(o,a)
        if not square.is_rational:raise AnswerError('Данный точный набор требует рациональный квадрат радиуса описанной окружности.')
        result.update(xO=o[0],yO=o[1],R=E.sqrt(square.as_fraction()),locationO=position(o,a,b,c))
    if mode in ('both','incircle'):
        squares=(distance2(b,c),distance2(c,a),distance2(a,b))
        if any(not value.is_rational for value in squares):raise AnswerError('Данный точный набор требует рациональные квадраты сторон.')
        sides=[E.sqrt(value.as_fraction()) for value in squares];P=sum(sides);center=tuple(sum(side*point[index] for side,point in zip(sides,(a,b,c)))/P for index in (0,1));area2=-det if det<0 else det
        result.update(xI=center[0],yI=center[1],r=area2/P,locationI=position(center,a,b,c))
    return result
def parse(raw,response):
    mode,_=source(response)
    if not isinstance(raw,str) or not raw.strip() or len(raw)>1024:raise AnswerError('Заполни параметры окружностей и положения центров; предел 1024 знака.')
    def unique(pairs):
        result=dict(pairs)
        if len(result)!=len(pairs):raise AnswerError('Поля построения не должны повторяться.')
        return result
    try:values=json.loads(raw,object_pairs_hook=unique)
    except (ValueError,RecursionError):raise AnswerError('Не удалось прочитать построение.') from None
    if not isinstance(values,dict) or set(values)!={field['key'] for field in fields(mode)}:raise AnswerError('Нужны ровно все параметры выбранных окружностей.')
    result={}
    for key,raw_value in values.items():
        if not isinstance(raw_value,str) or not raw_value.strip() or len(raw_value)>160:raise AnswerError('Заполни каждый параметр точным числом или выбором.')
        if key=='possible' or key.startswith('location'):
            if raw_value not in (('yes','no') if key=='possible' else LOCATIONS):raise AnswerError('Выбери предложенное положение/существование.')
            result[key]=raw_value
        else:
            number=None if raw_value.strip()=='∅' else E.parse(raw_value)
            if number is not None and not -1000000<=number<=1000000:raise AnswerError('Параметр построения вне учебного диапазона.')
            result[key]=number
    return result
def geometric_certificate(response,result):
    mode,points=source(response);a,b,c=(points[name] for name in 'ABC')
    if cross(sub(b,a),sub(c,a))==0:return result==calculate(response)
    if result['possible']!='yes':return False
    if mode in ('both','circumcircle'):
        if any(result[key] is None for key in ('xO','yO','R')) or result['R']<=0:return False
        o=(result['xO'],result['yO']);square=result['R']*result['R']
        if any(distance2(o,p)!=square for p in (a,b,c)) or result['locationO']!=position(o,a,b,c):return False
    if mode in ('both','incircle'):
        if any(result[key] is None for key in ('xI','yI','r')) or result['r']<=0:return False
        center=(result['xI'],result['yI']);square=result['r']*result['r']
        if position(center,a,b,c)!='inside' or result['locationI']!='inside':return False
        for p,q in ((a,b),(b,c),(c,a)):
            edge=sub(q,p);delta=sub(center,p);t=dot(delta,edge)/norm2(edge)
            if cross(edge,delta)**2!=square*norm2(edge) or not 0<t<1:return False
    return True
def matches(raw,response,target=None):return False if raw is None else geometric_certificate(response,parse(raw,response))
def describe(raw,response):
    if raw is None:return '—'
    try:
        values=parse(raw,response);parts=[]
        for key,value in values.items():
            if key=='possible':parts.append('Существует: '+{'yes':'да','no':'нет'}[value])
            elif key.startswith('location'):parts.append('Положение '+key[-1]+': '+LOCATIONS[value])
            else:parts.append(LABELS[key]+': '+('∅' if value is None else E.format(value)))
        return '; '.join(parts)
    except (AnswerError,TypeError,ValueError):return '—'
def make(i,j,mode):
    points=C.source(i,j)
    if (10*i+j)%29==0:points['C']=tuple((x+y)/2 for x,y in zip(points['A'],points['B']))
    raw={name:[E.format(value).replace(' ','') for value in p] for name,p in points.items()};response={'kind':'triangle_centers','mode':mode,'source':raw,'fields':fields(mode)};answer=calculate(response)
    task={'both':'Обе окружности: описанную с центром O и вписанную с центром I','circumcircle':'Описанную окружность с центром O','incircle':'Вписанную окружность с центром I'}[mode]
    prompt='Вершины треугольника заданы точно: '+', '.join(name+'('+ ';'.join(row)+')' for name,row in raw.items())+'. Построй '+task.lower()+'. Самостоятельно задай обе координаты каждого нужного центра и его радиус, затем отметь положение относительно треугольника. Цифровое построение сдаётся параметрами окружности: рисунок отображает только твой ввод. Все координаты и радиусы точные, sqrt разрешён. При коллинеарных вершинах выбери «нет», числовые поля ∅, положения «нет треугольника». Циркульно-линейная последовательность этим форматом не проверяется.'
    solution=['Невырожденность проверяем определителем (B−A)×(C−A)≠0. При нуле описанной/вписанной окружности невырожденного треугольника нет.','O — пересечение серединных перпендикуляров: |O−A|²=|O−B|²=|O−C|². Вычитание этих равенств даёт две линейные связи для xO,yO; R=|O−A|.','I — пересечение внутренних биссектрис. При a=|BC|,b=|CA|,c=|AB| имеем I=(aA+bB+cC)/(a+b+c), r=2S/(a+b+c). Положительные веса помещают I строго внутрь.','При остроугольном треугольнике O внутри, при прямоугольном — середина гипотенузы на стороне, при тупоугольном — снаружи. Сервер проверяет все три расстояния O до вершин; для I — расстояния до прямых сторон и попадание точек касания в отрезки.','Полное построение: '+json.dumps({key:'∅' if value is None else value if isinstance(value,str) else E.format(value) for key,value in answer.items()},ensure_ascii=False)+'.']
    return {'ru':prompt,'en':prompt,'response':response,'answer':json.dumps({key:'∅' if value is None else value if isinstance(value,str) else E.format(value) for key,value in answer.items()},ensure_ascii=False,separators=(',',':')),'hints':['Серединные перпендикуляры дают O, внутренние биссектрисы — I. Это разные геометрические места точек.','Равенство расстояний до трёх прямых само по себе допускает вневписанные окружности: для вписанной центр должен быть внутри, касания — на сторонах.'],'solution':solution}
def both(i,j):return make(i,j,'both')
def circumcircle(i,j):return make(i,j,'circumcircle')
def incircle(i,j):return make(i,j,'incircle')
BODY=material('Сдай окружности, которые построил сам: центр и положительный радиус определяют всю окружность. Рисунок не подставляет правильные параметры.',
 ('Описанная окружность проходит через все три вершины. Её центр O равноудалён от A,B,C и является пересечением серединных перпендикуляров к двум сторонам. Третий проходит через тот же O; радиус R=OA.',
  'Вписанная окружность касается всех трёх сторон именно как отрезков. Её центр I лежит на двух внутренних биссектрисах, равноудалён от прямых всех сторон и находится строго внутри. Радиус r — перпендикуляр от I к любой стороне.',
  'O не обязательно внутри: у остроугольного внутри, у прямоугольного в середине гипотенузы на стороне, у тупоугольного снаружи. I всегда строго внутри невырожденного треугольника. В равностороннем треугольнике O=I, но R=2r: совпадение центров не означает совпадение окружностей.',
  'Для цифрового построения здесь используются точные координаты. Из |O−A|²=|O−B|² после сокращения квадратов xO²,yO² получается 2(B−A)·O=|B|²−|A|²; вторая сторона даёт второе линейное уравнение. Это алгебраическая запись геометрических серединных перпендикуляров.',
  'Для независимого восстановления I обозначим a=BC,b=CA,c=AB. По внутренним биссектрисам I=(aA+bB+cC)/(a+b+c); S=pr даёт r=2S/(a+b+c). Координатные формулы — дополнительный способ записи цифровой модели, геометрическое определение центра остаётся пересечением соответствующих линий.',
  'Проверка касается всего построения: положительность радиуса, три равных расстояния до вершин для O; строго внутреннее положение и одинаковые расстояния до прямых сторон для I, а также положения перпендикулярных проекций на отрезках. Вневписанная окружность такую проверку не проходит.',
  'Совпадающие или коллинеарные вершины не задают невырожденный треугольник. При ошибочном вводе центр/радиус не исправляются автоматически. Этот модуль проверяет цифровое параметрическое построение окружностей, а не действия циркулем и линейкой.'),
 (('A(0;0),B(4;0),C(0;3): построй O и I.','Середина гипотенузы BC даёт O(2;3/2), R=5/2; O лежит на стороне BC.','a=5,b=3,c=4, поэтому I=(5A+3B+4C)/12=(1;1), r=1.','I внутри, расстояния до AB и AC равны1; до BC также1. Окружности не совпадают.'),
  ('A(−2;0),B(2;0),C(0;1): где центры?','По симметрии xO=xI=0. Из 4+yO²=(1−yO)² получаем yO=−3/2, R=5/2.','Треугольник тупоугольный, O снаружи. S=2, P=4+2sqrt(5); r=4/P=sqrt(5)−2, I(0;sqrt(5)−2).','I внутри, хотя O снаружи; одинаковое положение обоих центров не является правилом.'),
  ('Равносторонний A(−2;0),B(2;0),C(0;2sqrt(3)).','По симметрии O=I=(0;2sqrt(3)/3).','r=2sqrt(3)/3,R=4sqrt(3)/3. Оба центра внутри.','Одна и та же точка служит двум центрам, но окружности различны, поскольку радиусы различны.'),
  ('A(0;0),B(4;0),C(2;0).','Все три вершины на одной прямой; площадь0.','Нельзя построить невырожденный треугольник и нужные окружности.','Выбираем «нет», радиусы и координаты∅, оба положения — «нет треугольника».')),
 (('Для тупоугольного ищу O внутри.','Серединные перпендикуляры пересекутся вне треугольника.'),('Считаю любой равноудалённый от прямых центр вписанным.','Есть вневписанные центры снаружи; нужны внутренность и касания на отрезках.'),('Ввожу только центр.','Вся окружность задаётся ещё и положительным радиусом.')),
 (('Какие линии задают O?','Серединные перпендикуляры сторон.'),('Какие линии задают I?','Внутренние биссектрисы углов.'),('Может ли I оказаться снаружи невырожденного треугольника?','Нет.')))
TOPICS=[{'id':TOPIC_ID,'grade':7,'section':'Центры и окружности треугольника','title':'Построй вписанную и описанную окружности','description':BODY['intro'],'formula':r'$OA=OB=OC=R,\quad d(I,AB)=d(I,BC)=d(I,CA)=r$','lesson':BODY,'order':440,'sat':'','satReady':False,'prerequisites':['g7-triangle-special-line-constructions']}]
FAMILIES={TOPIC_ID:(both,circumcircle,incircle)}
LEVELS_BY_TOPIC={TOPIC_ID:('hard',)*3}
GOAL_EVIDENCE=[{'subject':'geometry','code':code,'topic':TOPIC_ID,'status':'F','evidence':'Сдаётся полная цифровая конструкция двух окружностей через собственные точные центры/радиусы с отображением только своего ввода. Проверяются все три расстояния до вершин или прямых сторон, внутренность I, касания на отрезках, невырожденность и положения O/I для острых/прямых/тупых, равнобедренных и равносторонних треугольников. Циркульно-линейная последовательность не заявлена.'} for code in ('7.1.2.14','7.1.2.15')]
