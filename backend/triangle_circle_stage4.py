"""Exact area, incircle and circumcircle metrics for non-special triangles."""
import json
from fractions import Fraction as Q

from . import exact_radicals as E
from .curriculum_extensions import material
from .grading import AnswerError

TOPIC_ID='g9-arbitrary-triangle-circle-metrics'
LEGACY_LESSONS={}
MODES={'SSS':{'a','b','c'},'area':{'a','b','c','S'},'inradius':{'a','b','c','r'},'inscribed':{'A','B','C','R'},'tangential_area':{'n','P','r'},'tangential_radius':{'n','P','S'}}
SINES={30:'1/2',45:'sqrt(2)/2',60:'sqrt(3)/2',75:'(sqrt(6)+sqrt(2))/4',90:'1',105:'(sqrt(6)+sqrt(2))/4',120:'sqrt(3)/2'}
def text(value):return '∅' if value is None else value if isinstance(value,str) else E.format(value).replace(' ','')
def fields(mode):
    keys=('P','S','r') if mode.startswith('tangential') else ('p','S','R','r')
    result=[] if mode.startswith('tangential') else [{'key':'possible','kind':'choice','label':'Совместимы ли данные с невырожденным треугольником?','options':[{'value':'yes','label':'Да'},{'value':'no','label':'Нет'}]}]
    return result+[{'key':key,'kind':'number','label':{'p':'Полупериметр p','P':'Периметр P','S':'Площадь S','R':'Радиус описанной окружности R','r':'Радиус вписанной окружности r'}[key]+' точно; при невозможности ∅'} for key in keys]
def source(response):
    if not isinstance(response,dict) or response.get('kind')!='triangle_metrics':raise AnswerError('Неизвестный формат метрических элементов.')
    given=response.get('given')
    if not isinstance(given,dict) or not isinstance(given.get('mode'),str) or given['mode'] not in MODES:raise AnswerError('Неизвестные исходные данные.')
    mode=given['mode']
    if set(given)!={'mode'}|MODES[mode]:raise AnswerError('Нужен точно заданный набор исходных элементов.')
    result={}
    for key in MODES[mode]:
        item=given[key]
        if not isinstance(item,str) or not item or len(item)>120:raise AnswerError('Проверь формат исходных величин.')
        number=E.parse(item)
        if not -1000000<=number<=1000000:raise AnswerError('Исходные величины вне учебного диапазона.')
        result[key]=number
    if mode.startswith('tangential'):
        n=result['n'].as_fraction()
        if n.denominator!=1 or not 4<=n<=20 or any(result[key]<=0 for key in MODES[mode]-{'n'}):raise AnswerError('Проверь данные существующего описанного многоугольника.')
    if response.get('fields')!=fields(mode):raise AnswerError('Неизвестный состав полей ответа.')
    return mode,result
def calculate(response):
    mode,g=source(response)
    if mode.startswith('tangential'):
        P=g['P'];r=g['r'] if mode=='tangential_area' else 2*g['S']/P
        return {'P':P,'S':P*r/2,'r':r}
    empty={'possible':'no','p':None,'S':None,'R':None,'r':None}
    if mode=='inscribed':
        angles=[g[key].as_fraction() for key in ('A','B','C')]
        if any(angle<=0 for angle in angles) or sum(angles)!=180 or g['R']<=0:return empty
        if any(angle not in SINES for angle in angles):raise AnswerError('В точном угловом режиме используй углы учебного набора.')
        a,b,c=[2*g['R']*E.parse(SINES[angle]) for angle in angles]
        S=a*b*c/(4*g['R']);p=(a+b+c)/2
    else:
        a,b,c=[g[key] for key in ('a','b','c')]
        if min(a,b,c)<=0 or a+b<=c or b+c<=a or c+a<=b:return empty
        p=(a+b+c)/2;square=p*(p-a)*(p-b)*(p-c)
        if not square.is_rational:raise AnswerError('В этом точном наборе квадрат площади должен быть рациональным.')
        S=E.sqrt(square.as_fraction())
        if mode=='area' and g['S']!=S or mode=='inradius' and g['r']*p!=S:return empty
    return {'possible':'yes','p':p,'S':S,'R':a*b*c/(4*S),'r':S/p}
def parse(raw,response):
    mode,_=source(response)
    if not isinstance(raw,str) or not raw.strip() or len(raw)>512:raise AnswerError('Заполни все метрические элементы; предел 512 знаков.')
    def unique(pairs):
        result=dict(pairs)
        if len(result)!=len(pairs):raise AnswerError('Поля ответа не должны повторяться.')
        return result
    try:values=json.loads(raw,object_pairs_hook=unique)
    except (ValueError,RecursionError):raise AnswerError('Не удалось прочитать набор элементов.') from None
    if not isinstance(values,dict) or set(values)!={field['key'] for field in fields(mode)}:raise AnswerError('Введи ровно все указанные поля.')
    result={}
    for key,value in values.items():
        if not isinstance(value,str) or not value.strip() or len(value)>160:raise AnswerError('Каждое значение — число, точный корень или ∅.')
        if key=='possible':
            if value not in ('yes','no'):raise AnswerError('Выбери да или нет.')
            result[key]=value
        else:
            number=None if value.strip()=='∅' else E.parse(value)
            if number is not None and not -1000000<=number<=1000000:raise AnswerError('Число вне диапазона задания.')
            result[key]=number
    return result
def matches(raw,response,target=None):return False if raw is None else parse(raw,response)==calculate(response)
def describe(raw,response):
    if raw is None:return '—'
    try:
        labels={'possible':'Совместимость данных','p':'Полупериметр p','P':'Периметр P','S':'Площадь S','R':'Описанный радиус R','r':'Вписанный радиус r'}
        return '; '.join(labels[key]+': '+({'yes':'да','no':'нет'}[value] if key=='possible' else text(value)) for key,value in parse(raw,response).items())
    except (AnswerError,TypeError,ValueError):return '—'
def make(i,j,mode):
    variant=10*i+j;a=Q(i+2);b=Q(j+3);c=max(a,b)-1
    p=(a+b+c)/2;S=E.sqrt(p*(p-a)*(p-b)*(p-c));given={'mode':mode}
    if mode in ('SSS','area','inradius'):
        given.update(a=str(a),b=str(b),c=str(a+b if variant%19==0 and mode=='SSS' else c))
        if mode=='area':given['S']=text(S+(1 if variant%17==0 else 0))
        if mode=='inradius':given['r']=text(S/E.rational(p)+(Q(1,3) if variant%17==0 else 0))
        condition='a='+given['a']+', b='+given['b']+', c='+given['c']
        if mode=='area':condition+=', S='+given['S']
        if mode=='inradius':condition+=', r='+given['r']
    elif mode=='inscribed':
        angles=((30,30,120),(45,45,90),(30,60,90),(60,60,60),(45,60,75),(30,75,75),(30,45,105))[variant%7]
        R=Q(10*i+j+2,2);given.update({key:str(value) for key,value in zip(('A','B','C'),angles)},R=str(R))
        condition='треугольник вписан в окружность R='+str(R)+', его углы A='+str(angles[0])+'°, B='+str(angles[1])+'°, C='+str(angles[2])+'°'
    else:
        n=4+i%7;r=Q(i+2,j%3+1);P=2*r*(n*n+j+2)
        given.update(n=str(n),P=str(P));given['r' if mode=='tangential_area' else 'S']=str(r if mode=='tangential_area' else P*r/2)
        condition='существующий выпуклый '+str(n)+'-угольник описан около окружности; P='+str(P)+', '+('r='+given['r'] if mode=='tangential_area' else 'S='+given['S'])
    response={'kind':'triangle_metrics','given':given,'fields':fields(mode)};result=calculate(response)
    if mode.startswith('tangential'):
        prompt='Дан '+condition+'. Восстанови P, S и r точно. Фигура не предполагается правильной; радиус описанной окружности не задан и не запрашивается. Длины в см, площадь в см².'
        solution=['Из центра вписанной окружности опускаем перпендикуляры ко всем сторонам: каждая высота равна r.','Складываем площади треугольников: S=(a₁+…+aₙ)r/2=Pr/2.','При неизвестном r получаем r=2S/P. Вводим полный набор '+', '.join(key+'='+text(value) for key,value in result.items())+'.']
    else:
        prompt='Дан треугольник ABC: '+condition+'. a, b, c лежат напротив A, B, C. Проверь совместимость всех данных и найди p, S, R и r ТОЧНО, без округления (sqrt разрешён). Длины в см, площадь в см². При невозможности выбери «нет» и во всех четырёх числовых полях введи ∅.'
        solution=['Проверяем положительность сторон, строгие неравенства треугольника; для углов — положительность и сумму 180°. Все дополнительно данные S или r тоже обязаны совпадать.','Если известны три стороны, p=(a+b+c)/2 и S=√(p(p−a)(p−b)(p−c)); если дан R и углы, сначала a=2RsinA, b=2RsinB, c=2RsinC.','Формулы работают для остроугольных и тупоугольных треугольников: R=abc/(4S), r=S/p. Равенство S=abc/(4R) — площадь вписанного треугольника.','Полный ответ: '+', '.join(key+'='+text(value) for key,value in result.items())+'.']
    return {'ru':prompt,'en':prompt,'answer':json.dumps({key:text(value) for key,value in result.items()},ensure_ascii=False,separators=(',',':')),'response':response,'hints':['Не применяй R=c/2: это верно только для прямоугольного треугольника.','Радиус вписанной окружности — общая высота треугольников от центра к сторонам.'], 'solution':solution}
def sides(i,j):return make(i,j,'SSS')
def area(i,j):return make(i,j,'area')
def inradius(i,j):return make(i,j,'inradius')
def inscribed(i,j):return make(i,j,'inscribed')
def tangential_area(i,j):return make(i,j,'tangential_area')
def tangential_radius(i,j):return make(i,j,'tangential_radius')

BODY=material('Одна формула связывает площадь с вписанной окружностью, другая — с описанной. Восстанавливай обе окружности для непрямоугольных треугольников.',
 ('Для невырожденного треугольника a,b,c>0, a+b>c, a+c>b, b+c>a. Полупериметр p=(a+b+c)/2, формула Герона S=√(p(p−a)(p−b)(p−c)). Равенство вместо строгого неравенства даёт нулевую площадь, и радиусы невырожденного треугольника не существуют.',
  'Из расширенной теоремы синусов a/sinA=b/sinB=c/sinC=2R. Подставляя sinC=c/(2R) в S=ab sinC/2, получаем S=abc/(4R), R=abc/(4S). Это верно при любом виде треугольника, в том числе при тупом угле.',
  'Соедини центр вписанной окружности с вершинами. Три высоты к сторонам равны r, поэтому S=(a+b+c)r/2=pr, r=S/p. Нельзя заменять p периметром: получится радиус вдвое меньше.',
  'У любого существующего выпуклого многоугольника, описанного около одной окружности, разбиение от её центра даёт S=Pr/2. Правильность и существование описанной окружности около самого многоугольника не требуются. По площади r=2S/P.',
  'Если треугольник вписан в данную окружность, известные R,A,B,C позволяют восстановить стороны через 2Rsin. Длины линейны по R, площади квадратичны. Точные значения sqrt сохраняются до конца.',
  'Дополнительные данные не отменяют проверку: произвольные a,b,c,S или a,b,c,r могут противоречить друг другу. Сначала сравни площадь Герона с данной площадью или с pr; при несовместимости все искомые числа отмечаются ∅.'),
 (('Треугольник со сторонами 4,5,7: найди S,R,r.','p=8, S=√(8·4·3·1)=4sqrt(6).','R=4·5·7/(16sqrt(6))=35sqrt(6)/24; r=4sqrt(6)/8=sqrt(6)/2.','7²>4²+5², угол напротив 7 тупой; все формулы продолжают работать.'),
  ('Треугольник вписан в окружность R=3, углы 30°,30°,120°.','Стороны 3,3,3sqrt(3); p=3+3sqrt(3)/2.','S=abc/(4R)=9sqrt(3)/4; r=S/p=3sqrt(3)−9/2.','Это тупоугольный треугольник; R не равен половине наибольшей стороны.'),
  ('Существующий выпуклый описанный пятиугольник имеет P=28 см, r=3 см.','От центра вписанной окружности проводим высоты r ко всем пяти сторонам.','S=Pr/2=42 см².','И наоборот, из P=28 и S=42 получаем r=2S/P=3 см; правильность не нужна.'),
  ('Заявлены a=4,b=5,c=7 и S=10.','Строгие неравенства треугольника выполнены.','Но Герон даёт S=4sqrt(6), а (4sqrt(6))²=96≠100.','Все данные вместе несовместимы; ответ «нет», p,S,R,r отмечаем ∅.')),
 (('Использую R=c/2 для любого треугольника.','Это частное следствие прямого угла, а не общая формула.'),('Делю площадь на полный периметр.','В треугольнике r=S/p=2S/P.'),('У описанного пятиугольника ищу R по P и r.','Такого R может вообще не существовать: многоугольник не обязан быть вписан в окружность.')),
 (('Как найти площадь вписанного треугольника по a,b,c,R?','S=abc/(4R).'),('Какие формулы остаются верны для тупоугольного треугольника?','Герон, S=pr и S=abc/(4R).'),('В каких единицах S/r?','В линейных: это полупериметр треугольника.')))
TOPICS=[{'id':TOPIC_ID,'grade':9,'section':'Окружности и площадь','title':'Произвольный треугольник: площадь и два радиуса','description':BODY['intro'],'formula':r'$S=pr=\frac{abc}{4R}$','lesson':BODY,'order':425,'sat':'','satReady':False,'prerequisites':['g9-course-centers']}]
FAMILIES={TOPIC_ID:(sides,area,inradius,inscribed,tangential_area,tangential_radius)}
LEVELS_BY_TOPIC={TOPIC_ID:('hard',)*6}
GOAL_EVIDENCE=[{'subject':'geometry','code':code,'topic':TOPIC_ID,'status':'F','evidence':'Точный составной самостоятельный ввод площади, полупериметра и обоих радиусов для остроугольных и тупоугольных непрямоугольных треугольников по трём сторонам, площади, вписанному радиусу либо R и углам; проверка совместимости и вырожденности. Отдельно площадь/радиус существующего произвольного описанного выпуклого многоугольника по Pr/2, без предположения правильности.'} for code in ('9.1.3.8','9.1.3.9')]
