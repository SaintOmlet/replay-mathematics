"""Universal coordinate certificates for all four triangle-center concurrencies."""
import json

from .curriculum_extensions import material
from .grading import AnswerError
from .locus_certificates import polynomial
from .expressions import add, multiply

TOPIC_ID='g8-universal-triangle-center-concurrency';LEGACY_LESSONS={}
MODES=('medians','perpendicular_bisectors','altitudes','angle_bisectors','bisector_ratio')
VARIABLES=('a','b','c','u','v')
REASONS={'medians':'positive_base_height','perpendicular_bisectors':'positive_height','altitudes':'nonzero_determinant','angle_bisectors':'positive_weights_inside','bisector_ratio':'positive_split_internal'}


def fields(mode):
    definitions={
      'medians':[('mx','x середины BC'),('my','y середины BC'),('nx','x середины CA'),('ny','y середины CA'),('px','x середины AB'),('py','y середины AB'),('gx','x общего центра G'),('gy','y общего центра G'),('ratio','Доля пути от вершины к середине стороны'),('det','Определитель направлений первых двух медиан AM и BN')],
      'perpendicular_bisectors':[('den','Общий ненулевой знаменатель координат O'),('xnum','Числитель x координаты O'),('ynum','Числитель y координаты O'),('oa2','Числитель квадрата OA при общем знаменателе den²'),('ob2','Числитель квадрата OB при общем знаменателе den²'),('oc2','Числитель квадрата OC при общем знаменателе den²'),('diffAB','Разность числителей OA²−OB²'),('diffAC','Разность числителей OA²−OC²')],
      'altitudes':[('den','Общий ненулевой знаменатель координат H'),('xnum','Числитель x координаты H'),('ynum','Числитель y координаты H'),('dotA','Числитель (C−B)·(H−A)'),('dotB','Числитель (C−A)·(H−B)'),('dotC','Числитель (B−A)·(H−C)'),('det','Определитель нормалей C−B и C−A')],
      'angle_bisectors':[('sideA2','Квадрат длины a=BC через координаты'),('sideB2','Квадрат длины b=CA через координаты'),('den','Общий положительный знаменатель координат I'),('xnum','Числитель x координаты I'),('ynum','Числитель y координаты I'),('crossAB','Числитель ориентированного (B−A)×(I−A)'),('crossBC','Числитель ориентированного (C−B)×(I−B)'),('crossCA','Числитель ориентированного (A−C)×(I−C)'),('common','Общий положительный числитель радиуса r=common/den')],
      'bisector_ratio':[('sideA2','Квадрат a=BC через координаты'),('sideB2','Квадрат b=CA через координаты'),('den','Общий положительный знаменатель координат D'),('xnum','Числитель x координаты D'),('ynum','Числитель y координаты D'),('bdnum','Числитель BD при общем знаменателе den'),('dcnum','Числитель DC при общем знаменателе den'),('crossAB','Числитель (B−A)×(D−A)'),('crossCA','Числитель (A−C)×(D−C)'),('common','Общий положительный числитель расстояний до AB и AC')]
    }[mode]
    result=[{'key':key,'kind':'expression','label':label,'variables':list(VARIABLES),'polynomialOnly':True} for key,label in definitions]
    reasons=[(REASONS[mode],{'medians':'c>0,v>0: определитель ненулевой, собственные векторные равенства дают отношение 2:1','perpendicular_bisectors':'v>0: знаменатель ненулевой; равные квадраты неотрицательных расстояний дают равные расстояния и полные ГМТ','altitudes':'c>0,v>0: определитель нормалей ненулевой; все три скалярных произведения равны нулю','angle_bisectors':'a,b,c>0: положительные веса помещают I строго внутрь; равные положительные расстояния дают три ВНУТРЕННИЕ биссектрисы','bisector_ratio':'b>0,AB>0: D строго на BC и внутри угла A; равные положительные расстояния дают внутреннюю AD, а BD·b=DC·AB — отношение сторон'}[mode]),('numeric_trials','Достаточно нескольких числовых проб'),('no_conditions','Строгие предпосылки не нужны')]
    result.append({'key':'reason','kind':'choice','label':'Почему общий вывод и существование допустимы?','options':[{'value':key,'label':label} for key,label in reasons]})
    if mode=='angle_bisectors':result.append({'key':'location','kind':'choice','label':'Как исключаются эксцентры?','options':[{'value':'inside','label':'I — строгая выпуклая комбинация всех трёх вершин с положительными весами'},{'value':'any','label':'Подходит любая точка с равными расстояниями до прямых'}]})
    result.append({'key':'scope','kind':'choice','label':'Для каких треугольников доказан сертификат?','options':[{'value':'all','label':'Для всех невырожденных треугольников: после изометрии/отражения c>0,v>0; u произволен'},{'value':'acute','label':'Только остроугольных'},{'value':'grid','label':'Только нескольких нарисованных'}]})
    return result


def formulas(mode,p,q):
    B=f'{p}*c';U=f'{q}*u';V=f'{q}*v'
    if mode=='medians':return {'mx':f'({B}+{U})/2','my':f'{V}/2','nx':f'{U}/2','ny':f'{V}/2','px':f'{B}/2','py':'0','gx':f'({B}+{U})/3','gy':f'{V}/3','ratio':'2/3','det':f'3*{B}*{V}/4'}
    if mode=='perpendicular_bisectors':
        D=f'2*{V}';X=f'{B}*{V}';Y=f'({U})^2+({V})^2-({B})*({U})'
        return {'den':D,'xnum':X,'ynum':Y,'oa2':f'({X})^2+({Y})^2','ob2':f'(({X})-({B})*({D}))^2+({Y})^2','oc2':f'(({X})-({U})*({D}))^2+(({Y})-({V})*({D}))^2','diffAB':'0','diffAC':'0'}
    if mode=='altitudes':return {'den':V,'xnum':f'({U})*({V})','ynum':f'({U})*(({B})-({U}))','dotA':'0','dotB':'0','dotC':'0','det':f'-({B})*({V})'}
    common=f'({B})*({V})'
    if mode=='bisector_ratio':return {'sideA2':f'(({U})-({B}))^2+({V})^2','sideB2':f'({U})^2+({V})^2','den':f'b+{B}','xnum':f'({B})*(b+({U}))','ynum':f'({B})*({V})','bdnum':f'a*({B})','dcnum':'a*b','crossAB':f'({B})*({common})','crossCA':f'b*({common})','common':common}
    return {'sideA2':f'(({U})-({B}))^2+({V})^2','sideB2':f'({U})^2+({V})^2','den':f'a+b+{B}','xnum':f'({B})*(b+({U}))','ynum':f'({B})*({V})','crossAB':f'({B})*({common})','crossBC':f'a*({common})','crossCA':f'b*({common})','common':common}


def source(response):
    if not isinstance(response,dict) or response.get('kind')!='center_concurrency':raise AnswerError('Неизвестный сертификат пересечения специальных линий.')
    given=response.get('given')
    if not isinstance(given,dict) or set(given)!={'mode','p','q'} or given['mode'] not in MODES or any(type(given[key]) is not int or not 1<=given[key]<=10 for key in ('p','q')):raise AnswerError('Неверные исходные параметры общего сертификата.')
    if response.get('fields')!=fields(given['mode']):raise AnswerError('Состав полей сертификата изменён.')
    return given['mode'],given['p'],given['q']


def decode(raw,response):
    mode,_,_=source(response)
    if not isinstance(raw,str) or not raw.strip() or len(raw)>4096:raise AnswerError('Заполни сертификат длиной до4096 знаков.')
    def unique(pairs):
        result=dict(pairs)
        if len(result)!=len(pairs):raise AnswerError('Повторяющиеся поля запрещены.')
        return result
    try:values=json.loads(raw,object_pairs_hook=unique)
    except (ValueError,RecursionError):raise AnswerError('Не удалось прочитать сертификат.') from None
    if not isinstance(values,dict) or set(values)!={field['key'] for field in fields(mode)}:raise AnswerError('Заполни все поля без лишних полей.')
    parsed={}
    for field in fields(mode):
        value=values[field['key']]
        if not isinstance(value,str) or not value.strip() or len(value)>160:raise AnswerError('Поле должно содержать1…160 знаков.')
        if field['kind']=='expression':parsed[field['key']]=polynomial(value,VARIABLES)
        else:
            if value not in {option['value'] for option in field['options']}:raise AnswerError('Выбери предложенное обоснование.')
            parsed[field['key']]=value
    return values,parsed


def matches(raw,response,target=None):
    if raw is None:return False
    mode,p,q=source(response);_,actual=decode(raw,response)
    expected=formulas(mode,p,q)
    if any(actual[key]!=polynomial(value,VARIABLES) for key,value in expected.items()):return False
    if actual['reason']!=REASONS[mode] or actual['scope']!='all':return False
    if mode=='angle_bisectors' and actual['location']!='inside':return False
    # Independently verify the submitted universal relations, rather than
    # accepting coordinates of one sampled triangle or unrelated 0=0 fields.
    B=polynomial(f'{p}*c',VARIABLES);U=polynomial(f'{q}*u',VARIABLES);V=polynomial(f'{q}*v',VARIABLES);zero={}
    sub=lambda x,y:add(x,{powers:-value for powers,value in y.items()})
    if mode=='medians':
        t=actual['ratio'];G=(actual['gx'],actual['gy']);midpoints=[(actual['mx'],actual['my']),(actual['nx'],actual['ny']),(actual['px'],actual['py'])]
        for vertex,midpoint in zip(((zero,zero),(B,zero),(U,V)),midpoints):
            if any(sub(G[k],vertex[k])!=multiply(t,sub(midpoint[k],vertex[k])) for k in range(2)):return False
        determinant=sub(multiply(actual['mx'],actual['ny']),multiply(actual['my'],sub(actual['nx'],B)))
        return determinant==actual['det']
    D,X,Y=actual['den'],actual['xnum'],actual['ynum']
    if mode=='perpendicular_bisectors':
        square=lambda x,y:add(multiply(x,x),multiply(y,y))
        a2=square(X,Y);b2=square(sub(X,multiply(B,D)),Y);c2=square(sub(X,multiply(U,D)),sub(Y,multiply(V,D)))
        return all(actual[key]==value for key,value in [('oa2',a2),('ob2',b2),('oc2',c2),('diffAB',sub(a2,b2)),('diffAC',sub(a2,c2))]) and not actual['diffAB'] and not actual['diffAC']
    if mode=='altitudes':
        dots=[add(multiply(sub(U,B),X),multiply(V,Y)),add(multiply(U,sub(X,multiply(B,D))),multiply(V,Y)),multiply(B,sub(X,multiply(U,D)))]
        return all(actual[key]==dot==zero for key,dot in zip(('dotA','dotB','dotC'),dots)) and actual['det']==sub(multiply(sub(U,B),V),multiply(U,V))
    if mode=='bisector_ratio':
        b=polynomial('b',VARIABLES);a=polynomial('a',VARIABLES)
        # D = B + AB/(b+AB)*(C-B), strictly within BC.
        if X!=add(multiply(B,D),multiply(B,sub(U,B))) or Y!=multiply(B,V):return False
        if actual['bdnum']!=multiply(a,B) or actual['dcnum']!=multiply(a,b):return False
        if multiply(actual['bdnum'],b)!=multiply(actual['dcnum'],B):return False
        return actual['crossAB']==multiply(B,Y)==multiply(B,actual['common']) and actual['crossCA']==sub(multiply(V,X),multiply(U,Y))==multiply(b,actual['common'])
    crosses=[multiply(B,Y),sub(multiply(sub(U,B),Y),multiply(V,sub(X,multiply(B,D)))),sub(multiply(V,X),multiply(U,Y))]
    return all(actual[key]==cross==multiply(side,actual['common']) for key,cross,side in zip(('crossAB','crossBC','crossCA'),crosses,(B,polynomial('a',VARIABLES),polynomial('b',VARIABLES))))


def describe(raw,response):
    try:
        values,_=decode(raw,response)
        return '; '.join(field['label']+': '+(next(option['label'] for option in field['options'] if option['value']==values[field['key']]) if field['kind']=='choice' else values[field['key']]) for field in response['fields'])
    except (AnswerError,TypeError,ValueError):return '—'


def make(i,j,mode):
    p,q=i+1,j+1;answer=dict(formulas(mode,p,q),reason=REASONS[mode],scope='all')
    B=f'{p}c';U=f'{q}u';V=f'{q}v'
    context=f'Произвольный невырожденный треугольник после переноса/поворота и при необходимости отражения: A=(0;0),B=({B};0),C=({U};{V}), c>0,v>0,u — любое действительное. Это всеобщие формальные переменные, не числа сетки. '
    if mode=='medians':prompt='Самостоятельно построй все три середины и общий центр G. Докажи пересечение всех медиан своими координатными векторными равенствами G−вершина=t(середина−вершина); t укажи сам. Ненулевой определитель направлений AM и BN обосновывает единственность. '
    elif mode=='perpendicular_bisectors':prompt='Самостоятельно задай общий центр O числителями xnum,ynum и общим знаменателем den. Запиши ВСЕ три квадрата расстояний при общем знаменателе den² и обе разности. Из равных расстояний и полных ГМТ следуют все три серединных перпендикуляра. O может лежать снаружи или на стороне; остроугольность не предполагается. '
    elif mode=='altitudes':prompt='Самостоятельно задай общий ортоцентр H числителями xnum,ynum и знаменателем den. Выведи скалярное произведение для КАЖДОЙ из трёх высот и ненулевой определитель первых двух нормалей. В тупоугольном случае используются прямые сторон; H может быть вне треугольника, а в прямоугольном — вершиной. '
    else:
        context+=f'Дополнительно a=|BC|>0,b=|CA|>0; a²=({U}−{B})²+({V})²,b²=({U})²+({V})². Длина AB={B}. '
        if mode=='angle_bisectors':
            prompt='Самостоятельно задай I положительной взвешенной комбинацией вершин с весами противолежащих длин a,b,AB. Запиши числители координат, три ориентированных векторных произведения вдоль AB,BC,CA и общий числитель радиуса. Деление произведений на соответствующие положительные длины даёт одинаковые расстояния до трёх прямых. Строгая внутренняя точка и обратная теорема ГМТ дают три ВНУТРЕННИЕ биссектрисы; эксцентры не подходят. '
            answer['location']='inside'
        else:prompt='Докажи теорему о делении противоположной стороны внутренней биссектрисой AD: BD/DC=AB/AC. Самостоятельно задай D на открытом BC положительными весами b и AB, запиши числители BD и DC при общем знаменателе. По двум положительным ориентированным расстояниям до AB и AC докажи, что AD — именно внутренняя биссектриса. Затем выведи BD·b=DC·AB. '
    prompt=context+prompt+'Вводи многочлены от a,b,c,u,v; числовые дроби допустимы. Выражения с делением на переменные запрещены: общие знаменатели записываются отдельным полем. Проверяется ограниченный общий сертификат, а не произвольный текст доказательства.'
    response={'kind':'center_concurrency','given':{'mode':mode,'p':p,'q':q},'fields':fields(mode)}
    return {'ru':prompt,'en':prompt,'response':response,'answer':json.dumps(answer,separators=(',',':')),'hints':['Сначала выбери общие числители и ненулевой знаменатель, а затем подставь их во ВСЕ геометрические условия.','У медиан t=2/3 даёт отношение частей 2:1. Положительные веса инцентра исключают внешние биссектрисы. Центры перпендикуляров и высот не обязаны быть внутри.'],'solution':['Нормальная форма A=(0,0),B=(B,0),C=(U,V),B>0,V>0 охватывает любой невырожденный треугольник после изометрии/отражения. Это не числовая координатная проба.','Для медиан: M=((B+U)/2,V/2),N=(U/2,V/2),P=(B/2,0), G=((B+U)/3,V/3). Каждое G−вершина=(2/3)(середина−вершина), det(AM,BN)=3BV/4≠0.','Для серединных перпендикуляров: den=2V, xnum=BV, ynum=U²+V²−BU. Все три квадрата расстояний тождественно равны; den≠0. Перпендикуляры к AB и AC не параллельны, потому что AB,AC неколлинеарны.','Для высот: den=V, xnum=UV, ynum=U(B−U). Все три числителя скалярных произведений равны нулю; det(C−B,C−A)=−BV≠0. Условия внешней высоты не теряются.','Для биссектрис: den=a+b+B>0, xnum=B(b+U), ynum=BV. Веса a,b,B строго положительны, поэтому I строго внутри. Ориентированные cross равны B·BV,a·BV,b·BV; после деления на длины сторон все расстояния равны r=BV/den>0. По обратной теореме ГМТ I принадлежит каждой внутренней биссектрисе.','Для отношения биссектрисы: den=b+B, xnum=B(b+U), ynum=BV. D=B+B/(b+B)(C−B) строго на BC; BD=aB/(b+B),DC=ab/(b+B). Расстояния до AB и AC равны BV/(b+B)>0. Получаем внутреннюю AD и BD/DC=B/b; единственность точки с этим отношением даёт обратное утверждение.','Сертификат текущего задания: '+json.dumps(answer,ensure_ascii=False)]}


def medians(i,j):return make(i,j,'medians')
def perpendicular_bisectors(i,j):return make(i,j,'perpendicular_bisectors')
def altitudes(i,j):return make(i,j,'altitudes')
def angle_bisectors(i,j):return make(i,j,'angle_bisectors')
def bisector_ratio(i,j):return make(i,j,'bisector_ratio')
BODY=material('Докажи общую точку каждого из четырёх типов специальных линий произвольного треугольника.',('Изометрия и при необходимости отражение приводят любой невырожденный треугольник к A=(0,0),B=(B,0),C=(U,V),B>0,V>0. U может быть отрицательным или больше B: тупоугольные случаи не исключены.', 'Медианы: подставь общий G в три векторных равенства и получи отношение 2:1 от вершины. Ненулевой определитель двух направлений даёт единственную общую точку.', 'Серединные перпендикуляры: равенство трёх квадратов неотрицательных расстояний равносильно равноудалённости; по полной теореме ГМТ точка лежит на всех трёх перпендикулярах.', 'Высоты: запиши для каждой прямой нулевое скалярное произведение с противоположной стороной. Их точка пересечения может быть внешней; прямой угол даёт ортоцентр в вершине.', 'Биссектрисы: положительная комбинация вершин с весами противолежащих длин помещает I строго внутрь. Равные положительные расстояния до прямых сторон дают три внутренние биссектрисы и радиус вписанной окружности. Без внутренности существовали бы эксцентры.', 'Полиномиальные тождества проверяются для всех формальных координат, не по сетке точек. Это ограниченный формальный сертификат, не распознавание произвольного текста.'),(('Почему внешний ортоцентр допустим?','Высота — прямая через вершину, перпендикулярная прямой противоположной стороны.','Условие принадлежности её основанию отрезку стороны не требуется.','При тупом угле ортоцентр действительно лежит вне треугольника.'),('Докажи пересечение трёх медиан для общего A(0,0),B(B,0),C(U,V).','Введи M=((B+U)/2,V/2),N=(U/2,V/2),P=(B/2,0) и G=((B+U)/3,V/3).','Непосредственно G−A=(2/3)(M−A),G−B=(2/3)(N−B),G−C=(2/3)(P−C). Значит G лежит на каждой медиане и делит её 2:1 от вершины.','det(AM,BN)=3BV/4>0 при B,V>0, поэтому первые две медианы имеют единственное пересечение, а третья проходит через него.')),(('Заменяю всеобщий вывод числами.','Переменные формальны; подстановка одного треугольника не доказывает теорему.'),('Вписанный центр допускаю снаружи.','Нужны положительные веса и строгая внутренняя точка.'),('Считаю все центры внутренними.','Описанный центр и ортоцентр могут быть внешними.')),(('Доля медианы от вершины?','2/3 всей медианы, то есть отношение частей 2:1.'),))
BODY['theory'].append('Теорема биссектрисы: D=(bB+AB·C)/(b+AB) — строгая точка отрезка BC. Числители расстояний до AB и AC дают одинаковое BV/(b+AB)>0, поэтому AD — внутренняя биссектриса. При этом BD=AB·a/(b+AB),DC=b·a/(b+AB), значит BD/DC=AB/b. Это также доказывает обратное: единственная точка BC с таким отношением лежит на внутренней биссектрисе.')
BODY['checks'].append({'prompt':'Почему равных расстояний до прямых сторон недостаточно для выбора инцентра?','answer':'Такие равенства удовлетворяют также эксцентры. Строгая внутренняя точка, полученная положительными весами всех вершин, выбирает три внутренние биссектрисы и исключает эксцентры.'})
TOPICS=[{'id':TOPIC_ID,'grade':8,'section':'Общие свойства центров треугольника','title':'Четыре центра: общее доказательство пересечения','description':BODY['intro'],'formula':'','lesson':BODY,'order':367,'sat':'','satReady':False,'prerequisites':['g8-course-triangle-centres','g7-universal-locus-chord-certificates']}]
FAMILIES={TOPIC_ID:(medians,perpendicular_bisectors,altitudes,angle_bisectors,bisector_ratio)}
LEVELS_BY_TOPIC={TOPIC_ID:('hard',)*5}
GOAL_EVIDENCE=[{'subject':'geometry','code':'8.1.3.1','topic':TOPIC_ID,'status':'F','evidence':'Пять самостоятельных всеобщих координатных сертификатов, включая полный вывод отношения деления стороны биссектрисой и обратный признак: собственные середины/центр и три векторных отношения 2:1; все три равных расстояния описанного центра и полные ГМТ; три нулевых скалярных произведения высот/ненулевой определитель, включая внешние и прямоугольные случаи; положительные веса инцентра, три равных ориентированных расстояния, строгая внутренность и обратное ГМТ внутренних биссектрис. Формальные переменные охватывают все невырожденные треугольники после изометрии, не числовой частный случай.'}]
