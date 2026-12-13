"""All branches of bounded SSS/SAS/ASA/SSA triangle reconstruction."""
import json
import math
from decimal import Decimal, ROUND_HALF_UP
from fractions import Fraction as Q

from . import exact_radicals as E
from .curriculum_extensions import material
from .grading import AnswerError

TOPIC_ID='g9-complete-arbitrary-triangle-solutions';LEGACY_LESSONS={}
KEYS=('a','b','c','A','B','C','S','R','r')
MODES={'SSS':{'a','b','c'},'SAS':{'b','c','A'},'ASA':{'a','A','B'},'SSA':{'a','b','A'}}
PRECISION={'lengths':3,'area':3,'angles':2}
SPECIAL={30:('1/2','sqrt(3)/2'),45:('sqrt(2)/2','sqrt(2)/2'),60:('sqrt(3)/2','1/2'),90:('1','0'),120:('sqrt(3)/2','-1/2'),135:('sqrt(2)/2','-sqrt(2)/2'),150:('1/2','-sqrt(3)/2')}
def exact_float(value):
    low,high=E.bounds(value,bits=80);return float((low+high)/2)
def rounded(value,places):return Q(Decimal(str(value)).quantize(Decimal(1).scaleb(-places),rounding=ROUND_HALF_UP))
def source(response):
    if not isinstance(response,dict) or response.get('kind')!='triangle_solver' or response.get('precision')!=PRECISION:raise AnswerError('Неизвестный формат решения треугольника.')
    given=response.get('given')
    if not isinstance(given,dict) or not isinstance(given.get('mode'),str) or given['mode'] not in MODES:raise AnswerError('Неизвестные исходные данные треугольника.')
    mode=given['mode']
    if set(given)!={'mode'}|MODES[mode]:raise AnswerError('Нужен точно указанный набор сторон и углов.')
    result={}
    for key in MODES[mode]:
        raw=given[key]
        if not isinstance(raw,str) or not raw.strip() or len(raw)>80:raise AnswerError('Проверь исходное число.')
        value=E.parse(raw).as_fraction()
        if abs(value)>10000:raise AnswerError('Исходные величины должны быть в пределах 10000.')
        result[key]=value
    if mode=='SSA' and 0<result['A']<180 and result['A'] not in SPECIAL:raise AnswerError('В этом наборе SSA точная классификация использует углы 30,45,60,90,120,135,150°. Прочие углы не заявлены.')
    return mode,result
def complete(a,b,c):
    if min(a,b,c)<=0 or a+b<=c or a+c<=b or b+c<=a:return None
    # Coordinate height avoids acos cancellation near 0/180 degrees.
    x=(b*b+c*c-a*a)/(2*c);square=(b-x)*(b+x)
    if square<=0:raise AnswerError('Слишком близкая к вырожденной численная конфигурация.')
    y=math.sqrt(square);A=math.degrees(math.atan2(y,x));B=math.degrees(math.atan2(y,c-x));C=180-A-B
    S=c*y/2;p=(a+b+c)/2
    return {'a':a,'b':b,'c':c,'A':A,'B':B,'C':C,'S':S,'R':a*b*c/(4*S),'r':S/p}
def solutions(response):
    mode,g=source(response);method='cosine' if mode in ('SSS','SAS') else 'sine';branches=[]
    if any(value<=0 for value in g.values()) or any(g[key]>=180 for key in ('A','B') if key in g):return method,[]
    if mode=='SSS':
        a,b,c=(g[key] for key in ('a','b','c'))
        if a+b<=c or a+c<=b or b+c<=a:return method,[]
        branches=[complete(float(a),float(b),float(c))]
    elif mode=='SAS':
        b,c,A=(float(g[key]) for key in ('b','c','A'));a=math.sqrt((b-c)**2+4*b*c*math.sin(math.radians(A)/2)**2);branches=[complete(a,b,c)]
    elif mode=='ASA':
        if g['A']+g['B']>=180:return method,[]
        a,A,B=(float(g[key]) for key in ('a','A','B'));C=180-A-B;b=a*math.sin(math.radians(B))/math.sin(math.radians(A));c=a*math.sin(math.radians(C))/math.sin(math.radians(A));branches=[complete(a,b,c)]
    else:
        a,b=g['a'],g['b'];sine,cosine=(E.parse(value) for value in SPECIAL[g['A']]);discriminant=E.rational(a*a)-b*b*sine*sine
        if discriminant<0:return method,[]
        root=E.sqrt(discriminant.as_fraction());base=b*cosine
        candidates=[base+root] if discriminant==0 else [base-root,base+root]
        for c in candidates:
            if c>0:
                branch=complete(float(a),float(b),exact_float(c))
                if branch is not None:branches.append(branch)
    if any(branch is None for branch in branches):return method,[]
    return method,sorted(branches,key=lambda item:item['B'])
def calculate(response):
    method,branches=solutions(response)
    return {'count':str(len(branches)),'method':method,'solutions':[{key:str(rounded(branch[key],2 if key in ('A','B','C') else 3)) for key in KEYS} for branch in branches]}
def parse(raw,response):
    source(response)
    if not isinstance(raw,str) or not raw.strip() or len(raw)>4096:raise AnswerError('Заполни решение треугольника; предел 4096 знаков.')
    def unique(pairs):
        result=dict(pairs)
        if len(result)!=len(pairs):raise AnswerError('Поля ответа не должны повторяться.')
        return result
    try:values=json.loads(raw,object_pairs_hook=unique)
    except (ValueError,RecursionError):raise AnswerError('Не удалось прочитать ветви решения.') from None
    if not isinstance(values,dict) or set(values)!={'count','method','solutions'} or values.get('count') not in ('0','1','2') or values.get('method') not in ('sine','cosine'):raise AnswerError('Укажи число решений и выбранную теорему.')
    branches=values['solutions']
    if not isinstance(branches,list) or len(branches)!=int(values['count']) or len(branches)>2:raise AnswerError('Число заполненных ветвей должно совпадать с числом решений.')
    parsed=[]
    for branch in branches:
        if not isinstance(branch,dict) or set(branch)!=set(KEYS):raise AnswerError('В каждой ветви нужны все три стороны, три угла, S, R и r.')
        row={}
        for key,raw_value in branch.items():
            if not isinstance(raw_value,str) or not raw_value.strip() or len(raw_value)>160:raise AnswerError('Каждый элемент вводится отдельным числом.')
            number=E.parse(raw_value).as_fraction()
            if not 0<=number<=1000000:raise AnswerError('Элементы решения должны быть в пределах от 0 до 1000000.')
            row[key]=number
        parsed.append(row)
    return {'count':values['count'],'method':values['method'],'solutions':parsed}
def matches(raw,response,target=None):
    if raw is None:return False
    actual=parse(raw,response);expected=calculate(response)
    expected['solutions']=[{key:Q(value) for key,value in branch.items()} for branch in expected['solutions']]
    return actual==expected
def describe(raw,response):
    if raw is None:return '—'
    try:
        values=parse(raw,response)
        labels={'a':'Сторона a','b':'Сторона b','c':'Сторона c','A':'Угол A','B':'Угол B','C':'Угол C','S':'Площадь S','R':'Описанный радиус R','r':'Вписанный радиус r'}
        rows=[]
        for index,row in enumerate(values['solutions'],1):
            elements=[]
            for key,value in row.items():
                places=2 if key in ('A','B','C') else 3
                decimal=format(Decimal(value.numerator)/Decimal(value.denominator),'.'+str(places)+'f')
                elements.append(labels[key]+'='+decimal+('°' if places==2 else ''))
            rows.append('Ветвь '+str(index)+': '+', '.join(elements))
        return 'Решений: '+values['count']+'; '+{'sine':'теорема синусов','cosine':'теорема косинусов'}[values['method']]+(' | '+' | '.join(rows) if rows else '')
    except (AnswerError,TypeError,ValueError):return '—'
def make(i,j,family):
    variant=10*i+j;mode={'sss':'SSS','sas':'SAS','asa':'ASA','ssa':'SSA','ssa_boundary':'SSA','survey_sas':'SAS','survey_asa':'ASA'}[family]
    if mode=='SSS':
        a=Q(i+2);b=Q(j+3);c=max(a,b)-Q(1,2)
        if variant%17==0:c=a+b
        g={'a':a,'b':b,'c':c}
    elif mode=='SAS':g={'b':Q(i+2,2),'c':Q(j+3,2),'A':Q(20+5*i+j)}
    elif mode=='ASA':g={'a':Q(i+3,2),'A':Q(15+3*i),'B':Q(20+7*j)}
    elif family=='ssa_boundary':
        b=Q(i+3);angle=(30,30,90,120,30,30,30,90,120,150)[j]
        a=(b/2,b,b,b,b/2-Q(1,10),b/2+Q(1,10),b+Q(1,10),b+Q(1,10),b+Q(1,10),b+Q(1,10))[j]
        g={'a':a,'b':b,'A':Q(angle)}
    else:g={'a':Q(i+2,2),'b':Q(j+4,2),'A':Q((30,45,60)[variant%3])}
    given={'mode':mode,**{key:str(value) for key,value in g.items()}}
    response={'kind':'triangle_solver','given':given,'precision':dict(PRECISION)};answer=calculate(response)
    condition=', '.join(key+'='+str(value)+('°' if key.isupper() else ' м') for key,value in g.items())
    if family=='survey_sas':context='Съёмка берега: от поста A до двух ориентиров B и C известны расстояния c=AB и b=AC и угол BAC. Нужно найти расстояние между ориентирами и все элементы модели ABC. '
    elif family=='survey_asa':context='Геодезическая съёмка: доступна базовая линия BC=a; из измерений известны углы BAC и ABC. Нужно восстановить положение недоступной точки A относительно базы — обе дистанции, все углы и метрические элементы ABC. '
    elif family=='ssa_boundary':context='Проверь границу неоднозначного случая: равенство высоте и равенство сторон могут давать касание или вырождение. '
    else:context='Реши весь треугольник ABC. '
    prompt=context+'Сторона a=BC лежит напротив A, b=CA напротив B, c=AB напротив C. Дано: '+condition+'. Сам выбери теорему, укажи число невырожденных решений и для КАЖДОГО запиши a,b,c,A,B,C,S,R,r. Ветви располагай по возрастанию угла B (малый B первым). Все длины и радиусы округляй до 0.001 м, S до 0.001 м², углы до 0.01°. Считай без промежуточного округления; известные элементы тоже повтори в ответе. При 0 решениях ветвей нет.'
    solution=['Проверяем положительность данных, сумму известных углов и строгие неравенства. SSS/SAS требуют косинусов; ASA/SSA — синусов. Неоднозначность SSA нельзя разрешить одним arcsin.','В SSA пересечение луча с окружностью даёт c=b cosA±√(a²−b²sin²A). Отрицательный дискриминант — 0 решений; нулевой — одна возможная ветвь; каждый c≤0 исключается как вырождение. Для тупого A противоположная сторона должна быть достаточно большой.','Для каждой допустимой ветви восстанавливаем остальные углы по геометрии и проверяем A+B+C=180°. S=bc sinA/2, R=abc/(4S), r=2S/(a+b+c).','Сортируем по B, затем округляем каждый элемент отдельно. Итог: '+json.dumps(answer,ensure_ascii=False)+'.']
    return {'ru':prompt,'en':prompt,'response':response,'answer':json.dumps(answer,separators=(',',':')),'hints':['Рисунок по масштабу не определяет единственную ветвь SSA. Проверь обе возможности.','При данном тупом угле противолежащая сторона — наибольшая. Нулевые углы и стороны не считаются треугольником.'],'solution':solution}
def sss(i,j):return make(i,j,'sss')
def sas(i,j):return make(i,j,'sas')
def asa(i,j):return make(i,j,'asa')
def ssa(i,j):return make(i,j,'ssa')
def ssa_boundary(i,j):return make(i,j,'ssa_boundary')
def survey_sas(i,j):return make(i,j,'survey_sas')
def survey_asa(i,j):return make(i,j,'survey_asa')
BODY=material('Решить треугольник — восстановить все его элементы и не потерять допустимые ветви. Условие SSA иногда задаёт два различных треугольника.',
 ('Обозначения фиксированы: a=BC напротив A, b=CA напротив B, c=AB напротив C. Сначала проверяют положительность длин и углов; A+B+C=180°, каждое неравенство треугольника строгое.',
  'SSS: cosA=(b²+c²−a²)/(2bc), затем аналогично другие углы. SAS: a²=b²+c²−2bc cosA. Эти исходные данные задают не более одного треугольника. ASA: C=180°−A−B, b=a sinB/sinA, c=a sinC/sinA.',
  'SSA: a,b,A. По синусам sinB=b sinA/a. Если это число больше 1 — решений нет. Иначе надо рассмотреть B₁=arcsin(...), B₂=180°−B₁ и исключить ветви с A+B≥180°. При sinB=1 обе записи совпадают: это одна ветвь.',
  'Точная проверка числа ветвей в учебной сетке SSA использует A=30,45,60,90,120,135,150°. Можно также вывести c=b cosA±√(a²−b²sin²A): учитываются все положительные c, повторный корень берётся один раз. При a=b и остром A одна из алгебраических ветвей c=0 недопустима.',
  'При остром A сравни a с h=b sinA: a<h — 0; a=h — 1; h<a<b — 2; a≥b — 1. При A≥90° нужно a>b, иначе ни одной невырожденной ветви. Эти правила требуют строгого различения равенства и неравенства.',
  'После сторон и углов S=bc sinA/2, R=abc/(4S), r=2S/(a+b+c). Все числа в каждой ветви относятся к одному треугольнику. Порядок ветвей фиксирован возрастанием B; округление делается в самом конце, независимо для каждого угла.',
  'Прикладные задания здесь дают готовую геометрическую модель ABC: ученик выбирает теорему и решает её полностью. Свободное построение математической модели по произвольному тексту этим форматом не проверяется. Численный режим округляет длины, площадь и радиусы до 0.001, углы до 0.01°.'),
 (('SSA: a=5,b=8,A=30°. Сколько решений?','h=8·sin30°=4<5<8: две ветви. sinB=4/5.','B₁≈53.13°, C₁≈96.87°; B₂≈126.87°, C₂≈23.13°. c₁=4sqrt(3)+3≈9.928, c₂=4sqrt(3)−3≈3.928.','У первой ветви S=2c₁≈19.856, R=5, r≈1.732; у второй S≈7.856, R=5, r≈0.928. В поле B первой ветви пишем меньший угол.'),
  ('SSA: b=8,A=30°, сравним a=3,4,8.','Высота h=4. При a=3<h луч не пересекает окружность: 0 решений.','При a=4=h касание даёт единственный треугольник B=90°,C=60°,c=4sqrt(3).','При a=8=b корень c=0 исключаем, остаётся c=8sqrt(3), B=30°, C=120°: 1 решение.'),
  ('Длины b=4,c=5 и угол между ними A=60°.','Косинусы: a²=16+25−40·1/2=21, a=sqrt(21)≈4.583.','S=4·5·sin60°/2=5sqrt(3)≈8.660. R=sqrt(7)≈2.646, r=10sqrt(3)/(9+sqrt(21))≈1.275.','Весь треугольник: A=60°,B≈49.11°,C≈70.89°. Отдельные данные не заменяют полного ответа.'),
  ('BC=6 м, A=40°,B=65°: модель геодезической съёмки.','C=75°. Теорема синусов: b=6sin65°/sin40°≈8.460, c=6sin75°/sin40°≈9.016.','Площадь S=bc sin40°/2≈24.515 м²; R=6/(2sin40°)≈4.667 м.','Радиус r=2S/(a+b+c)≈2.088 м. Проверяется решение данной модели, не свободный перевод текста в неё.')),
 (('Пишу только arcsin для B.','У того же синуса есть второй угол 180°−B.'),('Засчитываю a=b при тупом A.','Тупой угол должен лежать напротив строго наибольшей стороны.'),('Исправляю округлённый C ради суммы 180°.','Каждый угол округляется из собственного неокруглённого значения; округлённая сумма может отличаться на 0.01°.')),
 (('SSA всегда два решения?','Нет: 0,1 или2 после проверки всех ветвей.'),('Можно ли считать c=0 третьим решением?','Нет, вырожденные конфигурации исключаются.'),('По каким данным естественно выбрать косинусы?','SSS или SAS: три стороны либо две стороны и угол между ними.')))
TOPICS=[{'id':TOPIC_ID,'grade':9,'section':'Решение треугольников','title':'Весь треугольник и все ветви SSA','description':BODY['intro'],'formula':r'$a^2=b^2+c^2-2bc\cos A,\quad a/\sin A=b/\sin B$','lesson':BODY,'order':430,'sat':'','satReady':False,'prerequisites':['g9-arbitrary-triangle-circle-metrics']}]
FAMILIES={TOPIC_ID:(sss,sas,asa,ssa,ssa_boundary,survey_sas,survey_asa)}
LEVELS_BY_TOPIC={TOPIC_ID:('hard',)*7}
GOAL_EVIDENCE=[{'subject':'geometry','code':'9.1.3.10','topic':TOPIC_ID,'status':'P','evidence':'Полный составной ввод всех сторон, углов, площади и двух радиусов для SSS/SAS/ASA/SSA, включая 0/1/2 ветви, касания и вырожденные границы; самостоятельный выбор синусов/косинусов. Прикладные задачи имеют готовую модель ABC; свободное составление математической модели по тексту остаётся открытым.'}]
