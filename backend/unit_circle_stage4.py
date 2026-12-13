"""Student-authored directed angles, points and all four circular functions."""
from decimal import Decimal, ROUND_HALF_UP
from fractions import Fraction as Q
import json
import math

from . import exact_radicals as E
from .curriculum_extensions import material
from .function_answers import _fields,_decode
from .grading import AnswerError

TOPIC_ID='g9-authored-unit-circle';LEGACY_LESSONS={}
ANGLES=tuple(map(Q,('0','1/6','1/4','1/3','1/2','2/3','3/4','5/6','1','7/6','5/4','4/3','3/2','5/3','7/4','11/6')))
LOCATIONS=[('Q1','I четверть'),('Q2','II четверть'),('Q3','III четверть'),('Q4','IV четверть'),('px','Положительная полуось x'),('nx','Отрицательная полуось x'),('py','Положительная полуось y'),('ny','Отрицательная полуось y')]
DEFINITIONS=[('x','x'),('y','y'),('y/x','y/x'),('x/y','x/y')]

def number(key,label):return {'key':key,'kind':'number','label':label}
def choice(key,label,options):return {'key':key,'kind':'choice','label':label,'options':[{'value':v,'label':text} for v,text in options]}
def text(v):return '∅' if v is None else v if isinstance(v,str) else E.format(E.rational(v) if isinstance(v,(int,Q)) else v)

def point_for(angle):
    q=angle%2;quarter=int(q*2);remainder=q-Q(quarter,2)
    c,s={Q(0):('1','0'),Q(1,6):('sqrt(3)/2','1/2'),Q(1,4):('sqrt(2)/2','sqrt(2)/2'),Q(1,3):('1/2','sqrt(3)/2')}[remainder]
    c,s=E.parse(c),E.parse(s)
    for _ in range(quarter):c,s=-s,c
    return c,s

def location(x,y):
    if not y:return 'px' if x>0 else 'nx'
    if not x:return 'py' if y>0 else 'ny'
    return 'Q'+str(1 if x>0 and y>0 else 2 if x<0 and y>0 else 3 if x<0 else 4)

def functions(x,y):return {'sin':y,'cos':x,'tan':y/x if x else None,'cot':x/y if y else None}

def approximate(v):
    a,b=E.bounds(v,64);return float((a+b)/2)

def rational_sqrt(value):
    value=Q(value)
    if value<0:raise AnswerError('Квадрат координаты не может быть отрицательным.')
    numerator,denominator=math.isqrt(value.numerator),math.isqrt(value.denominator)
    if numerator*numerator==value.numerator and denominator*denominator==value.denominator:return E.rational(Q(numerator,denominator))
    return E.sqrt(value)

def degrees(x,y):
    raw=math.degrees(math.atan2(approximate(y),approximate(x)))%360
    # Rounding a direction just below the positive x axis can produce 360.
    # Keep the rounded representative in the promised half-open turn.
    return Q(Decimal(str(raw)).quantize(Decimal('0.01'),rounding=ROUND_HALF_UP))%360

def decode(raw,response):
    values=_decode(raw,_fields(response));parsed={}
    for field in response['fields']:
        key=field['key'];value=values[key].strip()
        if field['kind']=='choice':
            if value not in {o['value'] for o in field['options']}:raise AnswerError('Выбери один из заданных вариантов.')
            parsed[key]=value
        else:
            if value=='∅':parsed[key]=None;continue
            if len(value)>80:raise AnswerError('Число или выражение с корнями должно занимать до80 знаков.')
            v=E.parse(value)
            if not -10000<=v<=10000:raise AnswerError('Значение выходит за пределы задания.')
            parsed[key]=v
    return parsed

def derive(response):
    given=response['given'];mode=response['mode']
    if mode=='angle':
        angle=Q(given['angle'])/(180 if given['unit']=='degrees' else 1);x,y=point_for(angle)
    elif mode=='point':x,y=map(E.parse,given['point'])
    else:
        known=given['function'];v=None if given['value']=='∅' else E.parse(given['value'])/Q(given.get('factor','1'));loc=given['location']
        sx=1 if loc in ('Q1','Q4','px') else -1;sy=1 if loc in ('Q1','Q2','py') else -1
        if loc in ('px','nx'):x,y=E.rational(sx),E.rational(0)
        elif loc in ('py','ny'):x,y=E.rational(0),E.rational(sy)
        elif known=='sin':y=v;x=sx*rational_sqrt((1-v*v).as_fraction())
        elif known=='cos':x=v;y=sy*rational_sqrt((1-v*v).as_fraction())
        elif known=='tan':x=sx*rational_sqrt((1/(1+v*v)).as_fraction());y=v*x
        else:y=sy*rational_sqrt((1/(1+v*v)).as_fraction());x=v*y
        if location(x,y)!=loc or functions(x,y)[known]!=v:raise AnswerError('Условие функции и положения точки противоречиво.')
    if x*x+y*y!=1:raise AnswerError('Исходная точка должна принадлежать единичной окружности.')
    result={'xP':x,'yP':y,**functions(x,y)}
    if mode=='angle':
        turns=int(angle/2);result.update(turns=E.rational(turns),remainder=E.rational(angle-2*turns),direction='ccw' if angle>0 else 'cw' if angle<0 else 'zero',location=location(x,y))
    else:result.update(principal=E.rational(degrees(x,y)),defSin='y',defCos='x',defTan='y/x',defCot='x/y')
    return result

def matches(raw,response,target=None):return False if raw is None else decode(raw,response)==derive(response)

def describe(raw,response):
    try:
        parsed=decode(raw,response)
        return '; '.join(field['label']+': '+(next(o['label'] for o in field['options'] if o['value']==parsed[field['key']]) if field['kind']=='choice' else text(parsed[field['key']])) for field in response['fields'])
    except (AnswerError,ValueError,KeyError,TypeError):return '—'

def task(mode,given,prompt):
    fields=[number('xP','Координата x точки P (точно)'),number('yP','Координата y точки P (точно)')]
    if mode=='angle':
        fields += [number('turns','Число полных оборотов со знаком'),number('remainder','Остаток угла: коэффициент при π'),choice('direction','Направление всего поворота',[('ccw','Против часовой стрелки'),('cw','По часовой стрелке'),('zero','Поворота нет')]),choice('location','Четверть или полуось конечной точки',LOCATIONS)]
    else:fields.append(number('principal','Угол от 0° включительно до 360° исключительно, до 0.01°; округлённые 360° запиши как 0°'))
    fields += [number(key,key+' угла (точно; если не определено, ∅)') for key in ('sin','cos','tan','cot')]
    if mode!='angle':fields += [choice('def'+key,'Определение '+fn+' через координаты P(x;y)',DEFINITIONS) for key,fn in (('Sin','sin'),('Cos','cos'),('Tan','tan'),('Cot','cot'))]
    response={'kind':'unit_circle','mode':mode,'given':given,'fields':fields}
    answer=derive(response)
    return {'ru':prompt+' Самостоятельно отметь P обеими точными координатами и введи все четыре функции. Нулевой знаменатель означает ∅, а не 0. '+
            ('Полный угол разложи на целое число оборотов со знаком и остаток того же знака с модулем меньше 2π: например −13π/6=−1·2π−π/6. Отдельно укажи направление всего поворота.' if mode=='angle' else 'Восстанови также основной положительный угол: число градусов от0 включительно до360 исключительно с округлением до 0.01°; если округление дало360°, введи0°. Для каждой функции укажи её определение через x,y.'),
            'en':prompt,'answer':json.dumps({key:text(value) for key,value in answer.items()},ensure_ascii=False),'response':response,
            'hints':['Начало поворота — положительная полуось x. Положительный угол направлен против часовой стрелки, отрицательный — по часовой.',
                     'Для точки единичной окружности x²+y²=1. Четверть определяет знаки; для дробных функций проверь именно их знаменатели.'],
            'solution':['Координаты конечной точки: x='+text(answer['xP'])+', y='+text(answer['yP'])+'; x²+y²=1.',
                        'По определению cos=x, sin=y, tan=y/x при x≠0, cot=x/y при y≠0.',
                        'Получаем '+', '.join(key+'='+text(answer[key]) for key in ('sin','cos','tan','cot'))+'.',
                        ('Полные обороты: '+text(answer['turns'])+'; остаток '+text(answer['remainder'])+'·π. Совпадение конечных точек не означает совпадения полных углов.' if mode=='angle' else 'Основной угол равен '+text(answer['principal'])+'°. Отношения на осях могут быть не определены, хотя сама точка существует.')]}

def directed_radians(i,j):
    variant=10*i+j;angle=ANGLES[variant%len(ANGLES)]+2*(variant//len(ANGLES)-3)
    return task('angle',{'angle':str(angle),'unit':'pi'},f'Изобрази на единичной окружности поворот θ=({angle})·π радиан из точки (1;0).')

def directed_degrees(i,j):
    variant=10*i+j;angle=ANGLES[(variant*7)%len(ANGLES)]+2*(variant//len(ANGLES)-3)
    return task('angle',{'angle':str(angle*180),'unit':'degrees'},f'Изобрази на единичной окружности поворот θ={angle*180}° из точки (1;0).')

def point_values(i,j):
    variant=10*i+j
    if variant<16:x,y=point_for(ANGLES[variant])
    else:
        a=Q(variant+2,17);den=1+a*a
        x,y=E.rational((1-a*a)/den),E.rational(2*a/den)
        x*=(-1 if i%2 else 1);y*=(-1 if j%2 else 1)
    return task('point',{'point':[text(x),text(y)]},'Точка P('+text(x)+';'+text(y)+') принадлежит единичной окружности. Изобрази её и восстанови угол и функции.')

def from_function(i,j):
    variant=10*i+j;x,y=point_for(ANGLES[variant%16])
    # Additional rational directions make inverse recovery different from
    # remembering the special-angle table alone.
    if i%2:
        a=Q(variant+2,113);den=1+a*a;x,y=E.rational((1-a*a)/den),E.rational(2*a/den)
        if i%4==3:y=-y
        if j%3==0:x=-x
    known=('sin','cos','tan','cot')[j%4];value=functions(x,y)[known];loc=location(x,y)
    # A positive magnitude factor in the stated angle equation varies
    # cases that otherwise repeat the same direction.
    factor=i+1
    return task('function',{'function':known,'value':text(None if value is None else factor*value),'factor':str(factor),'location':loc},
                f'Известно {factor}·{known}θ='+text(None if value is None else factor*value)+' и положение конечной точки: '+dict(LOCATIONS)[loc]+'. '+
                (f'Запись означает, что {known}θ не определена; множитель этого не меняет. ' if value is None else '')+'Восстанови точку на единичной окружности.')

BODY=material('Свяжи направленный угол с точкой на окружности и со всеми четырьмя функциями.',
 ('Единичная окружность задаётся равенством x²+y²=1. Начальная точка поворота — (1;0). Положительный поворот идёт против часовой стрелки, отрицательный — по часовой. Полный оборот: 2π=360°.',
  'Углы, отличающиеся на 2πk, имеют одну конечную точку, но разные направленные повороты. Здесь целые обороты выделяются в сторону нуля: −13π/6=−2π−π/6, то есть −1 оборот и остаток −π/6.',
  'Для точки P(x;y): cos θ=x, sin θ=y, tan θ=y/x при x≠0 и cot θ=x/y при y≠0. Определения действуют во всех четвертях, а не только для острого угла.',
  'В I четверти обе координаты положительны; во II x<0 и y>0; в III обе отрицательны; в IV x>0 и y<0. На осях одна координата равна нулю. Проверяй знаки и знаменатели каждой дроби отдельно.',
  'На положительной полуоси y: sin=1, cos=0, tan не определён, cot=0. На положительной полуоси x: sin=0, cos=1, tan=0, cot не определён. Для неопределённой функции вводи ∅.',
  'Чтобы восстановить точку по одной функции и четверти, используй x²+y²=1 и выбери верный знак корня. Если tan θ=t, то x²=1/(1+t²), y=tx; знак x определяется четвертью.',
  'Координаты и значения функций вводи точно, например sqrt(2)/2. Основной угол лежит в [0°;360°); для произвольной рациональной точки округли его до 0.01°, а округлённые 360° замени на 0°. Рисунок приближён и отражает только твой ввод.'),
 (('Изобрази −13π/6 и найди четыре функции.','Полных оборотов −1, остаток −π/6. Поворот идёт по часовой стрелке, конечная точка лежит в IV четверти.',
   'P(√3/2;−1/2), поэтому cos=√3/2 и sin=−1/2.','tan=−√3/3, cot=−√3. Число оборотов и направление сохраняются отдельно от координат конечной точки.'),
  ('sin θ=3/5, θ во II четверти. Найди точку и остальные функции.','y=3/5. Координата x отрицательна; x²=1−9/25=16/25.','Получаем x=−4/5, cos=−4/5, tan=−3/4, cot=−4/3.','Основной угол приблизительно 143.13°. Отрицательный корень выбран по заданной четверти.'),
  ('Дана точка P(0;−1). Найди значения функций.','cos=0, sin=−1, основной угол 270°.','tan=(−1)/0 не определён, cot=0/(−1)=0.','Точка на окружности существует, но одна из дробных функций может быть не определена.')),
 (('Считаю tan и cot одновременно неопределёнными на оси.','Проверь разные знаменатели этих функций.'),('Всегда выбираю положительный корень.','Знак координаты зависит от четверти.'),('Забываю полные обороты.','Одна конечная точка может соответствовать разным поворотам.')),
 (('Координата x соответствует sin или cos?','cos.'),('Чему равен cot(π/2)?','Нулю; при этом tan(π/2) не определён.'),('Что вводить для неопределённой функции?','∅.')))
TOPICS=[{'id':TOPIC_ID,'grade':9,'section':'Единичная окружность и определения','title':'Собственный угол, точка и четыре функции','description':BODY['intro'],'formula':'','lesson':BODY,'order':510,'sat':'','satReady':False,'prerequisites':[]}]
FAMILIES={TOPIC_ID:(directed_radians,directed_degrees,point_values,from_function)};LEVELS_BY_TOPIC={TOPIC_ID:('medium','medium','hard','hard')}
GOAL_EVIDENCE=[{'subject':'algebra','code':code,'topic':TOPIC_ID,'status':'F','evidence':'Собственными полями задаются направленный поворот, полные обороты, остаток, четверть/полуось и обе точные координаты. На окружности строятся собственные P и дуга; из угла, произвольной рациональной точки или одной функции с четвертью вводятся все 4 функции и определения. Все оси и неопределённые дроби включены.'} for code in ('9.1.1.2','9.2.4.1','9.2.4.2')]
