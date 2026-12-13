"""Universal polynomial certificates for loci and both chord implications."""
import json
from fractions import Fraction as Q

from .curriculum_extensions import material
from .expressions import Expression, polynomial_syntax, multiply
from .grading import AnswerError

TOPIC_ID='g7-universal-locus-chord-certificates';LEGACY_LESSONS={}
MODES=('bisector','circle','chord_bisect','chord_perpendicular','angle_bisector')
VARIABLES={'bisector':('a','b','c','d','x','y'),'circle':('a','b','r','x','y'),'chord_bisect':('a','b','t','h'),'chord_perpendicular':('t','u','v'),'angle_bisector':('k','x','y')}
NONZERO={'chord_bisect':'distinct_endpoints','chord_perpendicular':'positive_half_chord','angle_bisector':'positive_interior'}
def expr(key,label,mode):return {'key':key,'kind':'expression','label':label,'variables':list(VARIABLES[mode]),'polynomialOnly':True}
def choice(key,label,options):return {'key':key,'kind':'choice','label':label,'options':[{'value':value,'label':text} for value,text in options]}
FORWARD={'bisector':'equal_distances_implies_line','circle':'radius_distance_implies_equation','chord_bisect':'equal_radii_imply_midpoint','chord_perpendicular':'equal_radii_and_midpoint_imply_perpendicular','angle_bisector':'equal_side_distances_imply_bisector'}
REVERSE={'bisector':'line_implies_equal_distances','circle':'equation_implies_radius_distance','chord_bisect':'midpoint_implies_equal_radii','chord_perpendicular':'perpendicular_implies_equal_radii','angle_bisector':'bisector_implies_equal_side_distances'}
def fields(mode):
    result=[]
    def add(key,label):result.append(expr(key,label,mode))
    if mode=='bisector':
        for key,label in [('midX','x середины AB'),('midY','y середины AB'),('normalX','x вектора AB'),('normalY','y вектора AB')]:add(key,label)
    if mode=='angle_bisector':add('denominator','Общий положительный знаменатель квадратов расстояний')
    add('leftSquared','Числитель квадрата расстояния до первой прямой стороны' if mode=='angle_bisector' else 'Квадрат первого расстояния полностью через координаты')
    add('rightSquared','Числитель квадрата расстояния до второй прямой стороны' if mode=='angle_bisector' else 'Квадрат второго расстояния (или радиуса) полностью через координаты')
    add('difference','Разность первого и второго квадратов D')
    add('locus','Твоё уравнение L=0: введи только левую часть L')
    add('witness','Полный ненулевой множитель w в тождестве D=w·L')
    if mode=='chord_perpendicular':add('dot','Скалярное произведение AB·MO через координаты')
    if mode=='circle':result.append(choice('boundary','Какое отношение задаёт окружность?',[('eq','L=0 — только граница'),('le','L≤0 — круг с внутренностью'),('any','Оба отношения означают одно')] ))
    if mode in NONZERO:result.append(choice('nonzero','Почему множитель w не обращается в нуль?',[(NONZERO[mode],'Из явно данных строгих предпосылок о концах, полухорде или внутренности угла'),('numeric_trials','Получилось в нескольких примерах'),('always','Любой многочлен всегда ненулевой')] ))
    result.append(choice('forward','Обоснуй прямую импликацию',[(FORWARD[mode],'Из равенства квадратов/геометрической предпосылки и тождества, сокращая доказанно ненулевой множитель'),('numeric_trials','Достаточно проверить несколько числовых точек'),('reverse_only','Доказывать прямую импликацию не нужно')] ))
    result.append(choice('reverse','Обоснуй обратную импликацию',[(REVERSE[mode],'Подставить L=0 в тождество; вернуться к геометрии по неотрицательности длин и строгим предпосылкам'),('only_necessary','Достаточно только необходимого условия'),('numeric_trials','Несколько точек подтверждают полноту ГМТ')] ))
    result.append(choice('scope','Для каких значений доказано?', [('all','Для всех формальных координат при данных предпосылках'),('grid','Только для нарисованных точек'),('some','Хотя бы для одной точки')] ))
    return result
def source(response):
    if not isinstance(response,dict) or response.get('kind')!='locus_certificate':raise AnswerError('Неизвестный формат сертификата ГМТ.')
    g=response.get('given')
    if not isinstance(g,dict) or set(g)!={'mode','p','q'} or g.get('mode') not in MODES or any(type(g[key]) is not int or not 1<=g[key]<=10 for key in ('p','q')):raise AnswerError('Неизвестные параметры общего доказательства.')
    if response.get('fields')!=fields(g['mode']):raise AnswerError('Нужны все поля общего сертификата без изменения состава.')
    return g['mode'],g['p'],g['q']
def polynomial(raw,variables):
    expression=Expression(raw,variables)
    if not polynomial_syntax(expression):raise AnswerError('Для общего тождества разрешены многочлены: нельзя делить на переменное выражение или скрывать исключения сокращением.')
    numerator,denominator=expression.value;zero=(0,)*len(variables)
    if set(denominator)!={zero}:raise AnswerError('Знаменатель должен быть ненулевой числовой константой.')
    result={powers:coefficient/denominator[zero] for powers,coefficient in numerator.items() if coefficient}
    if len(result)>128 or any(sum(powers)>4 or max(value.numerator.bit_length(),value.denominator.bit_length())>256 for powers,value in result.items()):raise AnswerError('Сертификат ограничен 128 слагаемыми, степенью4 и ограниченными коэффициентами.')
    return result
def specifications(mode,p,q):
    if mode=='bisector':
        A=f'{p}*a';B=f'{p}*b';C=f'{q}*c';D=f'{q}*d'
        left=f'(x-{A})^2+(y-{B})^2';right=f'(x-{C})^2+(y-{D})^2'
        return {'midX':f'({A}+{C})/2','midY':f'({B}+{D})/2','normalX':f'{C}-{A}','normalY':f'{D}-{B}','leftSquared':left,'rightSquared':right,'difference':f'({left})-({right})','locus':f'({C}-{A})*(x-({A}+{C})/2)+({D}-{B})*(y-({B}+{D})/2)','witness':'2'},'1'
    if mode=='circle':
        left=f'(x-{p}*a)^2+(y-{q}*b)^2';right=f'({p}*r)^2';difference=f'({left})-({right})'
        return {'leftSquared':left,'rightSquared':right,'difference':difference,'locus':difference,'witness':'1'},'1'
    if mode=='angle_bisector':
        left=f'({q}*y-{p}*k*x)^2';right=f'({q}*y+{p}*k*x)^2'
        return {'denominator':f'{p*p}*k^2+{q*q}','leftSquared':left,'rightSquared':right,'difference':f'({left})-({right})','locus':'y','witness':f'-{4*p*q}*k*x'},f'-{4*p*q}*k*x'
    if mode=='chord_bisect':
        left=f'(t-{p}*a)^2+h^2';right=f'(t-{q}*b)^2+h^2'
        return {'leftSquared':left,'rightSquared':right,'difference':f'({left})-({right})','locus':f'{p}*a+{q}*b-2*t','witness':f'{p}*a-{q}*b'},f'{p}*a-{q}*b'
    left=f'(u+{p}*t)^2+({q}*v)^2';right=f'(u-{p}*t)^2+({q}*v)^2'
    return {'leftSquared':left,'rightSquared':right,'difference':f'({left})-({right})','locus':'u','witness':f'{4*p}*t','dot':f'{2*p}*t*u'},f'{4*p}*t'
def parse(raw,response):
    mode,_,_=source(response)
    if not isinstance(raw,str) or not raw.strip() or len(raw)>4096:raise AnswerError('Заполни общий сертификат до4096 знаков.')
    def unique(pairs):
        result=dict(pairs)
        if len(result)!=len(pairs):raise AnswerError('Поля сертификата не должны повторяться.')
        return result
    try:values=json.loads(raw,object_pairs_hook=unique)
    except (ValueError,RecursionError):raise AnswerError('Не удалось прочитать общий сертификат.') from None
    schema=fields(mode)
    if not isinstance(values,dict) or set(values)!={field['key'] for field in schema}:raise AnswerError('Нужны все поля обеих импликаций без лишних полей.')
    result={}
    for field in schema:
        key=field['key'];value=values[key]
        if not isinstance(value,str) or not value.strip() or len(value)>160:raise AnswerError('Каждое поле — непустая строка до160 знаков.')
        if field['kind']=='choice':
            if value not in {option['value'] for option in field['options']}:raise AnswerError('Выбери предложенное обоснование.')
            result[key]=value
        else:result[key]=polynomial(value,VARIABLES[mode])
    return values,result
def nonzero_proportional(actual,factor):
    if not actual or not factor:return False
    leading=next(iter(factor));ratio=actual.get(leading,Q(0))/factor[leading]
    return bool(ratio) and actual=={powers:value*ratio for powers,value in factor.items()}
def matches(raw,response,target=None):
    if raw is None:return False
    mode,p,q=source(response);_,actual=parse(raw,response);expected,factor=specifications(mode,p,q);variables=VARIABLES[mode]
    # Author the distances and difference; an unrelated identity 0=0 is not a proof.
    for key,value in expected.items():
        if key not in ('locus','witness') and actual[key]!=polynomial(value,variables):return False
    if not nonzero_proportional(actual['witness'],polynomial(factor,variables)):return False
    if multiply(actual['witness'],actual['locus'])!=actual['difference']:return False
    choices={'forward':FORWARD[mode],'reverse':REVERSE[mode],'scope':'all'}
    if mode=='circle':choices['boundary']='eq'
    if mode in NONZERO:choices['nonzero']=NONZERO[mode]
    return all(actual[key]==value for key,value in choices.items())
def describe(raw,response):
    if raw is None:return '—'
    try:
        values,_=parse(raw,response)
        return '; '.join(field['label']+': '+(next(option['label'] for option in field['options'] if option['value']==values[field['key']]) if field['kind']=='choice' else values[field['key']]) for field in response['fields'])
    except (AnswerError,TypeError,ValueError):return '—'
def make(i,j,mode):
    p,q=i+1,j+1;formulas,_=specifications(mode,p,q);answer=dict(formulas,forward=FORWARD[mode],reverse=REVERSE[mode],scope='all')
    if mode=='bisector':
        context=f'A=({p}a;{p}b), B=({q}c;{q}d), P=(x;y). A≠B; все шесть координат формальны и произвольны при этом условии. Докажи, что ГМТ PA=PB — вся прямая серединного перпендикуляра AB, в ОБЕ стороны. Нормаль L должна быть вдоль AB, точка середины на L=0. '
    elif mode=='circle':
        context=f'O=({p}a;{q}b), R={p}r, где r>0. P=(x;y), все a,b,r,x,y формальны. Задай ГМТ OP=R и докажи обе импликации уравнения окружности; не перепутай окружность с кругом. '
        answer['boundary']='eq'
    elif mode=='chord_bisect':
        context=f'После поворота/переноса осей хорда имеет концы A=({p}a;0),B=({q}b;0), где {p}a≠{q}b. Прямая из центра O=(t;h) пересекает AB в M=(t;0) перпендикулярно AB; h≠0. Докажи из OA=OB, что M — середина хорды, и обратное равенство расстояний для середины. Все a,b,t,h формальны, не числа сетки. '
        answer['nonzero']='distinct_endpoints'
    elif mode=='chord_perpendicular':
        context=f'A=(−{p}t;0),B=({p}t;0), M=(0;0), O=(u;{q}v). t>0,v≠0: концы различны, центр не на прямой хорды. Докажи, что равенство OA=OB для хорды с серединой M вынуждает OM⊥AB, и обратную импликацию. Все t,u,v формальны. '
        answer['nonzero']='positive_half_chord'
    else:
        context=f'Произвольный невырожденный угол поворотом осей размещён симметрично оси +Ox: прямые его сторон {q}y={p}kx и {q}y=−{p}kx, k>0. Точка P=(x;y) строго внутри угла: x>0 и −{p}kx<{q}y<{p}kx. Все k,x,y формальны. Докажи, что ГМТ внутренних точек, равноудалённых от прямых сторон, — внутренняя биссектриса y=0,x>0. В полях квадратов введи ЧИСЛИТЕЛИ, отдельно общий положительный знаменатель; D — разность числителей. '
        answer['nonzero']='positive_interior'
    prompt=context+'Самостоятельно запиши квадраты расстояний, их разность D, левую часть L уравнения ГМТ/условия и ненулевой множитель w так, чтобы D=w·L было ОБЩИМ тождеством. В уравнении вводится только L без «=0». Допускается любой ненулевой числовой масштаб L, согласованный с w. Переменные в знаменателях и неположительные степени переменных запрещены; многочлены степени до4. Свободный текст доказательства не распознаётся: проверяется этот ограниченный полный сертификат с обеими импликациями и строгими предпосылками.'
    response={'kind':'locus_certificate','given':{'mode':mode,'p':p,'q':q},'fields':fields(mode)}
    return {'ru':prompt,'en':prompt,'response':response,'answer':json.dumps(answer,separators=(',',':')),'hints':['Раскрытие квадратов проверяется как полиномиальное тождество для всех переменных, а не по нескольким числовым подстановкам.','Нулевой или не доказанный ненулевым множитель нельзя сократить. Обратная импликация нужна для полноты ГМТ.'],'solution':['Фиксируем строгие предпосылки. Поворот и перенос осей сохраняют длины, середины и перпендикулярность; формальные координаты остаются произвольными, а не выбранными числовыми точками.','Независимо записываем оба квадрата расстояний; для сторон угла — их числители при одном положительном знаменателе. D — именно разность этих полиномиальных частей. Равенство расстояний эквивалентно равенству квадратов неотрицательных длин.','Связываем D с собственным L тождеством D=w·L. В ГМТ серединного перпендикуляра/окружности w — ненулевая константа; для хорды и угла его конкретный переменный фактор ненулевой из различности концов, t>0 или k>0,x>0.','Прямая импликация: из D=0 и w≠0 следует L=0. Обратная: из L=0 следует D=0, а из равных квадратов неотрицательных длин — равные длины. Нельзя подменять эти два перехода конечными пробами.','Один полный сертификат: '+json.dumps(answer,ensure_ascii=False)+'. Эквивалентные многочлены и согласованные ненулевые масштабы также принимаются.']}
def bisector(i,j):return make(i,j,'bisector')
def circle(i,j):return make(i,j,'circle')
def chord_bisect(i,j):return make(i,j,'chord_bisect')
def chord_perpendicular(i,j):return make(i,j,'chord_perpendicular')
def angle_bisector(i,j):return make(i,j,'angle_bisector')
BODY=material('Геометрическое место точек требует двух импликаций: каждая нужная точка удовлетворяет условию, и каждая точка условия действительно принадлежит ГМТ.',
 ('Равенство расстояний можно возвести в квадрат без потери смысла: длины неотрицательны, поэтому равенство их квадратов эквивалентно равенству самих длин. Из равенства произвольных знаковых чисел по квадратам такой вывод делать нельзя.',
  'Для различных A(a,b),B(c,d),P(x,y): PA²−PB²=2(c−a)x+2(d−b)y+a²+b²−c²−d². Это удвоенное скалярное произведение AB с MP, где M — середина AB. Поэтому все равноудалённые точки и только они лежат на перпендикуляре к AB через M.',
  'Общая окружность с центром O(a,b),R=r>0 задаётся (x−a)²+(y−b)²−r²=0. Отношение ≤0 добавляет внутренность и даёт круг, а не окружность. Предположение r>0 исключает точечный и пустой случаи школьной невырожденной окружности.',
  'ГМТ внутренних точек угла, равноудалённых от прямых его сторон, — внутренняя биссектриса. Повернём её на положительную ось Ox: стороны y=±kx,k>0; внутри x>0,|y|<kx. Квадраты расстояний имеют общий положительный знаменатель 1+k² и числители (y−kx)²,(y+kx)². Их разность −4kxy; внутри kx>0, поэтому равенство расстояний эквивалентно y=0. Без условия внутренности у равенства расстояний была бы также внешняя биссектриса x=0.',
  'Для хорды A(a,0),B(b,0), перпендикуляра из O(t,h),h≠0, разность OA²−OB²=(a−b)(a+b−2t). Так как a≠b, равенство радиусов даёт 2t=a+b, то есть перпендикуляр проходит через середину хорды. Обратный переход тоже следует из того же тождества.',
  'Для заданной середины M=(0,0), A(−t,0),B(t,0),O(u,v),t>0,v≠0: OA²−OB²=4tu, а AB·MO=2tu. Поэтому равенство радиусов вынуждает u=0 и перпендикулярность OM и AB. Исключение O=M существенно: одна точка не задаёт прямую OM, поэтому случай диаметра здесь отдельно не подменяется этим утверждением.',
  'Сертификат использует всеобщие формальные координаты, не выборку точек. Ученику нужно написать оба квадрата, разность, собственное уравнение L и ненулевой witness w для D=wL, а также обосновать обе импликации. Не принимаются ни тождество0=0 вместо нужной разности, ни произвольный множитель с недоказанными нулями.',
  'Допустимы многочлены степени до4 в явно данных переменных и деление на ненулевые числовые константы. Деление на переменное выражение, даже с сокращением, скрывает исключения и запрещено. Этот ограниченный язык проверяет указанные общие сертификаты, а не все возможные свободные геометрические доказательства.'),
 (('A(a,b),B(c,d),P(x,y): найди полное ГМТ PA=PB.','M=((a+c)/2;(b+d)/2), нормаль n=(c−a;d−b). Возьмём L=(c−a)(x−(a+c)/2)+(d−b)(y−(b+d)/2).','D=PA²−PB²=2L. Из D=0 и2≠0 получаем L=0; из L=0 получаем D=0 и PA=PB.','Так как A≠B, нормаль ненулевая; L=0 — именно вся прямая через M, перпендикулярная AB.'),
  ('O(a,b),r>0: окружность или круг?','D=(x−a)²+(y−b)²−r². Возьмём L=3D,w=1/3.','D=wL тождественно, w≠0. OP=r⇒D=0⇒L=0 и L=0⇒D=0⇒OP=r по неотрицательности длин.','Для окружности выбирается равенство. НеравенствоD≤0 описало бы также внутренние точки.'),
  ('A(a,0),B(b,0),O(t,h),a≠b,h≠0: перпендикуляр к хорде.','D=(t−a)²+h²−((t−b)²+h²)=(a−b)(a+b−2t).','Возьмём L=a+b−2t,w=a−b≠0. Равенство радиусов даётL=0, то есть M(t,0) — середина.','Если M середина, L=0⇒D=0⇒OA=OB. Оба направления обоснованы, а сокращение множителя разрешено различностью концов.'),
  ('Внутри угла y=±kx, k>0,x>0,|y|<kx: ГМТ равноудалённых точек.','Квадраты расстояний до прямых имеют общий знаменатель1+k²>0. Их числители (y−kx)² и (y+kx)².','Разность числителей D=−4kxy. Берём L=y,w=−4kx; w≠0 из k>0,x>0.','Равные расстояния даютD=0⇒y=0. Обратно, y=0,x>0 — внутренняя биссектриса, оба расстояния равны. Условие внутренности исключает внешнюю биссектрису x=0.')),
 (('Проверяю10 точек, значит ГМТ доказано.','Нужна общая связь для всех координат.'),('Сокращаю множитель, который может быть0.','Сначала докажи ненулевость из строгих предпосылок.'),('Доказываю только необходимость.','Без достаточности уравнение может содержать лишние точки.')),
 (('Почему равные квадраты расстояний дают равные расстояния?','Оба расстояния неотрицательны.'),('Для чего A≠B в серединном перпендикуляре?','Иначе нормаль нулевая и ГМТ — вся плоскость.'),('Можно ли заменить окружность неравенством≤?','Нет, так получается круг с внутренностью.')))
TOPICS=[{'id':TOPIC_ID,'grade':7,'section':'Общие доказательства ГМТ и хорд','title':'ГМТ и хорда: докажи обе импликации','description':BODY['intro'],'formula':r'$PA^2-PB^2=wL$','lesson':BODY,'order':450,'sat':'','satReady':False,'prerequisites':['g7-course-circle-loci']}]
FAMILIES={TOPIC_ID:(bisector,circle,chord_bisect,chord_perpendicular,angle_bisector)}
LEVELS_BY_TOPIC={TOPIC_ID:('hard',)*5}
GOAL_EVIDENCE=[{'subject':'geometry','code':code,'topic':TOPIC_ID,'status':'F','evidence':'Ученик авторски вводит полный общий координатный сертификат для всех формальных точек, не числовой пример: оба квадрата расстояний, нужная разность, своё уравнение L и ненулевой witness с тождеством D=wL, обе импликации и строгие предпосылки. Полные ГМТ серединного перпендикуляра, окружности (не диска) и внутренней биссектрисы с положительным общим знаменателем. Обе теоремы о перпендикуляре и середине хорды имеют отдельные сертификаты с исключением вырожденного диаметрального случая.'} for code in ('7.1.1.30','7.1.1.31')]
