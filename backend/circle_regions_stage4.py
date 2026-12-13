"""Exact circular regions, authored arc selection and pi/radical areas."""
import json
from fractions import Fraction as Q

from . import exact_radicals as E
from .curriculum_extensions import material
from .grading import AnswerError

TOPIC_ID='g9-authored-sector-segment-regions';LEGACY_LESSONS={}
REQUESTS=('minor_segment','major_segment','ccw_sector','cw_sector','ccw_segment','cw_segment')
REGIONS={'sector_ccw':'Сектор по дуге A→B против часовой стрелки','sector_cw':'Сектор по дуге A→B по часовой стрелке','segment_ccw':'Сегмент по дуге A→B против часовой стрелки','segment_cw':'Сегмент по дуге A→B по часовой стрелке'}
OPERATIONS={'subtract':'Вычесть площадь треугольника','add':'Прибавить площадь треугольника','unchanged':'Оставить площадь сектора'}
SINES={0:'0',30:'1/2',45:'sqrt(2)/2',60:'sqrt(3)/2',90:'1',120:'sqrt(3)/2',135:'sqrt(2)/2',150:'1/2',180:'0',210:'-1/2',225:'-sqrt(2)/2',240:'-sqrt(3)/2',270:'-1',300:'-sqrt(3)/2',315:'-sqrt(2)/2',330:'-1/2',360:'0'}
LABELS={'theta':'Угол выбранной дуги в градусах','arcPi':'Коэффициент при π в длине выбранной дуги','sectorPi':'Коэффициент при π в площади выбранного сектора','triangle':'Неотрицательная площадь треугольника OAB','areaPi':'Коэффициент при π в итоговой площади','areaConstant':'Слагаемое без π в итоговой площади'}
def choice(key,label,options):return {'key':key,'kind':'choice','label':label,'options':[{'value':value,'label':title} for value,title in options.items()]}
FIELDS=[choice('region','Самостоятельно выдели нужную область',REGIONS)]+[{'key':key,'kind':'number','label':label+' (точно)'} for key,label in LABELS.items()]+[choice('operation','Как получить итоговую площадь из выбранного сектора?',OPERATIONS)]
def text(value):return value if isinstance(value,str) else E.format(value).replace(' ','')
def source(response):
    if not isinstance(response,dict) or response.get('kind')!='circle_region' or response.get('request') not in REQUESTS or response.get('fields')!=FIELDS:raise AnswerError('Неизвестное задание об области круга.')
    g=response.get('given')
    if not isinstance(g,dict) or set(g)!={'radius','angle','unit'} or g['unit'] not in ('deg','pi'):raise AnswerError('Проверь радиус, угол и единицы.')
    for key in ('radius','angle'):
        if not isinstance(g[key],str) or not g[key].strip() or len(g[key])>80:raise AnswerError('Исходное число слишком длинное или пустое.')
    radius=E.parse(g['radius']);angle=E.parse(g['angle']).as_fraction()*(180 if g['unit']=='pi' else 1)
    if not radius.is_rational or not 0<radius<=100 or angle not in SINES:raise AnswerError('Точный набор требует 0<R≤100 и специального угла от 0° до 360°.')
    return radius,angle
def allowed_regions(response):
    _,angle=source(response);request=response['request']
    if request.startswith('minor'):
        return ['segment_ccw','segment_cw'] if angle==180 else ['segment_ccw' if angle<180 else 'segment_cw']
    if request.startswith('major'):
        return ['segment_ccw','segment_cw'] if angle==180 else ['segment_ccw' if angle>180 else 'segment_cw']
    shape,direction=request.split('_');return [('sector' if direction=='sector' else 'segment')+'_'+shape]
def calculate(response,region=None):
    radius,angle=source(response);region=region or allowed_regions(response)[0]
    if region not in REGIONS:raise AnswerError('Выдели одну из четырёх областей.')
    theta=angle if region.endswith('ccw') else 360-angle
    sine=E.parse(SINES[theta]);triangle=radius*radius*(-sine if sine<0 else sine)/2;coefficient=radius*radius*theta/360
    segment=region.startswith('segment');operation='unchanged' if not segment or sine==0 else 'subtract' if sine>0 else 'add'
    return {'region':region,'theta':E.rational(theta),'arcPi':radius*theta/180,'sectorPi':coefficient,'triangle':triangle,'areaPi':coefficient,'areaConstant':-radius*radius*sine/2 if segment else E.rational(0),'operation':operation}
def parse(raw,response):
    source(response)
    if not isinstance(raw,str) or not raw.strip() or len(raw)>1024:raise AnswerError('Заполни область, разложение и точную площадь; предел 1024 знака.')
    def unique(pairs):
        result=dict(pairs)
        if len(result)!=len(pairs):raise AnswerError('Поля ответа не должны повторяться.')
        return result
    try:values=json.loads(raw,object_pairs_hook=unique)
    except (ValueError,RecursionError):raise AnswerError('Не удалось прочитать ответ об области.') from None
    if not isinstance(values,dict) or set(values)!={field['key'] for field in FIELDS}:raise AnswerError('Нужны ровно все восемь полей ответа.')
    result={}
    for key,value in values.items():
        if not isinstance(value,str) or not value.strip() or len(value)>160:raise AnswerError('Заполни каждое поле точным числом или выбором.')
        options=REGIONS if key=='region' else OPERATIONS if key=='operation' else None
        if options is not None:
            if value not in options:raise AnswerError('Выбери предложенный вариант области/действия.')
            result[key]=value
        else:
            number=E.parse(value)
            if not -1000000<=number<=1000000:raise AnswerError('Число вне диапазона учебного задания.')
            result[key]=number
    return result
def matches(raw,response,target=None):
    if raw is None:return False
    actual=parse(raw,response)
    return actual['region'] in allowed_regions(response) and actual==calculate(response,actual['region'])
def describe(raw,response):
    if raw is None:return '—'
    try:
        values=parse(raw,response)
        return REGIONS[values['region']]+'; угол '+text(values['theta'])+'°; длина дуги ('+text(values['arcPi'])+')π; площадь ('+text(values['areaPi'])+')π+('+text(values['areaConstant'])+'); '+OPERATIONS[values['operation']]
    except (AnswerError,TypeError,ValueError):return '—'
def make(i,j,request):
    variant=10*i+j;angle=list(SINES)[variant%len(SINES)];radius=Q(variant+2,2);unit='pi' if request in ('ccw_sector','ccw_segment') else 'deg'
    given={'radius':str(radius),'angle':str(Q(angle,180) if unit=='pi' else angle),'unit':unit}
    response={'kind':'circle_region','given':given,'request':request,'fields':FIELDS};result=calculate(response)
    wanted={'minor_segment':'малый сегмент с хордой AB','major_segment':'большой сегмент с хордой AB','ccw_sector':'сектор с дугой A→B против часовой стрелки','cw_sector':'сектор с дугой A→B по часовой стрелке','ccw_segment':'сегмент, ограниченный хордой AB и дугой A→B против часовой стрелки','cw_segment':'сегмент, ограниченный хордой AB и дугой A→B по часовой стрелке'}[request]
    prompt='Круг с центром O и радиусом R='+str(radius)+' см. Точка A лежит справа от O, точка B получается поворотом OA против часовой стрелки на '+given['angle']+('π рад' if unit=='pi' else '°')+'. Самостоятельно выдели '+wanted+'. Найди угол выбранной дуги, её длину, площадь соответствующего сектора, площадь треугольника OAB и итоговую площадь области. Длину запиши как l·π см, площадь как k·π+q см²: l,k,q вводятся отдельно ТОЧНО с sqrt. Выбери сложение/вычитание. При 180° оба сегмента — равные полукруги, допускается любой; при 0°/360° используем предельные пустую область и целый круг.'
    solution=['Противочасовая дуга имеет угол α='+str(angle)+'°, часовая — 360°−α. Малую/большую дугу определяет сравнение с 180°, а не внешнее положение на экране.','Доля полного оборота θ/360 даёт длину lπ=(Rθ/180)π и площадь сектора (R²θ/360)π. Эти коэффициенты имеют разные размерности.','Площадь треугольника OAB неотрицательна: T=R²|sinθ|/2. Сегмент при 0<θ<180° равен сектору минус T; при 180°<θ<360° — сектору плюс T. Единая формула S=(R²θ/360)π−R²sinθ/2 сохраняет знак синуса. Для сектора T не вычитается.','Авторское выделение '+REGIONS[result['region']]+'. Полный ответ: '+json.dumps({key:text(value) for key,value in result.items()},ensure_ascii=False)+'. Сложение малого и большого сегментов возвращает площадь круга.']
    return {'ru':prompt,'en':prompt,'response':response,'answer':json.dumps({key:text(value) for key,value in result.items()},ensure_ascii=False,separators=(',',':')),'hints':['Сектор ограничен двумя радиусами и дугой, сегмент — хордой и дугой. Выделение в форме отражает только твой выбор.','Для большой дуги sinθ отрицателен: площадь треугольника прибавляется. При диаметре треугольник имеет нулевую площадь.'],'solution':solution}
def minor_segment(i,j):return make(i,j,'minor_segment')
def major_segment(i,j):return make(i,j,'major_segment')
def ccw_sector(i,j):return make(i,j,'ccw_sector')
def cw_sector(i,j):return make(i,j,'cw_sector')
def ccw_segment(i,j):return make(i,j,'ccw_segment')
def cw_segment(i,j):return make(i,j,'cw_segment')
BODY=material('Выбери дугу и границу области сам: сектор и сегмент с одними концами обычно имеют разные площади. Сохраняй точные коэффициенты при π и знаки радикалов.',
 ('Сектор ограничен радиусами OA,OB и выбранной дугой AB. Сегмент ограничен хордой AB и выбранной дугой; центр O может быть вне малого сегмента или внутри большого. Хорда не заменяет два радиуса.',
  'Длина окружности 2πR, площадь круга πR². Для рационального θ/360 одинаковые секторы при разбиении и аддитивность площади дают долю θ/360. Поэтому l=πRθ/180, Sсектора=πR²θ/360. Для радианной меры φ=πθ/180 получаем l=Rφ, S=R²φ/2.',
  'При 0<θ<180° сектор состоит из треугольника OAB и малого сегмента. Площадь треугольника T=R²sinθ/2, поэтому Sсегмента=πR²θ/360−R²sinθ/2. Требуется выделить именно эту дугу: другой сегмент дополняет его до круга.',
  'При 180°<θ<360° соответствующий большой сегмент состоит из большого сектора и треугольника. Теперь sinθ<0, поэтому та же формула автоматически прибавляет |R²sinθ|/2. Нельзя всегда вычитать положительную площадь треугольника.',
  'При θ=180° хорда — диаметр, T=0 и оба сегмента равны полукругам. В пределе θ=0° область пуста, θ=360° — весь круг; эти вырожденные границы здесь имеют явно заданную трактовку.',
  'В форме площадь записывается kπ+q, где k и q вводятся отдельно: π не заменяется на 3.14. Например 6π−sqrt(3) означает k=6,q=−sqrt(3). Длина дуги — lπ см, площадь — см². Коэффициенты l и k могут совпасть численно только случайно.',
  'Диаграмма показывает твою выбранную область без оценки правильности. Изменение выделения не вычисляет и не заполняет ни одно числовое поле. Общая формула объяснена выводом в уроке; формат самостоятельного ответа проверяет разложение и применение, а не свободное формальное доказательство.'),
 (('R=2, α=60° против часовой стрелки: малый сегмент.','Выбираем сегмент по противочасовой дуге; θ=60°, l=2/3, сектор=(2/3)π.','Треугольник T=4sin60°/2=sqrt(3).','S=(2/3)π−sqrt(3), то есть k=2/3,q=−sqrt(3). Область ограничена хордой, а не радиусами.'),
  ('Те же концы и R=2: большой сегмент.','Выбираем часовую дугу θ=300°, l=10/3, сектор=(10/3)π.','Треугольник T=sqrt(3), его надо прибавить.','S=(10/3)π+sqrt(3); сумма двух сегментов 4π.'),
  ('R=3, противочасовой угол 3π/2 рад: соответствующий сектор и сегмент.','θ=270°, l=9/2, сектор=(27/4)π.','Треугольник T=9/2, sin270°=−1.','Площадь сегмента (27/4)π+9/2, сектора (27/4)π. При выборе сектора действие «оставить площадь сектора».'),
  ('R=4, α=180°: малый и большой сегменты.','Две дуги имеют по180°, поэтому оба обозначения дают полукруги.','T=0, длина каждой дуги4π, площадь каждого полукруга8π.','Допускается любое из двух выделений сегмента, q=0. Никакого вычитания ненулевого треугольника нет.')),
 (('Во всех сегментах вычитаю T.','Для большого сегмента T прибавляется.'),('Выделяю сектор вместо сегмента, но ввожу площадь сегмента.','Нужно согласовать собственное выделение и все числовые элементы.'),('Пишуπ в поле коэффициента.','В форме π уже вынесено: вводится точный коэффициент и отдельное слагаемое безπ.')),
 (('Какая граница отличает сегмент от сектора?','Хорда вместо пары радиусов.'),('Чему равна сумма площадей двух сегментов одной хорды?','πR².'),('Почему при большой дуге знак перед T меняется?','sinθ<0 в единой формуле; геометрически большой сегмент включает дополнительный треугольник.')))
TOPICS=[{'id':TOPIC_ID,'grade':9,'section':'Дуги и площади частей круга','title':'Сектор и сегмент: выбери область и вычисли площадь','description':BODY['intro'],'formula':r'$S=\frac{R^2\theta}{360}\pi-\frac{R^2\sin\theta}{2}$','lesson':BODY,'order':435,'sat':'','satReady':False,'prerequisites':['g9-arcs-sectors']}]
FAMILIES={TOPIC_ID:(minor_segment,major_segment,ccw_sector,cw_sector,ccw_segment,cw_segment)}
LEVELS_BY_TOPIC={TOPIC_ID:('hard',)*6}
GOAL_EVIDENCE=[{'subject':'geometry','code':'9.1.1.2','topic':TOPIC_ID,'status':'P','evidence':'Самостоятельное авторское выделение сектора/сегмента по обеим дугам, полный точный ввод угла, длины дуги, площади сектора/треугольника и kπ+q; малый/большой, 180°, 0°/360°, deg/rad и знакsin проверяются. Формулы выведены в материале; свободный общий вывод учеником пока не проверяется формальным сертификатом.'}]
