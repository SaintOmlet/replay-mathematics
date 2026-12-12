"""Exact ray/angle layoff and full isometric triangle copies."""
from decimal import Decimal, ROUND_HALF_UP
from fractions import Fraction as Q
import json
import math

from . import exact_radicals as E
from .curriculum_extensions import material
from .function_answers import _decode, _fields
from .grading import AnswerError

TOPIC_ID='g7-authored-layoff-and-isometries';LEGACY_LESSONS={}

def add(a,b):return tuple(x+y for x,y in zip(a,b))
def sub(a,b):return tuple(x-y for x,y in zip(a,b))
def mul(k,a):return tuple(k*x for x in a)
def dot(a,b):return sum(x*y for x,y in zip(a,b))
def cross(a,b):return a[0]*b[1]-a[1]*b[0]
def perpendicular(v):return -v[1],v[0]
def norm2(v):return dot(v,v)
def number(key,label):return {'key':key,'kind':'number','label':label}
def choice(key,label,options):return {'key':key,'kind':'choice','label':label,'options':[{'value':v,'label':t} for v,t in options]}
def coords(name,label):return [number(axis+name,label+': '+axis) for axis in ('x','y')]
def text(value):return E.format(E.rational(value) if isinstance(value,(int,Q)) else value).replace(' ','')
def rounded_angle(u,v):
    degrees=math.degrees(math.atan2(abs(float(cross(u,v))),float(dot(u,v))))
    return Q(Decimal(str(degrees)).quantize(Decimal('.01'),rounding=ROUND_HALF_UP))


def parse(raw,response):
    values=_decode(raw,_fields(response));result={}
    for field in response['fields']:
        key=field['key'];value=values[key].strip()
        if field['kind']=='choice':
            if value not in {o['value'] for o in field['options']}:raise AnswerError('Выбери предложенный вариант.')
            result[key]=value
        else:
            item=E.parse(value)
            if not -10000<=item<=10000:raise AnswerError('Координаты и значения должны быть по модулю не больше 10000.')
            result[key]=item
    return result


def matches(raw,response,target=None):
    if raw is None:return False
    values=parse(raw,response);source={key:tuple(map(E.parse,p)) for key,p in response['source'].items()}
    a,b=source['A'],source['B'];v=sub(b,a);p=(values['xP'],values['yP']);ap=sub(p,a);mode=response['mode']
    if mode in ('length','measure_lengths'):
        length=E.parse(response['given']['length'])
        if not (length>0 and cross(v,ap)==0 and dot(v,ap)>0 and norm2(ap)==length*length):return False
        if mode=='length':return values['length']==length
        c=source['C']
        return (values['AB']>0 and values['AC']>0 and values['CB']>0
                and values['AB']**2==norm2(v) and values['AC']**2==norm2(sub(c,a))
                and values['CB']**2==norm2(sub(b,c)) and values['AB']==values['AC']+values['CB'])
    if mode in ('angle','measure_angles'):
        u,w=sub(source['U'],source['V']),sub(source['W'],source['V']);side=response['given']['side']
        if not norm2(ap) or side*cross(v,ap)<=0:return False
        source_dot=dot(u,w);own_dot=dot(v,ap)
        # Squared cosine plus its sign determines exactly one angle in (0,180).
        if ((source_dot>0)!=(own_dot>0) or (source_dot<0)!=(own_dot<0)
                or own_dot**2*norm2(u)*norm2(w)!=source_dot**2*norm2(v)*norm2(ap)):return False
        if values['angle']!=rounded_angle(tuple(x.as_fraction() for x in u),tuple(x.as_fraction() for x in w)):return False
        if mode=='measure_angles':
            z=sub(source['Z'],source['V']);first=rounded_angle(tuple(x.as_fraction() for x in u),tuple(x.as_fraction() for x in z));second=rounded_angle(tuple(x.as_fraction() for x in z),tuple(x.as_fraction() for x in w))
            return values['first']==first and values['second']==second and values['additivity']=='sum'
        return True
    if mode in ('copy','isometry'):
        u,v0,w=source['U'],source['V'],source['W'];side=response['given']['side']
        if side*cross(v,ap)<=0 or norm2(ap)!=norm2(sub(w,u)) or norm2(sub(p,b))!=norm2(sub(w,v0)):return False
        if mode=='copy':return values['orientation']==('same' if cross(sub(v0,u),sub(w,u))*cross(v,ap)>0 else 'reversed')
        m11,m12,m21,m22,tx,ty=(values[k] for k in ('m11','m12','m21','m22','tx','ty'))
        if m11*m11+m21*m21!=1 or m12*m12+m22*m22!=1 or m11*m12+m21*m22!=0:return False
        for before,after in ((u,a),(v0,b),(w,p)):
            if (m11*before[0]+m12*before[1]+tx,m21*before[0]+m22*before[1]+ty)!=after:return False
        return values['orientation']==('same' if m11*m22-m12*m21==1 else 'reversed')
    raise AnswerError('Неизвестный вид откладывания.')


def describe(raw,response):
    try:
        values=parse(raw,response);parts=[]
        for field in response['fields']:
            key=field['key'];v=values[key]
            if field['kind']=='choice':value=next(o['label'] for o in field['options'] if o['value']==v)
            elif key in ('angle','first','second'):
                q=v.as_fraction();value=format(Decimal(q.numerator)/Decimal(q.denominator),'.2f')+'°'
            else:value=text(v)
            parts.append(field['label']+': '+value)
        return '; '.join(parts)
    except (AnswerError,ValueError,TypeError,KeyError):return '—'


def make(i,j,mode):
    a=(Q(i-4),Q(j-4));v=tuple(map(Q,((1,0),(0,1),(1,2),(2,-1),(-2,3))[(i+j)%5]));b=add(a,v)
    source={'A':a,'B':b};given={};fields=coords('P','Твоя точка P');answer={};paths=[{'from':'A','to':'B','kind':'ray'}];ownPaths=[{'from':'A','to':'P','kind':'segment'}]
    if mode in ('length','measure_lengths'):
        length=Q(i+j+2,j%3+1);given['length']=str(length)
        p=add(tuple(map(E.rational,a)),mul(E.rational(length)/E.sqrt(norm2(v)),tuple(map(E.rational,v))))
        if mode=='length':
            fields.append(number('length','Длина отложенного AP точно'));answer['length']=length
            prompt=f'На луче AB от его начала A отложи AP={length}. Самостоятельно задай P обеими точными координатами и введи длину AP. Корни записывай через sqrt; точка позади A не подходит.'
        else:
            c=add(a,mul(Q(j+1,12),v));source['C']=c;given['length']=text(E.sqrt(norm2(sub(c,a))));p=add(tuple(map(E.rational,a)),tuple(map(E.rational,sub(c,a))))
            # The copied segment starts at A on AB; the learner still chooses P.
            fields += [number(key,'Измеренная длина '+key+' точно') for key in ('AB','AC','CB')]
            answer.update(AB=E.sqrt(norm2(v)),AC=E.sqrt(norm2(sub(c,a))),CB=E.sqrt(norm2(sub(b,c))))
            prompt='Точка C строго между A и B. Измерь AB, AC и CB по координатам точно, проверь сложение длин и отложи от начала луча A длину AC, задав свою P. Длины положительны; отрезок не включает отрицательную длину.'
    elif mode in ('angle','measure_angles'):
        origin=(Q(8+i),Q(-7+j));u=(Q(2),Q(0));w=(Q((i%5)-2),Q(j+1));z=add(mul(Q(1,2),u),mul(Q(1,2),w))
        source.update(U=add(origin,u),V=origin,W=add(origin,w));side=1 if i%2 else -1;given['side']=side
        cos_num=dot(u,w);sin_num=abs(cross(u,w));den=E.sqrt(norm2(u)*norm2(w))
        rotation=add(mul(E.rational(cos_num)/den,tuple(map(E.rational,v))),mul(E.rational(side*sin_num)/den,tuple(map(E.rational,perpendicular(v)))))
        p=add(tuple(map(E.rational,a)),rotation);fields.append(number('angle','Мера угла UVW в градусах до 0.01°'));answer['angle']=rounded_angle(u,w)
        paths += [{'from':'V','to':'U','kind':'ray'},{'from':'V','to':'W','kind':'ray'}];ownPaths=[{'from':'A','to':'P','kind':'ray'}]
        prompt='От исходного луча AB отложи угол, равный ∠UVW, в '+('левой' if side>0 else 'правой')+' открытой полуплоскости относительно направленного AB. Задай любую P на новом луче и введи меру исходного угла до 0.01°. Само равенство углов проверяется точно по направлениям, округляется только запись меры.'
        if mode=='measure_angles':
            source['Z']=add(origin,z);paths.append({'from':'V','to':'Z','kind':'ray'})
            fields += [number('first','Мера угла UVZ до 0.01°'),number('second','Мера угла ZVW до 0.01°'),choice('additivity','Как связаны точные меры?',[('sum','UVW = UVZ + ZVW'),('difference','UVW = UVZ − ZVW')])]
            answer.update(first=rounded_angle(u,z),second=rounded_angle(z,w),additivity='sum')
            prompt+=' Луч VZ лежит внутри UVW: измерь обе части и укажи связь точных мер. После раздельного округления сумма может отличаться на 0.01°.'
    else:
        u=(Q(9+i),Q(-8+j));co,si=((Q(1),Q(0)),(Q(0),Q(1)),(Q(3,5),Q(4,5)),(Q(-5,13),Q(12,13)))[(i+j)%4]
        q=(co*v[0]-si*v[1],si*v[0]+co*v[1]);v0=add(u,q);t=Q(i+1,3);height=Q(j+1,4);w=add(add(u,mul(t,q)),mul(height,perpendicular(q)))
        source.update(U=u,V=v0,W=w);side=1 if j%2 else -1;given['side']=side;p=add(add(a,mul(t,v)),mul(side*height,perpendicular(v)))
        paths=[{'from':x,'to':y,'kind':'segment'} for x,y in (('U','V'),('V','W'),('W','U'),('A','B'))]
        ownPaths=[{'from':'A','to':'P','kind':'segment'},{'from':'B','to':'P','kind':'segment'}]
        fields.append(choice('orientation','Как изменился обход U,V,W → A,B,P?',[('same','Сохранён'),('reversed','Обращён')]))
        answer['orientation']='same' if side>0 else 'reversed'
        prompt='Построй копию треугольника UVW на основании AB: U→A, V→B, W→P. Длины UV и AB равны. P должна лежать в '+('левой' if side>0 else 'правой')+' открытой полуплоскости относительно направленного AB. Введи обе точные координаты P и изменение обхода.'
        if mode=='isometry':
            # Map the orthogonal frames (q,Jq) to (v,side*Jv).
            den=norm2(q);jq=perpendicular(q);jv=perpendicular(v)
            matrix=tuple((v[row]*q[col]+side*jv[row]*jq[col])/den for row in range(2) for col in range(2))
            m11,m12,m21,m22=matrix;translation=(a[0]-m11*u[0]-m12*u[1],a[1]-m21*u[0]-m22*u[1])
            for key,label,value in zip(('m11','m12','m21','m22','tx','ty'),('m11','m12','m21','m22','tx','ty'),(*matrix,*translation)):
                fields.append(number(key,'Твоё движение x′=m11x+m12y+tx, y′=m21x+m22y+ty: '+label));answer[key]=value
            prompt+=' Дополнительно запиши собственное движение всей фигуры. Проверяются обе колонки ортогональной матрицы, перенос и образы ВСЕХ трёх вершин, поэтому деформация или масштабирование не пройдут.'
    answer.update(xP=p[0],yP=p[1]);answer={key:value if isinstance(value,str) else text(value) for key,value in answer.items()}
    response={'kind':'layoff_construction','mode':mode,'given':given,'source':{key:list(map(text,p)) for key,p in source.items()},'lines':[],'paths':paths,'ownPaths':ownPaths,'fields':fields,'title':'Твоё откладывание и совмещение фигур'}
    prompt+=' Исходные точки: '+', '.join(name+'=('+(';'.join(map(text,p)))+')' for name,p in source.items())+'.'
    return {'ru':prompt,'en':prompt,'response':response,'answer':json.dumps(answer,ensure_ascii=False),
            'hints':['Для длины на луче используй единичное направление AB. Длина положительна, а не произвольное подписанное перемещение.',
                     'При копировании угла проверь и величину, и нужную полуплоскость. При копировании треугольника сохрани все соответствующие расстояния; движение сохраняет длины и углы.'],
            'solution':['Отложение отрезка определяется началом, направлением и положительной длиной. На заданном луче такая точка единственна.',
                        'Угол UVW задаётся двумя лучами с вершиной V. Для откладывания от AB величина угла и выбранная полуплоскость однозначно задают новый луч; точку на нём можно выбрать разную.',
                        'Меры частей складываются, когда разделяющий луч лежит внутри угла. Длины AC+CB=AB при C между A и B.',
                        'Две позиции третьей вершины копии по разные стороны основания дают отражённые обходы; условие полуплоскости выбирает одну. Движение с ортогональной матрицей сохраняет расстояния всей фигуры.',
                        'Один допустимый набор: '+describe(json.dumps(answer,ensure_ascii=False),response)+'. Равносильные координаты, записи и другие точки на том же допустимом луче также принимаются.']}


def length(i,j):return make(i,j,'length')
def measure_lengths(i,j):return make(i,j,'measure_lengths')
def angle(i,j):return make(i,j,'angle')
def measure_angles(i,j):return make(i,j,'measure_angles')
def copy(i,j):return make(i,j,'copy')
def isometry(i,j):return make(i,j,'isometry')

BODY=material('Откладывай длину и угол самостоятельно, затем совмещай всю фигуру движением.',
 ('Отрезок ограничен двумя концами; луч имеет начало и продолжается в одном направлении. Угол состоит из двух лучей с общим началом. Треугольник имеет три неколлинеарные вершины и три стороны.',
  'Длина отрезка положительна; равные отрезки имеют равные длины. Если C между A и B, то AB=AC+CB. На данном луче от его начала можно отложить единственный отрезок заданной положительной длины.',
  'Мера неразвёрнутого угла между 0° и 180°. Если внутренний луч разделяет угол, меры частей складываются. Здесь мера округляется до 0.01°, а направления и равенство построенных углов проверяются точно.',
  'От данного луча в выбранной полуплоскости откладывается единственный луч с заданным углом. Без указания полуплоскости обычно существуют два зеркальных направления.',
  'Равные фигуры совмещаются движением. Перенос, поворот и отражение сохраняют все длины и величины углов; отражение меняет обход. Совпадения одной стороны недостаточно для равенства всей фигуры.',
  'Копию треугольника на равном основании определяют две остальные длины и выбранная полуплоскость. В режиме движения вводится единое правило для всех точек; ортогональность матрицы исключает растяжение и сдвиг формы.'),
 (('На луче A(0;0)B(1;1) отложи длину 2.','Длина направляющего AB равна sqrt(2).','Единичное направление (1/sqrt(2);1/sqrt(2)); P=(sqrt(2);sqrt(2)).','Точка с обеими отрицательными координатами даёт ту же длину, но находится на противоположном луче и не подходит.'),
  ('От луча вдоль положительной оси x отложи 60° слева.','Любая положительная кратная точка (1/2;sqrt(3)/2) задаёт нужный луч.','Например P=(1;sqrt(3)); поворот 60° против часовой стрелки.', 'Точка (1;−sqrt(3)) даёт 60° справа и нарушает условие полуплоскости.'),
  ('Треугольник U(0;0)V(2;0)W(0;1) скопируй на A(3;2)B(3;4), слева от AB.','Поворот на 90° и перенос: x′=−y+3, y′=x+2.','Образ W: P=(2;2). Длины и углы сохранены, обход не изменился.','Один и тот же закон движения проверяем на U, V и W, а не только на третьей вершине.')),
 (('Ставлю конец на противоположном луче.','Проверь направление скалярным произведением.'),('Копирую угол в неверную полуплоскость.','Проверь сторону относительно направленного основания.'),('Изменяю только одну вершину фигуры.','Общее движение должно переводить все вершины согласованно.')),
 (('Сколько точек заданной положительной длины от начала на луче?','Одна.'),('Как связаны меры частей угла?','Складываются, если луч проходит внутри.'),('Может ли движение изменить длину стороны?','Нет.')))
TOPICS=[{'id':TOPIC_ID,'grade':7,'section':'Измерение, откладывание и равные фигуры','title':'Отложи длину и угол, скопируй всю фигуру','description':BODY['intro'],'formula':'','lesson':BODY,'order':485,'sat':'','satReady':False,'prerequisites':['g7-authored-points-lines-order']}]
FAMILIES={TOPIC_ID:(length,measure_lengths,angle,measure_angles,copy,isometry)}
LEVELS_BY_TOPIC={TOPIC_ID:('medium','medium','hard','hard','hard','hard')}
GOAL_EVIDENCE=[{'subject':'geometry','code':code,'topic':TOPIC_ID,'status':'F','evidence':'Собственная точка заданной длины на исходном луче и собственный новый луч равного угла в указанной полуплоскости, точная проверка направления/длин/углов. Измеряются обе части отрезка/угла и аддитивность. Копия всего треугольника на равном основании и авторское единое движение с ортогональной матрицей/переносом проверяются на всех трёх вершинах; обход и отражение различаются. Цифровое построение, без заявления циркульно-линейных шагов.'} for code in ('7.1.1.5','7.1.1.6','7.1.1.7','7.1.1.8','7.1.1.11')]
