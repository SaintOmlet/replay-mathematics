"""Author the relations from a geometric story before solving its triangle."""
import json
from itertools import permutations
from . import exact_radicals as E
from .radical_polynomials import polynomial,proportional
from .curriculum_extensions import material
from .grading import AnswerError

TOPIC_ID='g9-authored-triangle-text-models';LEGACY_LESSONS={}
SPECIAL={30:('1/2','sqrt(3)/2'),45:('sqrt(2)/2','sqrt(2)/2'),60:('sqrt(3)/2','1/2'),90:('1','0'),120:('sqrt(3)/2','-1/2')}
MODES=('river','roads','survey')
def trig(angle):return tuple(E.parse(value) for value in SPECIAL[angle])
def field(key,label,kind='expression'):return {'key':key,'label':label,'kind':kind}
def choice(key,label,options):return dict(field(key,label,'choice'),options=[{'value':a,'label':b} for a,b in options])
def fields():
    return [field('model1','Первая связь модели: левая часть = 0'),field('model2','Вторая связь модели: левая часть = 0'),
            field('x','Найденное x — точно','number'),field('y','Найденное y — точно','number'),
            choice('domainX','Физическая область x',[('positive','x>0'),('baseline','0<x<длины базового отрезка'),('all','Любое действительное x')]),
            choice('domainY','Физическая область y',[('positive','y>0'),('all','Любое действительное y')]),
            choice('unitX','Единица x',[('m','м'),('m2','м²'),('degrees','градусы')]),
            choice('unitY','Единица y',[('m','м'),('m2','м²'),('degrees','градусы')]),
            choice('method','Основная теорема или отношение',[('tangent','Тангенс в прямоугольных треугольниках'),('sine','Теорема синусов'),('cosine','Теорема косинусов и формула площади')])]
def source(response):
    if not isinstance(response,dict) or response.get('kind')!='triangle_model' or response.get('fields')!=fields():raise AnswerError('Неизвестный формат геометрической модели.')
    g=response.get('given')
    if not isinstance(g,dict) or set(g)!={'mode','p','q'} or g.get('mode') not in MODES or any(type(g[key]) is not int or not 0<=g[key]<=9 for key in ('p','q')):raise AnswerError('Неизвестные исходные данные задачи.')
    return g['mode'],g['p'],g['q']
def relations(mode,i,j):
    L=20+10*i+j
    if mode=='river':
        alpha,beta=(30,45,60)[i%3],(30,45,60)[j%3];sa,ca=trig(alpha);sb,cb=trig(beta);ta,tb=sa/ca,sb/cb
        x=L*tb/(ta+tb);y=ta*x
        models=[f'y-({ta})*x',f'y+({tb})*x-({L*tb})']
        text=f'На прямом берегу реки отмечены A и B, AB={L} м. Дерево T находится на другом берегу; основание H перпендикуляра из T лежит СТРОГО между A и B. Угол TAB={alpha}°, угол TBA={beta}°. x — расстояние AH, y — ширина реки TH. Найди x и y, сначала самостоятельно составив две связи из углов наблюдения.'
        return text,models,x,y,'baseline','m','tangent'
    if mode=='roads':
        a,b=8+i,13+j;angle=(60,90,120)[(i+j)%3];sine,cosine=trig(angle)
        square=E.rational(a*a+b*b)-2*a*b*cosine;x=E.sqrt(square.as_fraction());y=a*b*sine/2
        models=[f'x^2-({square})',f'2*y-({a*b*sine})']
        text=f'От развилки O идут две прямые дороги под углом {angle}°. Пункты A и B расположены на этих дорогах на расстояниях OA={a} м и OB={b} м. x — длина прямого соединения A с B, y — площадь участка OAB. Составь две связи, затем найди x и y.'
        return text,models,x,y,'positive','m2','cosine'
    alpha,beta=((30,30),(30,60),(45,45),(60,30),(60,60))[(i+j)%5];gamma=180-alpha-beta;sa,_=trig(alpha);sb,_=trig(beta);sg,_=trig(gamma)
    x=L*sb/sg;y=L*sa/sg
    models=[f'({sb})*y-({sa})*x',f'({sg})*x-({L*sb})']
    text=f'Геодезисты измерили базовый отрезок AB={L} м. Недоступная точка T и точки A,B образуют треугольник; угол TAB={alpha}°, угол TBA={beta}°. x — расстояние AT, y — расстояние BT. Составь две независимые связи по теореме синусов, исключив дроби с x или y в знаменателе; затем найди оба расстояния.'
    return text,models,x,y,'positive','m','sine'
def expected(response):
    mode,i,j=source(response);_,models,x,y,domain,unit,method=relations(mode,i,j)
    return dict(model1=models[0],model2=models[1],x=str(x),y=str(y),domainX=domain,domainY='positive',unitX='m',unitY=unit,method=method)
def parse(raw,response):
    source(response)
    if not isinstance(raw,str) or not raw.strip() or len(raw)>4096:raise AnswerError('Заполни все поля модели, до4096 знаков вместе.')
    def unique(pairs):
        value=dict(pairs)
        if len(value)!=len(pairs):raise AnswerError('Поля не должны повторяться.')
        return value
    try:values=json.loads(raw,object_pairs_hook=unique)
    except (ValueError,RecursionError):raise AnswerError('Проверь формат модели.') from None
    schema=fields()
    if not isinstance(values,dict) or set(values)!={f['key'] for f in schema}:raise AnswerError('Нужны все связи, оба ответа, области и единицы.')
    result={}
    for f in schema:
        key=f['key'];value=values[key]
        if not isinstance(value,str) or not value.strip() or len(value)>160:raise AnswerError('Каждое поле — строка до160 знаков.')
        if f['kind']=='expression':result[key]=polynomial(value)
        elif f['kind']=='number':result[key]=E.parse(value)
        else:
            if value not in {item['value'] for item in f['options']}:raise AnswerError('Выбери вариант из списка.')
            result[key]=value
    return values,result
def matches(raw,response,target=None):
    if raw is None:return False
    _,actual=parse(raw,response);wanted=expected(response);_,goal=parse(json.dumps(wanted),response)
    if any(actual[key]!=goal[key] for key in actual if key not in ('model1','model2')):return False
    return any(all(proportional(actual[a],goal[b]) for a,b in zip(('model1','model2'),order)) for order in permutations(('model1','model2')))
def describe(raw,response):
    if raw is None:return '—'
    try:
        values,_=parse(raw,response)
        return '; '.join(f['label']+': '+(next(option['label'] for option in f['options'] if option['value']==values[f['key']]) if f['kind']=='choice' else values[f['key']]) for f in fields())
    except (AnswerError,ValueError,TypeError):return '—'
def task(i,j,mode):
    text,models,x,y,_,_,_=relations(mode,i,j);response={'kind':'triangle_model','given':{'mode':mode,'p':i,'q':j},'fields':fields()};answer=expected(response)
    return {'ru':text+' В моделях вводи только левую часть, справа уже0. Уравнения можно переставить или умножить на ненулевую числовую константу, включая sqrt. Нужны именно связи из условия, а не два уравнения вида x=готовый ответ,y=готовый ответ. Корни и дроби вводи точно.','en':text,'response':response,'answer':json.dumps(answer,ensure_ascii=False),
            'hints':['Выдели известный базовый отрезок и явно заданные углы. x,y уже определены в условии: не меняй их смысл.','В задаче о реке работай с двумя прямоугольными треугольниками. Для дорог используй косинусы; для двух наблюдаемых углов — синусы.','Укажи область исходного геометрического смысла, а не множество уже найденных ответов. Длину и площадь измеряют в разных единицах.'],
            'solution':['Из геометрии условия получаем две независимые связи: '+models[0]+'=0; '+models[1]+'=0.','Решая их в указанной физической области, получаем x='+str(x)+', y='+str(y)+'.','Оба результата положительны; для реки основание H строго внутри AB. В задаче о дорогах y — площадь в м², в остальных y — длина в м.']}
def river(i,j):return task(i,j,'river')
def roads(i,j):return task(i,j,'roads')
def survey(i,j):return task(i,j,'survey')
BODY=material('Сначала составь связи из описания измерений, затем реши их и проверь физический смысл.',
 ('Река: обозначив AH=x, TH=y, получаем tanα=y/x, tanβ=y/(AB−x). После освобождения от знаменателей сохраняются 0<x<AB,y>0.',
  'Две дороги: по косинусам AB²=OA²+OB²−2·OA·OB·cos∠O; площадь OAB=OA·OB·sin∠O/2. Длина положительна, поэтому отрицательная ветвь квадратного уравнения не подходит.',
  'Два угла наблюдения: сначала γ=180°−α−β. При AT=x,BT=y верно x/sinβ=y/sinα=AB/sinγ. Укажи две независимые связи; не потеряй соответствие стороны и противолежащего угла.',
  'Модели проверяются как точные многочлены от x,y с коэффициентами, содержащими квадратные корни. Перестановка уравнений и ненулевой постоянный множитель допустимы; подмена исходных связей уже вычисленными ответами не принимается.'),
 (('Река: AB=20, α=β=45°.','y−x=0; y+x−20=0.','Сумма уравнений даёт2y=20, затемx=10.','x=y=10м, 0<x<20.'),
  ('Дороги по10м под60°.','x²−100=0;2y−50sqrt(3)=0.','Берём положительный корень x=10.','y=25sqrt(3)м².'),
  ('AB=20, углы30° и60°.','γ=90°; x против60°, y против30°.','x=10sqrt(3),y=10.','Нельзя поменять эти длины местами.')),
 (('Сразу пишу x−готовый ответ=0.','Нужны две независимые связи из углов и измерений.'),('Пишу отрицательную длину.','Проверяй исходную физическую область.'),('Измеряю площадь в метрах.','Единица площади — м².')),
 (('Отрицательный корень длины допустим?','Нет.'),('В теореме синусов x делится на синус какого угла?','Противолежащего стороне x.')))
TOPICS=[{'id':TOPIC_ID,'grade':9,'section':'Прикладная геометрия','title':'От текста измерений к своей модели','description':BODY['intro'],'formula':'','lesson':BODY,'order':375,'sat':'','satReady':False,'prerequisites':['g9-complete-arbitrary-triangle-solutions']}]
FAMILIES={TOPIC_ID:(river,roads,survey)}
LEVELS_BY_TOPIC={TOPIC_ID:('hard',)*3}
GOAL_EVIDENCE=[{'subject':'geometry','code':'9.1.3.10','topic':TOPIC_ID,'status':'F','evidence':'Полное решение SSS/SAS/ASA/SSA, включая0/1/2ветви, дополнено собственной моделью прикладных измерений из текста без готовой ABCсистемы: река, соединение дорог и геодезия. Ученик вводит две независимые исходные связи с точными радикальными коэффициентами, оба решения, теорему, физические области и разные единицы длины/площади. Модель сравнивается точными коэффициентами, а не числовыми пробами или строкой эталона; уже решённые x=число,y=число не заменяют исходные связи.'}]
