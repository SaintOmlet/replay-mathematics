"""Whole regular-polygon metrics with exact special angles and stated rounding."""
from decimal import Decimal, ROUND_HALF_UP, localcontext
from fractions import Fraction as Q
import json
import math

from . import exact_radicals as E
from . import octagon_exact as O
from .curriculum_extensions import material
from .grading import AnswerError

TOPIC_ID='g9-complete-regular-polygon-metrics'
LEGACY_LESSONS={}
NUMBERS=('a','P','S','R','r','central','interior')
CHOICES={'possible':{'yes','no'},'areaFormula':{'Pr/2','PR/2','Pr','none'},'radiusFormula':{'r/cos','r*cos','r/sin','none'}}
LABELS={'a':'Сторона a','P':'Периметр P','S':'Площадь S','R':'Описанный радиус R','r':'Вписанный радиус r','central':'Центральный угол','interior':'Внутренний угол'}
PRECISION={'metrics':3,'angles':2}
PI=Decimal('3.141592653589793238462643383279502884197169399375105820974944592307816406286')


def format_value(value):
    return O.format(value) if isinstance(value,O.Value) else E.format(value).replace(' ','')


def source(response):
    if not isinstance(response,dict) or response.get('kind')!='regular_polygon':raise AnswerError('Неизвестный формат многоугольника.')
    sides=response.get('n');mode=response.get('mode');given=response.get('given')
    if type(sides) not in (int,float) or not -10000<=sides<=10000 or not math.isfinite(sides) or mode not in ('exact','approx'):
        raise AnswerError('Проверь число сторон и режим задания.')
    if not isinstance(given,dict) or set(given)!={'element','value'} or given['element'] not in ('a','P','S','R','r'):
        raise AnswerError('Неизвестный исходный элемент многоугольника.')
    if response.get('precision')!=PRECISION:raise AnswerError('Неизвестное правило округления многоугольника.')
    if not isinstance(given['value'],str) or len(given['value'])>120:raise AnswerError('Слишком длинная исходная величина.')
    value=E.parse(given['value'])
    if not -1000000<=value<=1000000:raise AnswerError('Исходный размер выходит за пределы задания.')
    return sides,mode,given['element'],value


def trig(sides):
    if sides==8:return O.sqrt(O.coerce(E.parse('2-sqrt(2)')))/2,O.Z/2
    values={3:('sqrt(3)/2','1/2'),4:('sqrt(2)/2','sqrt(2)/2'),6:('1/2','sqrt(3)/2')}
    if sides not in values:raise AnswerError('Точный режим доступен для n=3,4,6,8; для другого n нужен вычислительный режим.')
    return tuple(E.parse(value) for value in values[sides])


def exact_metrics(sides,kind,value):
    sine,cosine=trig(sides)
    tangent=sine/cosine
    given=O.coerce(value) if sides==8 else value
    if kind=='a':r=given/(2*tangent)
    elif kind=='P':r=given/(2*sides*tangent)
    elif kind=='R':r=given*cosine
    elif kind=='r':r=given
    else:
        square=given/(sides*tangent)
        rational=square.as_base().as_fraction() if isinstance(square,O.Value) else square.as_fraction()
        r=O.coerce(E.sqrt(rational)) if sides==8 else E.sqrt(rational)
    a=2*r*tangent;R=r/cosine;P=sides*a;S=P*r/2
    return a,P,S,R,r


def decimal_value(value):
    if value.is_rational:
        q=value.as_fraction();return Decimal(q.numerator)/Decimal(q.denominator)
    low,high=E.bounds(value,bits=224);q=(low+high)/2
    return Decimal(q.numerator)/Decimal(q.denominator)


def sin_cos(theta):
    sine=term=theta;cosine=cterm=Decimal(1);square=theta*theta
    for k in range(1,100):
        term=-term*square/Decimal((2*k)*(2*k+1));sine+=term
        cterm=-cterm*square/Decimal((2*k-1)*(2*k));cosine+=cterm
        if max(abs(term),abs(cterm))<Decimal('1e-66'):break
    return sine,cosine


def rounded(value,places):
    return E.rational(Q(value.quantize(Decimal(1).scaleb(-places),rounding=ROUND_HALF_UP)))


def approximate_metrics(sides,kind,given):
    with localcontext() as context:
        context.prec=70
        value=decimal_value(given);sine,cosine=sin_cos(PI/Decimal(sides));tangent=sine/cosine
        if kind=='a':r=value/(2*tangent)
        elif kind=='P':r=value/(2*sides*tangent)
        elif kind=='R':r=value*cosine
        elif kind=='r':r=value
        else:r=(value/(sides*tangent)).sqrt()
        a=2*r*tangent;R=r/cosine;P=sides*a;S=P*r/2
        return tuple(rounded(number,3) for number in (a,P,S,R,r))


def calculate(response):
    sides,mode,kind,given=source(response)
    result={key:None for key in NUMBERS}
    result.update(possible='no',areaFormula='none',radiusFormula='none')
    if sides!=int(sides) or not 3<=sides<=360 or given<=0:return result
    sides=int(sides)
    if mode=='exact':metrics=exact_metrics(sides,kind,given)
    else:metrics=approximate_metrics(sides,kind,given)
    central=E.rational(Q(360,sides));interior=180-central
    if mode=='approx':
        with localcontext() as context:
            context.prec=70
            central=rounded(Decimal(360)/Decimal(sides),2)
            interior=rounded(Decimal(180)-Decimal(360)/Decimal(sides),2)
    result.update(dict(zip(('a','P','S','R','r'),metrics)))
    result.update(central=central,interior=interior,possible='yes',areaFormula='Pr/2',radiusFormula='r/cos')
    return result


def fields(mode):
    result=[{'key':'possible','kind':'choice','label':'Существует невырожденный правильный многоугольник?','options':[{'value':'yes','label':'Да'},{'value':'no','label':'Нет'}]}]
    for key in NUMBERS:
        suffix=' точно' if mode=='exact' else ' в градусах до 0.01°' if key in ('central','interior') else ' до 0.001'
        result.append({'key':key,'kind':'number','label':LABELS[key]+suffix+'; при невозможности ∅'})
    result.extend([
        {'key':'areaFormula','kind':'choice','label':'Формула площади через P и r','options':[{'value':'Pr/2','label':'P·r/2'},{'value':'PR/2','label':'P·R/2'},{'value':'Pr','label':'P·r'},{'value':'none','label':'Невырожденной фигуры нет'}]},
        {'key':'radiusFormula','kind':'choice','label':'Связь R и r при данном n','options':[{'value':'r/cos','label':'R=r/cos(π/n)'},{'value':'r*cos','label':'R=r·cos(π/n)'},{'value':'r/sin','label':'R=r/sin(π/n)'},{'value':'none','label':'Невырожденной фигуры нет'}]},
    ])
    return result


def make(i,j,element):
    variant=10*i+j;sides=i+3
    mode='exact' if sides in (3,4,6,8) and j%2==0 else 'approx'
    value=E.rational(Q(10*i+j+2,j%3+1))
    if element=='S' and mode=='exact':
        sine,cosine=trig(sides);area=sides*(O.coerce(value)**2 if sides==8 else value**2)*(sine/cosine)
        value=area.as_base() if isinstance(area,O.Value) else area
    if variant%23==0:value=E.rational(0)
    elif variant%29==0:value=E.rational(-1)
    if variant%31==0:sides=2;mode='approx'
    elif variant%37==0:sides=2.5;mode='approx'
    response={'kind':'regular_polygon','n':sides,'mode':mode,'given':{'element':element,'value':format_value(value)},'precision':dict(PRECISION),'fields':fields(mode)}
    result=calculate(response)
    given_label=LABELS[element]+'='+format_value(value)+(' кв.ед.' if element=='S' else ' ед.')
    rule=('Точный режим: сохраняй дроби и sqrt без округления. Для n=8 допустимы специальные корни sqrt(2+sqrt(2)) и sqrt(2-sqrt(2)).'
          if mode=='exact' else 'Вычислительный режим: длины, периметр и площадь округляй до 0.001, оба угла — до 0.01°. Промежуточные значения не округляй.')
    prompt=(f'Правильный многоугольник: n={sides}, дано {given_label}. Самостоятельно восстанови весь набор a,P,S,R,r, центральный и внутренний углы, затем выбери согласованные формулы. '
            +rule+' Проверь целое n≥3 и положительность размера. Если фигуры нет, выбери «нет», все числовые поля заполни ∅, обе формулы — «фигуры нет».')
    solution=[f'Проверяем целое n≥3 и положительный размер {given_label}: '+('условия выполнены.' if result['possible']=='yes' else 'условия невырожденного многоугольника нарушены.')]
    if result['possible']=='yes':
        solution.extend([
            'Половина центрального треугольника имеет угол π/n, катеты a/2,r и гипотенузу R; поэтому a=2r·tg(π/n), r=R·cos(π/n).',
            f'Из данного элемента находим r={format_value(result["r"])}, затем a={format_value(result["a"])}, R={format_value(result["R"])}.',
            f'Периметр P=n·a={format_value(result["P"])}, площадь S=P·r/2={format_value(result["S"])}; центральный угол {format_value(result["central"])}, внутренний {format_value(result["interior"])} градусов. '+('Вычислялись точные значения, округления нет.' if mode=='exact' else 'Показанные значения округлены только после расчёта полного набора из исходных данных.'),
        ])
    else:solution.extend(['Число сторон должно быть целым не меньше трёх; размер должен быть строго положительным.','Поэтому невырожденной фигуры нет: все семь числовых элементов ∅, обе формулы отмечаются как неприменимые.'])
    answer={key:'∅' if item is None else item if isinstance(item,str) else format_value(item) for key,item in result.items()}
    return {'ru':prompt,'en':prompt,'answer':json.dumps(answer,ensure_ascii=False,separators=(',',':')),'response':response,
            'hints':['Разбей правильный n-угольник лучами из центра на n равных треугольников. Половина одного даёт угол π/n, катеты a/2,r и гипотенузу R.',
                     'Используй a=2Rsin(π/n)=2rtg(π/n), r=Rcos(π/n), P=na, S=Pr/2. По площади сначала найди r из S=nr²tg(π/n).'],
            'solution':solution}


def from_side(i,j):return make(i,j,'a')
def from_perimeter(i,j):return make(i,j,'P')
def from_area(i,j):return make(i,j,'S')
def from_circumradius(i,j):return make(i,j,'R')
def from_inradius(i,j):return make(i,j,'r')


def parse(raw,response):
    source(response)
    descriptor=response.get('fields');expected=fields(response['mode'])
    if not isinstance(descriptor,list) or len(descriptor)!=len(expected) or any(not isinstance(a,dict) or a.get('key')!=b['key'] or a.get('kind')!=b['kind'] for a,b in zip(descriptor,expected)):
        raise AnswerError('Неизвестный состав полей многоугольника.')
    if not isinstance(raw,str) or not raw.strip() or len(raw)>512:raise AnswerError('Заполни весь набор элементов многоугольника; предел 512 знаков.')
    def unique(pairs):
        result=dict(pairs)
        if len(result)!=len(pairs):raise AnswerError('Поля ответа не должны повторяться.')
        return result
    try:values=json.loads(raw,object_pairs_hook=unique)
    except (ValueError,RecursionError):raise AnswerError('Не удалось прочитать элементы многоугольника.') from None
    if not isinstance(values,dict) or set(values)!=set(NUMBERS)|set(CHOICES):raise AnswerError('Нужен полный набор полей без лишних значений.')
    result={}
    for key,item in values.items():
        if not isinstance(item,str) or not item.strip() or len(item)>160:raise AnswerError('Заполни каждое поле числом, корнем или ∅.')
        if key in CHOICES:
            if item not in CHOICES[key]:raise AnswerError('Выбери предложенный вариант.')
            result[key]=item
        else:
            if item.strip()=='∅':result[key]=None;continue
            value=O.parse(item) if response['mode']=='exact' and response['n']==8 else E.parse(item)
            if not -1000000<=value<=1000000:raise AnswerError('Числовое значение выходит за пределы задания.')
            result[key]=value
    return result


def matches(raw,response,target=None):return False if raw is None else parse(raw,response)==calculate(response)


def describe(raw,response):
    if raw is None:return '—'
    try:
        values=parse(raw,response);parts=[]
        choice_labels={'yes':'да','no':'нет','Pr/2':'S=Pr/2','PR/2':'S=PR/2','Pr':'S=Pr','none':'невырожденной фигуры нет','r/cos':'R=r/cos(π/n)','r*cos':'R=r·cos(π/n)','r/sin':'R=r/sin(π/n)'}
        labels={**LABELS,'possible':'Существует','areaFormula':'Формула площади','radiusFormula':'Связь радиусов'}
        for key,value in values.items():
            rendered='∅' if value is None else choice_labels[value] if isinstance(value,str) else format_value(value)
            if value is not None and not isinstance(value,str) and response['mode']=='approx' and value.is_rational:
                q=value.as_fraction();places=2 if key in ('central','interior') else 3
                with localcontext() as context:
                    context.prec=40;rendered=format(Decimal(q.numerator)/Decimal(q.denominator),'.'+str(places)+'f')
            parts.append(labels[key]+': '+rendered+('°' if key in ('central','interior') and value is not None else ''))
        return '; '.join(parts)
    except (AnswerError,TypeError,ValueError):return '—'


BODY=material('Из любого одного положительного метрического элемента восстанови весь правильный n-угольник: два радиуса, сторону, периметр, площадь и углы.',
 ('Для целого n≥3 правильный n-угольник разбивается на n равных равнобедренных треугольников. Половина одного имеет угол π/n, гипотенузу R и катеты r,a/2.',
  'Отсюда a=2Rsin(π/n), r=Rcos(π/n), a=2rtg(π/n). Периметр P=na, площадь S=Pr/2=nr²tg(π/n). Эти равенства связывают весь набор, а не независимые числа.',
  'Обратные формулы: r=a/(2tg(π/n)), r=P/(2ntg(π/n)), r=Rcos(π/n), r=√(S/(ntg(π/n))). После нахождения r восстанавливаются a,R,P,S.',
  'Центральный угол 360°/n, внутренний 180°−360°/n. При масштабировании длин в k раз площадь меняется в k² раз. Квадратные единицы нельзя путать с линейными.',
  'Точный режим доступен для n=3,4,6 и 8. Для восьмиугольника cos(π/8)=sqrt(2+sqrt(2))/2, sin(π/8)=sqrt(2-sqrt(2))/2, tg(π/8)=sqrt(2)-1. Поддерживается ограниченный класс этих специальных вложенных корней, а не произвольные алгебраические числа.',
  'Для общего n используется вычислительный режим: все метрические элементы до 0.001, оба угла до 0.01°. Расчёт ведётся из неокруглённых исходных величин; ответ включает также округление самой данной величины, если это требуется.',
  'Невырожденная фигура требует целого n≥3 и положительного размера. При невозможных исходных данных все числа отмечаются ∅; формулы для невырожденной фигуры не выбираются.'),
 (('Шестиугольник со стороной 2: восстанови всё.',
   'R=a=2, r=Rcos30°=sqrt(3), P=12.',
   'S=Pr/2=6sqrt(3), центральный угол 60°, внутренний 120°.',
   'Проверка a=2rtg30°=2: значение 2r не является стороной.'),
  ('Восьмиугольник с R=2 в точном режиме.',
   'r=2cos(π/8)=sqrt(2+sqrt(2)); a=2sqrt(2-sqrt(2)).',
   'P=16sqrt(2-sqrt(2)); площадь S=8sqrt(2); углы 45° и 135°.',
   'Специальные корни не округляются. Оба квадрата синуса и косинуса согласуются с тождеством sin²+cos²=1.'),
  ('Квадрат площади 16: восстанови оба радиуса.',
   'Из S=4r² получаем r=2.',
   'a=4,R=2sqrt(2),P=16; центральный и внутренний углы по 90°.',
   'Значение sqrt(S)=4 — сторона квадрата, а не вписанный радиус.'),
  ('Правильный пятиугольник с r=3, вычислительный режим.',
   'a=6tg36°≈4.359255, R=3/cos36°≈3.708204.',
   'P≈21.796276, S≈32.694414; центральный угол 72°, внутренний 108°.',
   'После расчёта округляем: a=4.359, R=3.708, P=21.796, S=32.694. Промежуточные округлённые числа для площади не перемножаются.')),
 (('Всегда считаю R=a.','Это частное свойство правильного шестиугольника.'),('Пишу S=PR/2.','В центральных треугольниках высота равна r, а не R.'),('Округляю синус перед остальными вычислениями.','Округляется только итоговый набор, иначе последняя цифра площади может измениться.')),
 (('Площадь через P и r?','S=Pr/2.'),('Может ли n=2.5 задавать правильный многоугольник?','Нет, число сторон целое и не меньше 3.'),('Как связаны r,R у восьмиугольника?','r=R·sqrt(2+sqrt(2))/2.')))
TOPICS=[{'id':TOPIC_ID,'grade':9,'section':'Метрические элементы правильных многоугольников','title':'Правильный многоугольник: весь набор элементов','description':BODY['intro'],'formula':r'$a=2R\sin(\pi/n),\quad S=Pr/2$','lesson':BODY,'order':420,'sat':'','satReady':False,'prerequisites':['g9-course-regular-polygons']}]
FAMILIES={TOPIC_ID:(from_side,from_perimeter,from_area,from_circumradius,from_inradius)}
LEVELS_BY_TOPIC={TOPIC_ID:('hard','hard','hard','hard','hard')}
GOAL_EVIDENCE=[{'subject':'geometry','code':code,'topic':TOPIC_ID,'status':'F','evidence':'Самостоятельно вводится полный набор a,P,S,R,r и углы по каждому из пяти исходных метрических элементов. Есть точные n=3,4,6,8 со специальными вложенными корнями восьмиугольника и общий вычислительный режим с явно заданным округлением. Формулы согласуются отдельным выбором; произвольный точный символический trig-язык не заявляется.'} for code in ('9.1.2.4','9.1.2.5')]
