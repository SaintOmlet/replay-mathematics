"""Whole right-triangle solutions and all four exact acute-angle functions."""
from decimal import Decimal, ROUND_HALF_UP
from fractions import Fraction as Q
import json
import math

from . import exact_radicals as E
from .curriculum_extensions import material
from .grading import AnswerError

TOPIC_ID='g8-complete-right-triangle-solutions';LEGACY_LESSONS={}
FUNCTIONS=('sin','cos','tg','ctg')
def rounded(value,places):return E.rational(Q(Decimal(str(value)).quantize(Decimal(1).scaleb(-places),rounding=ROUND_HALF_UP)))
def approximate(value):
    low,high=E.bounds(value,bits=48);return float((low+high)/2)
def angle(sine,cosine):return rounded(math.degrees(math.atan2(approximate(sine),approximate(cosine))),2)
def calculate(response):
    given=response['given'];mode=response['mode'];result={key:None for key in (FUNCTIONS if mode=='functions' else ('a','b','c',*FUNCTIONS))};result.update(alpha=None,beta=None,possible='no')
    if mode=='functions':
        q=E.parse(given['value']);name=given['function']
        if q<=0 or name in ('sin','cos') and q>=1:return result
        if name=='sin':sine=q;cosine=E.sqrt((1-q*q).as_fraction())
        elif name=='cos':cosine=q;sine=E.sqrt((1-q*q).as_fraction())
        elif name=='tg':cosine=1/E.sqrt((1+q*q).as_fraction());sine=q*cosine
        else:sine=1/E.sqrt((1+q*q).as_fraction());cosine=q*sine
        theta=angle(sine,cosine);result.update(possible='yes',sin=sine,cos=cosine,tg=sine/cosine,ctg=cosine/sine,alpha=theta,beta=90-theta);return result
    if mode=='exact':
        if given['type']=='legs':
            a,b=E.parse(given['a']),E.parse(given['b'])
            if a<=0 or b<=0:return result
            c=E.sqrt((a*a+b*b).as_fraction())
        else:
            c=E.parse(given['c']);leg=E.parse(given['value'])
            if leg<=0 or c<=leg:return result
            other=E.sqrt((c*c-leg*leg).as_fraction());a,b=(leg,other) if given['leg']=='a' else (other,leg)
        sine,cosine=a/c,b/c;theta=angle(sine,cosine);result.update(possible='yes',a=a,b=b,c=c,sin=sine,cos=cosine,tg=a/b,ctg=b/a,alpha=theta,beta=90-theta);return result
    theta=Q(given['alpha']);length=Q(given['value'])
    if not 0<theta<90 or length<=0:return result
    rad=math.radians(float(theta));sine,cosine=math.sin(rad),math.cos(rad)
    if given['type']=='angle_hyp':c=float(length);a=c*sine;b=c*cosine
    elif given['leg']=='a':a=float(length);c=a/sine;b=c*cosine
    else:b=float(length);c=b/cosine;a=c*sine
    result.update(possible='yes',a=rounded(a,3),b=rounded(b,3),c=rounded(c,3),sin=rounded(sine,4),cos=rounded(cosine,4),tg=rounded(sine/cosine,4),ctg=rounded(cosine/sine,4),alpha=rounded(float(theta),2),beta=rounded(90-float(theta),2));return result

def make(i,j,family):
    variant=10*i+j
    if family=='legs':
        mode='exact';given={'type':'legs','a':str(Q(i+1,j%3+1)),'b':str(Q(j+2,i%3+1))}
        if variant%19==0:given['a']='0'
        elif variant%23==0:given['b']='-1'
    elif family=='hyp_leg':
        mode='exact';c=Q(i+j+4);leg=Q(j+1);given={'type':'hyp_leg','c':str(c),'leg':'a' if j%2==0 else 'b','value':str(c if variant%17==0 else 0 if variant%19==0 else leg)}
    elif family in ('angle_leg','angle_hyp'):
        mode='approx';theta=Q(10+7*i+j%7);given={'type':family,'alpha':str(0 if variant%17==0 else 90 if variant%23==0 else theta),'leg':'a' if j%2==0 else 'b','value':str(Q(i+2,j%3+1))}
    else:
        mode='functions';name=FUNCTIONS[variant%4]
        if variant%11==0:q='0'
        elif variant%13==0:q='1'
        elif variant%17==0:q='-1'
        elif variant%19==0:q='2'
        elif variant%5==0:q='sqrt(2)/2' if i%2 else 'sqrt(3)/2'
        else:q=str(Q(i%4+1,i%4+j+3) if name in ('sin','cos') else Q(i+1,j+1))
        given={'type':'function','function':name,'value':q}
    response={'kind':'right_triangle','mode':mode,'given':given,'precision':{'angles':2,'sides':3,'functions':4}}
    result=calculate(response)
    keys=['alpha','beta',*FUNCTIONS] if mode=='functions' else ['a','b','c','alpha','beta',*FUNCTIONS]
    fields=[{'key':'possible','kind':'choice','label':'Существует острый угол / невырожденный прямоугольный треугольник с этими данными?','options':[{'value':'yes','label':'Да'},{'value':'no','label':'Нет'}]}]
    fields += [{'key':key,'kind':'number','label':('Угол '+key+' в градусах до 0.01°' if key in ('alpha','beta') else 'Сторона '+key+(' до 0.001' if mode=='approx' else ' точно') if key in ('a','b','c') else key+' α'+(' до 0.0001' if mode=='approx' else ' точно'))+'; если невозможны условия, ∅'} for key in keys]
    response['fields']=fields
    if mode=='functions':condition=given['function']+' α='+given['value']
    elif family=='legs':condition='катеты a='+given['a']+', b='+given['b']
    elif family=='hyp_leg':condition='гипотенуза c='+given['c']+', катет '+given['leg']+'='+given['value']
    else:condition='угол α='+given['alpha']+'° и '+('гипотенуза c=' if family=='angle_hyp' else 'катет '+given['leg']+'=')+given['value']
    source={'A':[3,0],'B':[0,4],'C':[0,0]}
    for name,(x,y) in list(source.items()):
        if i%2:x=-x
        for _ in range(j%4):x,y=-y,x
        source[name]=[x,y]
    side_labels={'a':'?','b':'?','c':'?'}
    if family=='legs':side_labels.update(a=given['a'],b=given['b'])
    if family=='hyp_leg':side_labels.update(c=given['c']);side_labels[given['leg']]=given['value']
    if family=='angle_hyp':side_labels['c']=given['value']
    if family=='angle_leg':side_labels[given['leg']]=given['value']
    response['geometryDiagram']={'type':'triangle','points':source,'segments':[{'from':'B','to':'C','label':'a='+side_labels['a']},{'from':'C','to':'A','label':'b='+side_labels['b']},{'from':'A','to':'B','label':'c='+side_labels['c']}],
       'angles':[{'vertex':'C','from':'A','to':'B','label':'90°','right':True},{'vertex':'A','from':'C','to':'B','label':'α'},{'vertex':'B','from':'A','to':'C','label':'β'}], 'notes':['Схема повёрнута/отражена; стороны и углы определяются по меткам, не по масштабу. a напротив α, b напротив β, c — гипотенуза.']}
    prompt='В ABC ∠C=90°, α=∠A, β=∠B. Дано: '+condition+'. '+('Восстанови ВСЕ четыре функции и оба острых угла; масштаб треугольника не задан, длины не запрашиваются.' if mode=='functions' else 'Реши ВЕСЬ треугольник: все три стороны, оба острых угла, затем все четыре функции α.')
    prompt+=' Углы округляй до 0.01°. '+('Стороны округляй до 0.001, функции до 0.0001: это численный режим для произвольного данного угла.' if mode=='approx' else 'Стороны и функции записывай ТОЧНО с sqrt, без округления.')+' Если условия невозможны для невырожденного прямоугольного треугольника/острого угла, выбери «нет» и во ВСЕХ числовых полях запиши ∅.'+f' Вариант №{variant+1}.'
    answer={key:'∅' if value is None else value if isinstance(value,str) else E.format(value) for key,value in result.items()}
    return {'ru':prompt,'en':prompt,'answer':json.dumps(answer,ensure_ascii=False),'response':response,
            'hints':['Сначала проверь положительность длин, что гипотенуза больше катета, а α строго между0°и90°. Для sin/cos острого угла0<значение<1, для tg/ctg значение положительно.',
                     'Пифагор восстанавливает недостающую сторону. Для функций используй sin²+cos²=1 и взаимно обратные tg/ctg; для острого угла выбираются положительные корни.'],
            'solution':['Проверяем допустимость исходных данных для невырожденного прямоугольного треугольника/острого угла: '+result['possible']+'.',
                        'При допустимых длинах применяем Пифагора; при данном угле — определения sin/cos/tg/ctg. По одной функции сначала восстанавливаем положительные sin и cos.',
                        'Вводим весь набор, а не один недостающий элемент. α=atan2(противолежащий,прилежащий), β=90°−α; градусы округляются до требуемой точности.',
                        'Точные корни сохраняются при точном режиме. Численный режим использует отдельно указанное округление всех сторон и функций; невозможные условия дают∅во всех полях.']}
def legs(i,j):return make(i,j,'legs')
def hyp_leg(i,j):return make(i,j,'hyp_leg')
def angle_leg(i,j):return make(i,j,'angle_leg')
def angle_hyp(i,j):return make(i,j,'angle_hyp')
def functions(i,j):return make(i,j,'functions')
def parse(raw,response):
    if not isinstance(raw,str) or not raw or len(raw)>512:raise AnswerError('Заполни все элементы треугольника; предел 512 знаков.')
    def unique(pairs):
        value={}
        for key,item in pairs:
            if key in value:raise AnswerError('Поля ответа не должны повторяться.')
            value[key]=item
        return value
    try:values=json.loads(raw,object_pairs_hook=unique)
    except (ValueError,RecursionError):raise AnswerError('Не удалось прочитать решение треугольника.') from None
    if not isinstance(values,dict) or set(values)!={field['key'] for field in response['fields']}:raise AnswerError('Нужен полный набор заданных полей.')
    result={}
    for field in response['fields']:
        raw=values[field['key']]
        if not isinstance(raw,str) or not raw.strip() or len(raw)>120:raise AnswerError('Каждое поле нужно заполнить точным значением или ∅.')
        if field['kind']=='choice':
            if raw not in ('yes','no'):raise AnswerError('Укажи допустимость условий.')
            result[field['key']]=raw
        else:
            value=None if raw.strip()=='∅' else E.parse(raw)
            if value is not None and not -100000<=value<=100000:raise AnswerError('Значение выходит за допустимые пределы.')
            result[field['key']]=value
    return result
def matches(raw,response,target=None):return False if raw is None else parse(raw,response)==calculate(response)
def describe(raw,response):
    try:
        value=parse(raw,response)
        labels={'possible':'Условия допустимы','a':'Сторона a','b':'Сторона b','c':'Гипотенуза c','alpha':'Угол α','beta':'Угол β','sin':'sin α','cos':'cos α','tg':'tg α','ctg':'ctg α'}
        def display(key, item):
            if item is None:return '∅'
            if key=='possible':return 'Да' if item=='yes' else 'Нет'
            if key in ('alpha','beta') or response['mode']=='approx':
                places=2 if key in ('alpha','beta') else 4 if key in FUNCTIONS else 3
                fraction=item.as_fraction()
                result=format(Decimal(fraction.numerator)/Decimal(fraction.denominator),'.'+str(places)+'f')
                return result+('°' if key in ('alpha','beta') else '')
            return E.format(item)
        return '; '.join(labels[key]+': '+display(key,item) for key,item in value.items())
    except (AnswerError,TypeError,ValueError):return '—'

BODY=material('Восстанавливай весь прямоугольный треугольник и все функции острого угла, сохраняя точные корни и проверяя допустимость данных.',
 ('Для невырожденного прямоугольного треугольника катеты положительны, гипотенуза строго больше каждого, оба оставшихся угла острые и в сумме 90°. Два независимых элемента, из которых хотя бы один длина, определяют его с нужным соответствием.',
  'По двум катетам c=√(a²+b²); по гипотенузе и катету второй равен√(c²−a²). Нулевой или отрицательный подкоренный результат не даёт нужного невырожденного треугольника.',
  'При α напротив a: sinα=a/c, cosα=b/c, tgα=a/b, ctgα=b/a. Угол α восстанавливается из направления(прилежащий,противолежащий); β=90°−α. Нельзя ограничиться одной функцией, если спрашиваются все.',
  'По известному s=sinα получаем cosα=√(1−s²); по cos симметрично. По t=tgα: cosα=1/√(1+t²),sinα=t/√(1+t²). По q=ctgα: sinα=1/√(1+q²),cosα=q/√(1+q²). Положительные корни выбираются потому, что угол острый.',
  'Для острого α значения sin/cos строго между 0 и 1, tg/ctg положительны. Нулевые/отрицательные или граничные sin/cos не удовлетворяют условию, хотя для других углов некоторые функции определены.',
  'Точный режим сохраняет дроби и sqrt. При произвольном данном угле используется объявленный численный режим: стороны до 0.001, функции до 0.0001, углы до 0.01°. Не смешивай необъявленное округление с точной проверкой.'),
 (('Катеты1и2: реши весь треугольник.',
   'c=√5. sinα=1/√5=√5/5, cosα=2√5/5.',
   'tgα=1/2,ctgα=2. α≈26.57°,β≈63.43°.',
   'Все стороны и функции точные; округлены только углы по объявленному правилу.'),
  ('sinα=1/3, α острый: восстанови функции.',
   'cosα=√(1−1/9)=2√2/3, выбираем положительный корень.',
   'tgα=1/(2√2)=√2/4,ctgα=2√2.',
   'α≈19.47°,β≈70.53°. Значениеsinα=1для острого угла было бы недопустимо.'),
  ('α=37°,c=10: численный режим.',
   'a=10sin37°≈6.018,b=10cos37°≈7.986,β=53°.',
   'sinα≈0.6018,cosα≈0.7986,tgα≈0.7536,ctgα≈1.3270.',
   'Именно объявленная точность сторон/функций делает ответ проверяемым; это не точные радикальные значения.')),
 (('Округляю√5в точной стороне.','Вводиsqrt(5), округление здесь только для градусов.'),('Беру отрицательный кореньcosдля острогоα.','Все четыре функции острого угла положительны.'),('По одной функции восстанавливаю абсолютные длины.','Без масштаба длины не определены; восстанавливаются функции и углы.')),
 (('c=a>0 даёт невырожденный треугольник?','Нет, второй катет0.'),('sinα=0при остромα допустим?','Нет.'),('tgαиctgαкак связаны?','Взаимно обратны.')))
TOPICS=[{'id':TOPIC_ID,'grade':8,'section':'Полное решение прямоугольного треугольника','title':'Все стороны, углы и функции: точные корни и численный режим','description':BODY['intro'],'formula':r'$c^2=a^2+b^2,\quad\alpha+\beta=90^\circ$','lesson':BODY,'order':415,'sat':'','satReady':False,'prerequisites':['g8-geometry-concepts-trig']}]
FAMILIES={TOPIC_ID:(legs,hyp_leg,angle_leg,angle_hyp,functions)}
LEVELS_BY_TOPIC={TOPIC_ID:('hard','hard','hard','hard','hard')}
GOAL_EVIDENCE=[{'subject':'geometry','code':code,'topic':TOPIC_ID,'status':'F','evidence':text} for code,text in (
 ('8.1.3.8','По двум катетам, гипотенузе+катету, произвольному острому углу+катету/гипотенузе вводятся ВСЕ три стороны, оба острых угла и четыре функции. Точные иррациональные стороны сохраняются; для произвольных углов явно задан численный режим. Невозможные/вырожденные данные проверяются.'),
 ('8.1.3.24','По любой одной sin/cos/tg/ctg острого угла самостоятельно вводятся все четыре функции и оба угла, включая точные иррациональные случаи, обратные отношения и недопустимые значения. Масштаб без длины не выдумывается.'))]
