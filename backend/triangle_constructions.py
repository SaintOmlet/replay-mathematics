"""Whole special-line constructions, verified by exact geometric predicates."""
import json
from fractions import Fraction as Q

from . import exact_radicals as E
from .curriculum_extensions import material
from .grading import AnswerError

TOPIC_ID='g7-triangle-special-line-constructions'
LEGACY_LESSONS={}
LOCATIONS=[('inside','Внутри стороны'),('at_B','В первой вершине стороны'),('at_C','Во второй вершине стороны'),('before_B','На продолжении за первой вершиной'),('after_C','На продолжении за второй вершиной')]
RELATIONS=[('lt','Меньше'),('eq','Равна'),('gt','Больше')]
YES=[('yes','Да'),('no','Нет')]
def number(key,label):return {'key':key,'kind':'number','label':label+' (точно; sqrt допустим)'}
def choice(key,label,options):return {'key':key,'kind':'choice','label':label,'options':[{'value':v,'label':text} for v,text in options]}
def pt(p):return tuple(E.parse(str(value)) for value in p)
def add(a,b):return tuple(x+y for x,y in zip(a,b))
def sub(a,b):return tuple(x-y for x,y in zip(a,b))
def scale(a,k):return tuple(x*k for x in a)
def dot(a,b):return a[0]*b[0]+a[1]*b[1]
def cross(a,b):return a[0]*b[1]-a[1]*b[0]
def distance2(a,b):return dot(sub(a,b),sub(a,b))
def midpoint(a,b):return scale(add(a,b),Q(1,2))
def projection(a,b,c):
    u=sub(c,b);t=dot(sub(a,b),u)/dot(u,u)
    return add(b,scale(u,t)),t
def location(t):return 'at_B' if t==0 else 'at_C' if t==1 else 'before_B' if t<0 else 'after_C' if t>1 else 'inside'
def relation(a,b):return 'lt' if a<b else 'gt' if a>b else 'eq'
def text_point(p):return '('+';'.join(E.format(v) for v in p)+')'
def point_fields(name):return [number('x'+name,'x-координата '+name),number('y'+name,'y-координата '+name)]
def fixed(name):return {'fixed':name}
def authored(name):return {'x':'x'+name,'y':'y'+name}
def drawn(a,b,infinite=False):return {'from':a,'to':b,'infinite':infinite}

def source(i,j):
    roots=E.parse('2*sqrt(3)')
    cases=[((0,4),(-3,0),(3,0)),((2,3),(0,0),(6,0)),((0,4),(0,0),(3,0)),((-2,3),(0,0),(6,0)),((8,3),(0,0),(6,0)),((2,2),(0,0),(6,0)),((E.rational(0),roots),(-2,0),(2,0))]
    variant=10*i+j;points=[tuple(value if isinstance(value,E.ExactRadical) else E.rational(value) for value in p) for p in cases[variant%7]]
    shift=variant//7%3;points=points[shift:]+points[:shift]
    result={}
    for name,(x,y) in zip('ABC',points):
        if i%2:x=-x
        for _ in range(j%4):x,y=-y,x
        result[name]=(x*Q(i%3+1,2)+Q(i-5,2),y*Q(i%3+1,2)+Q(j-4,2))
    return result

def task(i,j,construction):
    points=source(i,j);a,b,c=(points[name] for name in 'ABC');fields=[];answer={};paths=[];steps=[]
    def point(name,value):
        fields.extend(point_fields(name));answer.update({'x'+name:E.format(value[0]),'y'+name:E.format(value[1])})
    title={'median':'медиану AP к стороне BC','altitude':'высоту AP к прямой BC','bisector':'внутреннюю биссектрису AP угла A','perp_bisector':'серединный перпендикуляр к BC двумя своими различными точками P,Q','midline':'среднюю линию PQ: P на AB, Q на AC','all_altitudes':'ВСЕ три высоты AH,BI,CJ'}[construction]
    same=distance2(a,b)==distance2(a,c)
    if construction=='median':
        p=midpoint(b,c);point('P',p);answer['coincide']='yes' if same else 'no';fields.append(choice('coincide','Эта медиана совпадает с высотой и биссектрисой из A?',YES));paths=[drawn(fixed('A'),authored('P'))]
        steps=['Медиана соединяет A с серединой BC, поэтому P=(B+C)/2.',
               'Точная середина P='+text_point(p)+'. Вводится обе координаты — это задаёт весь отрезок AP.',
               'Совпадение с высотой и биссектрисой из той же вершины имеет место тогда и только тогда, когда AB=AC. Здесь '+answer['coincide']+'.']
    elif construction=='altitude':
        p,t=projection(a,b,c);point('P',p);answer['location']=location(t);fields.append(choice('location','Положение основания относительно упорядоченной стороны B→C',LOCATIONS));paths=[drawn(fixed('A'),authored('P'))]
        steps=['Высота идёт из A перпендикулярно ПРЯМОЙ BC. Основание может находиться на продолжении стороны.',
               'P=B+t(C−B), t=((A−B)·(C−B))/|C−B|²='+E.format(t)+'. P='+text_point(p)+'.',
               'Проверяем (A−P)·(C−B)=0. Сравнение t с0 и1 определяет положение: '+answer['location']+'.']
    elif construction=='bisector':
        ab=E.sqrt(distance2(a,b).as_fraction());ac=E.sqrt(distance2(a,c).as_fraction());p=scale(add(scale(b,ac),scale(c,ab)),1/(ab+ac));point('P',p);answer['ratio']=E.format(ab/ac);fields.append(number('ratio','Отношение BP/PC'));paths=[drawn(fixed('A'),authored('P'))]
        steps=['Внутренняя биссектриса пересекает сторону BC строго внутри и делит угол A пополам.',
               'По теореме биссектрисы BP/PC=AB/AC='+E.format(ab/ac)+', поэтому P=(AC·B+AB·C)/(AB+AC)='+text_point(p)+'.',
               'Проверяются принадлежность стороне, положительность обеих частей и точное соотношение длин; внешняя биссектриса не подходит.']
    elif construction=='perp_bisector':
        p=midpoint(b,c);u=sub(c,b);q=add(p,(-u[1],u[0]));point('P',p);point('Q',q);answer['hasVertex']='yes' if same else 'no';fields.append(choice('hasVertex','Проходит ли этот серединный перпендикуляр через A?',YES));paths=[drawn(authored('P'),authored('Q'),True)]
        steps=['Серединный перпендикуляр — ПРЯМАЯ через середину BC, перпендикулярная BC; две различные точки полностью задают её.',
               'Можно взять середину P='+text_point(p)+' и Q=P+перпендикулярный вектор(C−B)='+text_point(q)+'. Допускаются любые другие две точки той же прямой.',
               'Каждая точка прямой равноудалена от B,C. Она проходит через A ровно при AB=AC; проверяется вся заданная двумя точками прямая.']
    elif construction=='midline':
        p=midpoint(a,b);q=midpoint(a,c);point('P',p);point('Q',q);answer.update(parallel='yes',ratio='1/2');fields.extend((choice('parallel','PQ∥BC?',YES),number('ratio','Отношение PQ/BC')));paths=[drawn(authored('P'),authored('Q'))]
        steps=['Средняя линия соединяет середины ДВУХ сторон: P=(A+B)/2, Q=(A+C)/2. Фиксированное соответствие P,Q важно.',
               'Получаем P='+text_point(p)+', Q='+text_point(q)+'. Не подменяем построение одной точкой.',
               'Q−P=(C−B)/2. Поэтому средняя линия параллельна BC и вдвое короче.']
    else:
        feet=[]
        for vertex,first,second,name in [('A','B','C','H'),('B','C','A','I'),('C','A','B','J')]:
            p,t=projection(points[vertex],points[first],points[second]);point(name,p);feet.append(p);answer['location'+vertex]=location(t);fields.append(choice('location'+vertex,'Положение '+name+' относительно '+first+'→'+second,LOCATIONS));paths.append(drawn(fixed(vertex),authored(name)))
        heights=[distance2(points[name],foot) for name,foot in zip('ABC',feet)]
        for key,left,right in [('ab',0,1),('bc',1,2),('ac',0,2)]:answer[key]=relation(heights[left],heights[right]);fields.append(choice(key,'Высота из '+ 'ABC'[left]+' по сравнению с высотой из '+'ABC'[right],RELATIONS))
        steps=['Для КАЖДОЙ вершины строим перпендикуляр к прямой противоположной стороны; используем продолжения, когда нужно.',
               'Основания H='+text_point(feet[0])+', I='+text_point(feet[1])+', J='+text_point(feet[2])+'. В прямоугольном треугольнике некоторые основания совпадают с вершиной.',
               'Положения оснований определяются параметрами проекции. Сравниваем квадраты длин высот (все длины неотрицательны); у одного треугольника большей стороне соответствует меньшая высота, поскольку удвоенная площадь одна.']
    response={'kind':'triangle_construction','construction':construction,'source':{name:[E.format(value) for value in p] for name,p in points.items()},'fields':fields,'drawn':paths}
    return {'ru':'Дан ABC: '+', '.join(name+text_point(p) for name,p in points.items())+'. Самостоятельно построй '+title+'. Все координаты вводи точно, например sqrt(3)/2; рисунок приближён, проверка точная. Для отрезка с фиксированной вершиной достаточно самостоятельно задать его второй конец. Вариант №'+str(10*i+j+1)+'.',
            'en':'Construct the complete indicated special line(s) of the triangle.', 'answer':json.dumps(answer,ensure_ascii=False),'response':response,
            'hints':['Прочитай определение нужной линии: середина, перпендикулярность или деление угла — разные условия.',
                     'Вводятся все точки, задающие линию; правильная подпись или одна координата не заменяет построение. Корни не округляй.'], 'solution':steps}
def median(i,j):return task(i,j,'median')
def altitude(i,j):return task(i,j,'altitude')
def bisector(i,j):return task(i,j,'bisector')
def perp_bisector(i,j):return task(i,j,'perp_bisector')
def midline(i,j):return task(i,j,'midline')
def all_altitudes(i,j):return task(i,j,'all_altitudes')

def parse(raw,response):
    if not isinstance(raw,str) or not raw or len(raw)>512:raise AnswerError('Заполни все точки и свойства построения; предел 512 знаков.')
    def unique(pairs):
        value={}
        for key,item in pairs:
            if key in value:raise AnswerError('Поля построения не должны повторяться.')
            value[key]=item
        return value
    try:value=json.loads(raw,object_pairs_hook=unique)
    except (ValueError,RecursionError):raise AnswerError('Не удалось прочитать построение.') from None
    fields=response.get('fields',[])
    if not isinstance(value,dict) or set(value)!={field['key'] for field in fields}:raise AnswerError('Нужны все заданные поля построения без лишних.')
    parsed={}
    for field in fields:
        text=value[field['key']]
        if not isinstance(text,str) or not text.strip() or len(text)>120:raise AnswerError('Каждое поле нужно заполнить точным значением.')
        if field['kind']=='number':
            number=E.parse(text)
            if not -10000<=number<=10000:raise AnswerError('Координаты и отношения должны быть по модулю не больше 10000.')
            parsed[field['key']]=number
        else:
            if text not in {option['value'] for option in field['options']}:raise AnswerError('Выбери один из предложенных вариантов свойства.')
            parsed[field['key']]=text
    return parsed
def matches(raw,response,target=None):
    if raw is None:return False
    value=parse(raw,response);source={name:pt(p) for name,p in response['source'].items()};a,b,c=(source[name] for name in 'ABC');kind=response['construction']
    def point(name):return (value['x'+name],value['y'+name])
    same=distance2(a,b)==distance2(a,c)
    if kind=='median':return point('P')==midpoint(b,c) and value['coincide']==('yes' if same else 'no')
    if kind=='altitude':
        p,t=projection(a,b,c);return point('P')==p and value['location']==location(t)
    if kind=='bisector':
        p=point('P');u=sub(c,b);t=dot(sub(p,b),u)/dot(u,u)
        return cross(sub(p,b),u)==0 and 0<t<1 and distance2(p,b)*distance2(a,c)==distance2(p,c)*distance2(a,b) and value['ratio']>0 and value['ratio']**2*distance2(a,c)==distance2(a,b)
    if kind=='perp_bisector':
        p,q=point('P'),point('Q')
        return p!=q and distance2(p,b)==distance2(p,c) and distance2(q,b)==distance2(q,c) and value['hasVertex']==('yes' if same else 'no')
    if kind=='midline':return point('P')==midpoint(a,b) and point('Q')==midpoint(a,c) and value['parallel']=='yes' and value['ratio']==Q(1,2)
    if kind=='all_altitudes':
        heights=[]
        for vertex,first,second,name in [('A','B','C','H'),('B','C','A','I'),('C','A','B','J')]:
            p,t=projection(source[vertex],source[first],source[second])
            if point(name)!=p or value['location'+vertex]!=location(t):return False
            heights.append(distance2(source[vertex],p))
        return all(value[key]==relation(heights[left],heights[right]) for key,left,right in [('ab',0,1),('bc',1,2),('ac',0,2)])
    raise AnswerError('Неизвестный вид построения.')
def describe(raw,response):
    try:
        value=parse(raw,response)
        return '; '.join(field['label']+': '+(E.format(value[field['key']]) if field['kind']=='number' else next(option['label'] for option in field['options'] if option['value']==value[field['key']])) for field in response['fields'])
    except (AnswerError,ValueError,TypeError):return '—'

BODY=material('Строй все особые линии треугольника целиком и различай их определяющие условия, даже когда рисунок похож.',
 ('Медиана идёт из вершины к середине противоположной стороны. Биссектриса делит внутренний угол пополам и пересекает сторону внутри; BP/PC=AB/AC. Их нельзя определять только по тому, что проведён отрезок из вершины.',
  'Высота — перпендикуляр из вершины к ПРЯМОЙ противоположной стороны. В остроугольном треугольнике основания на сторонах; в тупоугольном два основания на продолжениях; в прямоугольном две высоты совпадают с катетами, основания — вершина прямого угла.',
  'Серединный перпендикуляр проходит через середину стороны и перпендикулярен ей; это прямая, не обязательно из вершины. Каждая её точка равноудалена от концов стороны, и обратно. Две различные равноудалённые точки задают всю эту прямую.',
  'Средняя линия соединяет середины двух сторон, параллельна третьей и равна её половине. Для построения нужны обе середины, а не произвольная пара точек параллельного отрезка.',
  'В равнобедренном треугольнике медиана, высота, биссектриса из вершины между равными сторонами и серединный перпендикуляр к основанию лежат на одной прямой. В равностороннем это верно для каждой вершины; все три высоты равны. В произвольном треугольнике такого совпадения обычно нет.',
  'У одного треугольника a·h_a=b·h_b=c·h_c=2S, поэтому большая сторона имеет меньшую высоту, равные стороны — равные высоты. Для сравнения достаточно сравнить квадраты длин, поскольку высоты положительны.',
  'Координатное построение: середина — полусумма концов. Основание перпендикуляра P=B+t(C−B), t=((A−B)·(C−B))/|C−B|². t между0 и1 даёт внутреннее основание, t=0 или1 вершину, вне отрезка — продолжение. Корни вводятся точно; экран использует только приближение.'),
 (('A(0;4),B(−3;0),C(3;0): построй три особые линии из A.',
   'Середина BC — P(0;0); AP медиана. BC горизонтальна, AP вертикальна: это также высота.',
   'AB=AC=5, поэтому AP делит угол A пополам и лежит на серединном перпендикуляре к BC.',
   'Совпадение следует из равнобедренности. Оно не является общим свойством любого треугольника.'),
  ('A(−2;3),B(0;0),C(6;0): построй высоту и биссектрису из A.',
   'Высота к y=0 имеет основание H(−2;0), то есть на продолжении за B; это допустимая высота тупоугольного треугольника.',
   'Биссектриса пересекает саму сторону: BP/PC=√13/√73; её основание внутри BC, а не в H.',
   'Разные определения дают разные линии. Система проверяет обе координаты и положение, а не совпадение с картинкой.'),
  ('A(0;2√3),B(−2;0),C(2;0): что происходит?',
   'Все три стороны равны4: треугольник равносторонний. Медиана из A заканчивается в(0;0).',
   'Она же высота и биссектриса. Середины AB и AC равны(−1;√3),(1;√3), их отрезок — средняя линия.',
   'Иррациональные координаты вводи как sqrt(3), не как округление1.732. Это позволяет проверить равенства точно.')),
 (('Всегда помещаю основание высоты внутрь стороны.','У тупоугольного треугольника два основания внешние.'),('Медиана обязательно перпендикулярна стороне.','Это верно при равенстве двух прилежащих сторон, а не всегда.'),('Одной точкой задаю серединный перпендикуляр.','Для произвольной прямой нужны две различные точки либо точка и направление.')),
 (('Где две высоты прямоугольного треугольника?','На его катетах.'),('Что длиннее: высота к большей или меньшей стороне одного треугольника?','К меньшей, поскольку произведение стороны и высоты равно2S.'),('Совпадают ли особые линии равностороннего?','Из каждой вершины медиана, биссектриса и высота совпадают.')))
TOPICS=[{'id':TOPIC_ID,'grade':7,'section':'Особые линии треугольника','title':'Самостоятельные особые линии и все высоты','description':BODY['intro'],'formula':r'$P=B+t(C-B)$','lesson':BODY,'order':400,'sat':'','satReady':False,'prerequisites':['g7-geometry-concepts-triangles']}]
FAMILIES={TOPIC_ID:(median,altitude,bisector,perp_bisector,midline,all_altitudes)}
LEVELS_BY_TOPIC={TOPIC_ID:('medium','hard','hard','hard','medium','hard')}
GOAL_EVIDENCE=[{'subject':'geometry','code':code,'topic':TOPIC_ID,'status':'F','evidence':'Самостоятельно задаются все точки медианы, высоты, внутренней биссектрисы, средней линии и вся прямая серединного перпендикуляра. Точные радикальные предикаты проверяют середины, инцидентность, перпендикулярность, внутреннее деление угла; все три высоты, положения оснований и сравнения. Острые/прямые/тупые, равнобедренные и равносторонний случаи и совпадения включены.'} for code in ('7.1.1.12','7.1.1.14','7.1.1.15')]
