"""Whole figures with certified rounding for arbitrary integer-angle rotations.

All grading arithmetic is rational interval arithmetic. Machin's formula uses
alternating-series remainders; sin/cos use a Taylor next-term bound plus the
argument interval's radius (both functions are 1-Lipschitz). Uncertain rounding
is an explicit error, never an approximate comparison or floating-point key.
"""
from dataclasses import dataclass
from fractions import Fraction as Q
from functools import lru_cache
import json

from .curriculum_extensions import material
from .function_answers import _decode,_fields
from .grading import AnswerError,parse_number

TOPIC_ID='g9-certified-whole-figure-motions';LEGACY_LESSONS={};NAMES='ABCD'
BITS=256;DENOMINATOR=1<<BITS;TAYLOR_TERMS=48;ATAN_TERMS=80


def fail(message='Не удалось точно проверить преобразование всей фигуры.'):
    raise AnswerError(message)


@dataclass(frozen=True)
class Interval:
    lo:Q
    hi:Q

    def __post_init__(self):
        object.__setattr__(self,'lo',Q(self.lo));object.__setattr__(self,'hi',Q(self.hi))
        if self.lo>self.hi:fail('Неверный порядок границ точной оценки.')
        if any(max(x.numerator.bit_length(),x.denominator.bit_length())>4096 for x in (self.lo,self.hi)):
            fail('Точная оценка слишком сложна.')
    def __add__(self,other):
        other=interval(other);return Interval(self.lo+other.lo,self.hi+other.hi)
    __radd__=__add__
    def __neg__(self):return Interval(-self.hi,-self.lo)
    def __sub__(self,other):return self+-interval(other)
    def __rsub__(self,other):return interval(other)+-self
    def __mul__(self,other):
        other=interval(other);values=[a*b for a in (self.lo,self.hi) for b in (other.lo,other.hi)]
        return Interval(min(values),max(values))
    __rmul__=__mul__
    def __truediv__(self,other):
        if isinstance(other,Interval):fail('Здесь делитель должен быть точной рациональной константой.')
        divisor=Q(other)
        if not divisor:fail('Делить на ноль нельзя.')
        return self*(1/divisor)


def interval(value):return value if isinstance(value,Interval) else Interval(Q(value),Q(value))
def outward(value):
    value=interval(value);lo=(value.lo*DENOMINATOR).__floor__();hi=-( -value.hi*DENOMINATOR).__floor__()
    return Interval(Q(lo,DENOMINATOR),Q(hi,DENOMINATOR))


def atan_unit(denominator,terms=ATAN_TERMS):
    """Rigorous positive atan(1/d) enclosure from an alternating sum."""
    if type(denominator)!=int or denominator<2 or type(terms)!=int or not 1<=terms<=256:fail('Неверные параметры ряда arctan.')
    z=Q(1,denominator);square=z*z;term=z;total=Q(0)
    for n in range(terms):
        total+=(1 if n%2==0 else -1)*term/(2*n+1);term*=square
    remainder=term/(2*terms+1)
    return Interval(total,total+remainder) if terms%2==0 else Interval(total-remainder,total)


@lru_cache(maxsize=1)
def pi_bounds():
    # pi=16 atan(1/5)-4 atan(1/239). Each remainder has its exact sign.
    return outward(16*atan_unit(5)-4*atan_unit(239))


def sin_cos_degrees(degrees):
    if type(degrees)!=int or abs(degrees)>36000:fail('Угол должен быть целым числом градусов по модулю не больше 36000.')
    return _sin_cos_degrees(degrees%360)


@lru_cache(maxsize=360)
def _sin_cos_degrees(degrees):
    quarter=(degrees+45)//90;residual=degrees-90*quarter
    if not residual:
        cosine,sine=((1,0),(0,1),(-1,0),(0,-1))[quarter%4]
        return interval(sine),interval(cosine)
    angle=pi_bounds()*Q(residual,180);mid=(angle.lo+angle.hi)/2;radius=(angle.hi-angle.lo)/2
    if abs(mid)>=1:fail('Не удалось привести угол к безопасному диапазону ряда.')
    square=outward(interval(mid)*mid);sterm=interval(mid);cterm=interval(1);sine=sterm;cosine=cterm
    for n in range(1,TAYLOR_TERMS):
        sterm=outward(-sterm*square/((2*n)*(2*n+1)))
        cterm=outward(-cterm*square/((2*n-1)*(2*n)))
        sine=outward(sine+sterm);cosine=outward(cosine+cterm)
    n=TAYLOR_TERMS
    snext=sterm*square/((2*n)*(2*n+1));cnext=cterm*square/((2*n-1)*(2*n))
    sr=max(abs(snext.lo),abs(snext.hi))+radius;cr=max(abs(cnext.lo),abs(cnext.hi))+radius
    sine=Interval(sine.lo-sr,sine.hi+sr);cosine=Interval(cosine.lo-cr,cosine.hi+cr)
    # Compose the exact quarter turn with the certified residual angle.
    for _ in range(quarter%4):cosine,sine=-sine,cosine
    return sine,cosine


def rounded_rational(value,places=3):
    """Round an exact rational half away from zero."""
    if type(places)!=int or not 0<=places<=6:fail('Неверная точность округления.')
    value=Q(value);scale=10**places
    if value<0:return -rounded_rational(-value,places)
    return Q((value*scale+Q(1,2)).__floor__(),scale)


def certified_round(value):
    value=interval(value);lo,hi=rounded_rational(value.lo),rounded_rational(value.hi)
    if lo!=hi:fail('Точная оценка пересекает границу округления до 0.001. Для этого случая нельзя однозначно подтвердить ответ при установленном пределе вычислений.')
    return lo


def rational(raw):
    if not isinstance(raw,str) or len(raw)>80:fail('Исходные параметры задаются короткими рациональными числами.')
    value=parse_number(raw)
    if value is None or abs(value)>10000 or max(value.numerator.bit_length(),value.denominator.bit_length())>48:
        fail('Исходный рациональный параметр выходит за установленный предел.')
    return value


def pair(raw):
    if not isinstance(raw,list) or len(raw)!=2:fail('Для точки или вектора нужны обе координаты.')
    return tuple(map(rational,raw))


def parameters(response):
    if not isinstance(response,dict) or response.get('kind')!='figure_motion':fail('Неизвестный формат преобразования фигуры.')
    original=response.get('source');steps=response.get('motionSteps')
    if not isinstance(original,dict) or set(original)!=set(NAMES):fail('Нужны исходные вершины A,B,C,D.')
    points=tuple(pair(original[name]) for name in NAMES)
    turns=[]
    for n in range(4):
        a,b,c=points[n],points[(n+1)%4],points[(n+2)%4]
        turns.append((b[0]-a[0])*(c[1]-b[1])-(b[1]-a[1])*(c[0]-b[0]))
    if not all(v>0 for v in turns) and not all(v<0 for v in turns):fail('Исходные четыре вершины должны задавать невырожденный выпуклый четырёхугольник в порядке обхода.')
    if not isinstance(steps,list) or not 1<=len(steps)<=6:fail('Нужно от 1 до 6 последовательных преобразований.')
    parsed=[]
    for step in steps:
        if not isinstance(step,dict):fail('Неизвестная запись преобразования.')
        kind=step.get('type')
        if kind=='rotate':
            if set(step)!={'type','center','degrees'}:fail('У поворота укажи центр и целый угол.')
            sine,cosine=sin_cos_degrees(step['degrees']);parsed.append((kind,pair(step['center']),sine,cosine))
        elif kind=='reflect':
            axis=step.get('axis')
            if set(step)!={'type','axis'} or not isinstance(axis,list) or len(axis)!=3:fail('Ось отражения задаётся тремя коэффициентами ax+by+c=0.')
            a,b,c=map(rational,axis)
            if not a and not b:fail('Уравнение оси не задаёт прямую.')
            parsed.append((kind,a,b,c))
        elif kind=='translate':
            if set(step)!={'type','vector'}:fail('У переноса укажи вектор.')
            parsed.append((kind,pair(step['vector'])))
        elif kind=='homothety':
            if set(step)!={'type','center','factor'}:fail('У гомотетии укажи центр и коэффициент.')
            parsed.append((kind,pair(step['center']),rational(step['factor'])))
        else:fail('Поддерживаются поворот, отражение, перенос и гомотетия.')
    return points,tuple(parsed)


def transform_point(point,step):
    x,y=point;kind=step[0]
    if kind=='rotate':
        (h,k),sine,cosine=step[1:];u,v=x-h,y-k
        return h+cosine*u-sine*v,k+sine*u+cosine*v
    if kind=='reflect':
        a,b,c=step[1:];twice_distance=2*(a*x+b*y+c)/(a*a+b*b)
        return x-a*twice_distance,y-b*twice_distance
    if kind=='translate':return x+step[1][0],y+step[1][1]
    (h,k),factor=step[1:];return h+factor*(x-h),k+factor*(y-k)


def certified_images(response):
    points,steps=parameters(response);image=tuple(tuple(map(interval,p)) for p in points);orientation=1;area=Q(1)
    for step in steps:
        image=tuple(transform_point(p,step) for p in image)
        if any(abs(endpoint)>1000000 for p in image for coordinate in p for endpoint in (coordinate.lo,coordinate.hi)):
            fail('Образ вышел за предел координат 1000000.')
        if step[0]=='reflect':orientation=-orientation
        if step[0]=='homothety':area*=step[2]*step[2]
    if len(str(area))>120:fail('Точный множитель площади слишком сложен для установленного формата ответа.')
    return image,'collapsed' if not area else 'same' if orientation>0 else 'reversed',area


def calculate(response):
    image,orientation,area=certified_images(response);result={'orientation':orientation,'areaFactor':area}
    for name,p in zip(NAMES,image):
        result.update({axis+name:certified_round(value) for axis,value in zip(('x','y'),p)})
    return result


def parse(raw,response):
    text=_decode(raw,_fields(response));result={}
    for field in response['fields']:
        key=field['key'];value=text[key].strip()
        if field['kind']=='choice':
            if value not in {o['value'] for o in field['options']}:fail('Выбери указанный вариант изменения обхода.')
            result[key]=value
        else:
            number=parse_number(value)
            limit=10**48 if key=='areaFactor' else 1000000
            if number is None or abs(number)>limit:fail('Введи число или дробь в пределах установленного диапазона.')
            result[key]=number
    return result


def matches(raw,response,target=None):
    if raw is None:return False
    actual=parse(raw,response);expected=calculate(response)
    if set(actual)!=set(expected):fail('Нужно ввести все 8 координат, обход и множитель площади.')
    return actual==expected


def fixed(value):
    integer=int(Q(value)*1000);sign='−' if integer<0 else '';integer=abs(integer)
    return sign+str(integer//1000)+'.'+str(integer%1000).zfill(3)


def describe(raw,response):
    try:
        values=parse(raw,response);parts=[]
        for field in response['fields']:
            key=field['key'];value=values[key]
            text=next(o['label'] for o in field['options'] if o['value']==value) if field['kind']=='choice' else str(value) if key=='areaFactor' else str(value)
            parts.append(field['label']+': '+text)
        return '; '.join(parts)
    except (AnswerError,ValueError,KeyError,TypeError):return '—'


def source(i,j):
    x,y,w,h=i-4,j-4,i%3+2,j%3+2
    return [(x,y),(x+w,y),(x+w+1,y+h),(x-1,y+h+1)]


def rotation(center,degrees):return {'type':'rotate','center':list(map(str,center)),'degrees':degrees}
def translation(vector):return {'type':'translate','vector':list(map(str,vector))}
def reflection(axis):return {'type':'reflect','axis':list(map(str,axis))}
def homothety(center,factor):return {'type':'homothety','center':list(map(str,center)),'factor':str(factor)}


def describe_step(step):
    if step['type']=='rotate':return 'поворот вокруг ('+';'.join(step['center'])+') на '+str(step['degrees'])+'° (положительный угол — против часовой стрелки)'
    if step['type']=='translate':return 'перенос на вектор ('+';'.join(step['vector'])+')'
    if step['type']=='reflect':return 'отражение относительно прямой ('+step['axis'][0]+')x+('+step['axis'][1]+')y+('+step['axis'][2]+')=0'
    return 'гомотетия центра ('+';'.join(step['center'])+') с коэффициентом k='+step['factor']


def task(i,j,steps):
    original=source(i,j);fields=[];vertices=[]
    for name in NAMES:
        for axis in ('x','y'):fields.append({'key':axis+name,'kind':'number','label':axis+'-координата '+name+'′ до 0.001'})
        vertices.append({'x':'x'+name,'y':'y'+name,'label':name+'′'})
    fields.extend([{'key':'orientation','kind':'choice','label':'Как изменился обход относительно исходной фигуры?','options':[{'value':'same','label':'Ориентация сохранена'},{'value':'reversed','label':'Ориентация обращена'},{'value':'collapsed','label':'Все вершины совпали, обход выродился'}]},
                   {'key':'areaFactor','kind':'number','label':'Отношение площадей образа и исходной фигуры — точное число или дробь'}])
    given={'mode':'segments','segments':[{'from':list(original[n]),'to':list(original[(n+1)%4]),'leftClosed':True,'rightClosed':True} for n in range(4)],'showTable':False}
    response={'kind':'figure_motion','source':{name:list(map(str,p)) for name,p in zip(NAMES,original)},'motionSteps':steps,'fields':fields,'given':given,'sameScale':True,'figurePreview':{'vertices':vertices,'closed':True}}
    result=calculate(response);answer=json.dumps({k:str(v) for k,v in result.items()},ensure_ascii=False)
    description=', '.join(name+'('+str(x)+';'+str(y)+')' for name,(x,y) in zip(NAMES,original))
    return {'ru':'Дан четырёхугольник '+description+'. Выполни ПО ПОРЯДКУ: '+ '; затем '.join(describe_step(step) for step in steps)+'. Введи ВСЕ восемь координат A′,B′,C′,D′ с соответствием вершин. Округляй только окончательный образ до 0.001; точные середины между соседними тысячными округляются от нуля. Множитель площади введи точно, без округления. Предпросмотр строится только по твоим координатам; малое расхождение длин после округления допустимо. При k=0 все вершины совпадают: это вырожденное преобразование, а не движение.',
            'en':'Whole-figure composition: '+description,'response':response,'answer':answer,
            'hints':['Для поворота сначала вычти центр, примени матрицу cos/sin, затем верни центр. Положительный угол идёт против часовой стрелки.',
                     'Следующее действие применяется к точкам уже полученного образа. Не округляй промежуточные координаты.',
                     'Отражение меняет обход; ненулевая гомотетия на плоскости сохраняет его даже при k<0. Площадь умножается на k²; при k=0 образ вырожден.'],
            'solution':['Порядок преобразований: '+'; затем '.join(describe_step(step) for step in steps)+'.',
                        'Каждую формулу применяем ко всем четырём вершинам. Координаты окончательного образа, округлённые до 0.001: '+', '.join(name+'′('+fixed(result['x'+name])+';'+fixed(result['y'+name])+')' for name in NAMES)+'.',
                        'Отношение площадей = '+str(result['areaFactor'])+'; изменение обхода: '+result['orientation']+'. Множитель площади вычислен по преобразованиям, а не по округлённому рисунку.']}


def arbitrary_rotation(i,j):return task(i,j,[rotation((i-2,j+1),1+(37*(10*i+j))%359)])
def two_centers(i,j):
    n=10*i+j
    return task(i,j,[rotation((i-3,j-2),1+(7*n)%179),rotation((i+1,j+3),-(11+(13*n)%179))])
def rotation_reflection(i,j):
    a,b=((1,2),(2,-3),(-3,1),(1,0),(0,1),(3,2))[(i+j)%6]
    return task(i,j,[rotation((i-5,j-3),17+(19*(10*i+j))%323),reflection((a,b,j-i+1))])
def translation_rotation(i,j):return task(i,j,[translation((j-5,i+2)),rotation((i+1,2-j),-(7+(23*(10*i+j))%349))])
def translation_only(i,j):return task(i,j,[translation((j-5,i-4))])
def homothety_rotation(i,j):
    factor=(Q(-2),Q(-3,2),Q(-1),Q(-1,2),Q(0),Q(1,2),Q(1),Q(3,2),Q(2),Q(3))[j]
    return task(i,j,[homothety((i-4,j-3),factor),rotation((2-i,j-2),7+(31*(10*i+j))%349)])
def full_composition(i,j):
    factor=(Q(-2),Q(-3,2),Q(-1),Q(-1,2),Q(0),Q(1,2),Q(1),Q(3,2),Q(2),Q(3))[j]
    return task(i,j,[homothety((i-3,j-4),factor),translation((j+1,2-i)),reflection((2,-3,i-j)),rotation((1-i,j-2),11+(17*(10*i+j))%337)])


BODY=material('Построй все вершины образа при произвольном целочисленном повороте и композициях.',
 ('Поворот на θ вокруг O(h,k): x′=h+(x−h)cosθ−(y−k)sinθ, y′=k+(x−h)sinθ+(y−k)cosθ. Угол задан в градусах; положительное направление против часовой стрелки. Формула работает и для углов, не кратных 90°.',
  'Прямая ax+by+c=0, a²+b²>0: d=(ax+by+c)/(a²+b²), отражение (x−2ad,y−2bd). Коэффициенты одной и той же оси можно умножить на ненулевое число. Точки оси остаются неподвижны.',
  'Композиция выполняется в указанном порядке: вычесть центр первого поворота, повернуть, вернуть центр; затем использовать новые координаты во втором действии. Повороты разных центров и отражение обычно нельзя переставлять.',
  'Перенос прибавляет один вектор ко всем вершинам. Гомотетия P′=O+k(P−O) умножает длины на |k| и площади на k². Ненулевая гомотетия сохраняет ориентацию на плоскости даже при k<0; отражение обращает её.',
  'При k=0 все точки переходят в центр, и последующие преобразования переносят эту одну точку. Площадь равна нулю, обход вырожден. Это не движение и не невырожденное подобие.',
  'Все восемь координат вводятся отдельно. Округляй только конечный результат до 0.001, точную половину шага от нуля. Предпросмотр приближён; точный множитель площади определяется коэффициентами преобразований, а не округлёнными вершинами.',
  'Система использует ограниченные рациональные интервальные оценки sin/cos с доказанными остатками рядов. Округление подтверждается только если вся оценка лежит в одной ячейке округления. Если точности недостаточно, выдаётся явная ошибка вместо приблизительного эталона.'),
 (('Поверни P(2;0) вокруг начала на 30°.','x′=2cos30°=sqrt(3), y′=2sin30°=1.','Получаем P′(1.732;1.000) до 0.001.','Обход сохраняется, площадь фигуры при таком повороте не меняется.'),
  ('Отрази P(3;1) относительно 2x−y−1=0.','d=(6−1−1)/5=4/5.','x′=3−4·4/5=−1/5, y′=1+2·4/5=13/5.','P′(−0.200;2.600). Отражение меняет обход всей невырожденной фигуры.'),
  ('Гомотетия k=−3/2, затем отражение.','Первое действие сохраняет ориентацию и умножает площадь на 9/4.','Отражение обращает ориентацию, площадь сохраняет.','Итог: обход обращён, S′/S=9/4. При k=0 вместо этого получилась бы одна точка.'),
  ('Почему округление нельзя делать после каждого шага?','Ошибка первого округления поворачивается и может усиливаться масштабом следующей гомотетии.','Сначала получаем точный составной образ, затем округляем окончательные координаты.','Даже совпадение трёх вершин не проверяет четвёртую: сдаётся полный образ.')),
 (('Меняю порядок центров поворота.','Второй поворот действует уже на первый образ.'),('У k<0 отрицательная площадь или обратный обход.','На плоскости определитель k² положителен; площадь умножается на k².'),('При k=0 считаю обход сохранённым.','Обход выродился, потому что все вершины совпали.'),('Сдаю точность 0.01 вместо 0.001.','Нужна третья цифра после запятой или равная ей точная дробь.')),
 (('Поворот на −37° в какую сторону?','По часовой стрелке.'),('Два отражения меняют ориентацию?','Вместе сохраняют.'),('Множитель площадей двух гомотетий?','k₁²k₂², включая ноль при одном нулевом коэффициенте.')))
TOPICS=[{'id':TOPIC_ID,'grade':9,'section':'Произвольные повороты и композиции','title':'Вся фигура: повороты, оси и композиции','description':BODY['intro'],'formula':'','lesson':BODY,'order':365,'sat':'','satReady':False,'prerequisites':['g9-whole-figure-transformations']}]
FAMILIES={TOPIC_ID:(arbitrary_rotation,two_centers,rotation_reflection,translation_rotation,translation_only,homothety_rotation,full_composition)}
LEVELS_BY_TOPIC={TOPIC_ID:('hard','hard','hard','hard','medium','hard','hard')}
GOAL_EVIDENCE=[{'subject':'geometry','code':'9.1.4.9','topic':TOPIC_ID,'status':'F','evidence':'Все 8 координат образа самостоятельно вводятся при произвольных в генераторной сетке целочисленных углах поворота, разных центрах и композициях с произвольными рациональными осями отражения, переносами и гомотетиями обоих знаков/нулевого коэффициента. Конечное округление до 0.001 сертифицируется рациональными интервалами, проверяются обход и точный множитель площади. Предпросмотр соединяет только собственные вершины; цифровой результат не заявляет последовательность циркульно-линейного построения.'}]
