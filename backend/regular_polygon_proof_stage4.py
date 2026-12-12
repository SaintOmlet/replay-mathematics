"""Exact certificates from the equilateral/equiangular convex definition.

The center and cyclicity are conclusions: equal edge turns first construct a
rotation that advances the vertex chain; its fixed point is then proved inside.
All polynomial links hold in a formal ring, never from finite diagram probes.
"""
import json

from .curriculum_extensions import material
from .expressions import Expression, polynomial_syntax, add, multiply
from .grading import AnswerError

TOPIC_ID='g9-universal-regular-polygon-proof'
LEGACY_LESSONS={}
DOMAIN='integer_n_ge3'


def fail(message='Не удалось проверить общий вывод правильного многоугольника.'):
    raise AnswerError(message)


def fields():
    out=[]
    def e(key,label,names):out.append({'key':key,'label':label,'kind':'expression','variables':list(names)})
    def choice(key,label,options):out.append({'key':key,'label':label,'kind':'choice','options':[{'value':value,'label':text} for value,text in options]})
    choice('definition','Исходное определение и область n',[('convex_equal','Произвольное целое n≥3; строго выпуклый простой n-угольник, все стороны равны и все внутренние углы равны'),('cyclic_first','Сразу предполагаем общий центр и расположение всех вершин на одной окружности'),('n_two','Допускаем n=2 или нецелое число сторон')])
    for key,label in [('interiorBalance','Баланс суммы внутренних углов через n,z: левая часть =0'),('adjacentBalance','Баланс внутреннего z и внешнего t: левая часть =0'),('interiorWeight','Множитель первого баланса'),('adjacentWeight','Множитель второго баланса'),('turnBalance','Выведенный баланс полного поворота: левая часть =0')]:e(key,label,('n','z','t'))
    choice('initialReason','Почему первые равенства не используют искомый центр?',[('vertex_fan','Триангуляция из одной вершины даёт n−2 треугольника; равные внутренние углы и смежность дают одинаковый внешний поворот'),('center_fan','Сразу разбиваем из ещё не доказанного центра на равные треугольники')])
    for key,label in [('translationX','x сдвига в T(X)=M·X+v'),('translationY','y сдвига в T(X)=M·X+v'),('denominator','Общий положительный знаменатель координат O'),('centerX','Числитель x координаты O'),('centerY','Числитель y координаты O'),('fixedX','Числитель x уравнения O−T(O)=0 через исходные буквы'),('fixedXWeight','Множитель c²+s²−1 в fixedX'),('fixedY','Числитель y уравнения O−T(O)=0 через исходные буквы'),('leftNumerator','Числитель cross(A₁−A₀,O−A₀) при общем знаменателе O')]:e(key,label,('a','b','c','s'))
    for key,label in [('nextEdgeX','x следующего ребра из поворота текущего (h,k)'),('nextEdgeY','y следующего ребра'),('isometryWeight','Множитель c²+s²−1 в |M(h,k)|²−h²−k²')]:e(key,label,('c','s','h','k'))
    choice('chainReason','Почему T переводит ВСЕ вершины, а не только первые две?',[('edge_induction','T(A₀)=A₁; если T(Aᵢ)=Aᵢ₊₁, линейная часть M переводит равные направленные рёбра с одинаковым внешним поворотом, поэтому T(Aᵢ₊₁)=Aᵢ₊₂; индукция замыкает весь упорядоченный контур'),('picture','Так выглядит числовая схема'),('cyclic','Потому что вершины уже лежат на окружности')])
    choice('centerReason','Положительность, единственность и положение центра',[('fixed_support','0<t=360°/n≤120°<180° даёт s>0,c<1; det(I−M)=2(1−c)>0. T — изометрия с единственной неподвижной O. Первый левый cross положителен; T сохраняет O, ориентацию и каждое следующее ребро, значит все левые cross положительны. Пересечение внутренних полуплоскостей строго выпуклого контура содержит O строго внутри'),('given_center','O внутри по условию, это не надо выводить'),('three_vertices','Проверяем только три вершины')])
    for key,label in [('midpointX','x середины первой стороны'),('midpointY','y середины первой стороны'),('halfSide','Положительная половина стороны'),('radiusNumerator','Числитель R²=|O−A₀|² при знаменателе denominator²'),('radiusDenominator','Знаменатель R²'),('apothemNumerator','Числитель положительной апофемы r'),('apothemDenominator','Знаменатель r'),('perimeter','Периметр через формальные n,a'),('areaNumerator','Числитель площади через формальные n,a,c,s'),('areaDenominator','Знаменатель площади')]:e(key,label,('n','a','b','c','s'))
    choice('fanReason','Общий центр, равнобедренное разбиение и все касания',[('rotation_sss','T фиксирует O и переставляет все вершины, поэтому все OAᵢ равны одному R>0. O внутри: n треугольников покрывают фигуру без перекрытия; SSS делает их равными равнобедренными. На первой стороне проекция O — строгая середина; T переносит её на середины всех сторон с одной положительной r. Один диск лежит во всех внутренних полуплоскостях и касается всех n сторон'),('circumcircle_assumed','Равные радиусы и вписанный круг — исходное определение'),('one_triangle','Одного треугольника достаточно без соответствия остальных вершин')])
    for key,label in [('angleDenominator','Общий положительный знаменатель всех четырёх углов'),('centralNumerator','Числитель центрального угла'),('interiorNumerator','Числитель внутреннего угла'),('baseNumerator','Числитель угла при основании центрального треугольника'),('halfCentralNumerator','Числитель половины центрального угла')]:e(key,label,('n',))
    choice('angleReason','Почему угол между соседними радиусами — именно t?',[('positive_rotation','O внутри, а T поворачивает луч OAᵢ в OAᵢ₊₁ на 0<t<180°, поэтому центральный угол равен t. Сумма углов треугольника даёт два равных основания, а внутренний угол складывается из оснований двух соседних треугольников'),('reflex','Центральный угол всегда 360°−t')])
    choice('radiusReason','Связи радиусов и стороны из половины треугольника',[('right_half','Высота равнобедренного треугольника — медиана и биссектриса: R²=r²+(pa/2)², sin(t/2)=pa/(2R), cos(t/2)=r/R; значит 0<r<R. Эти связи выводятся после построения O'),('formula_given','Готовые формулы радиусов берутся как исходные данные')])
    for key,label in [('reflectionX','x отражения произвольной (x,y) в оси O–середина A₀A₁'),('reflectionY','y того же отражения')]:e(key,label,('a','b','x','y'))
    for key,label in [('rotationCount','Число различных вращений, включая тождественное'),('axisCount','Число различных осей отражения')]:e(key,label,('n',))
    choice('symmetryReason','Почему найденные симметрии охватывают весь контур?',[('dihedral_chain','Отражение фиксирует O, меняет A₀,A₁ и по равным сторонам/поворотам меняет весь контур в обратном порядке: Aᵢ→A₁₋ᵢ (индексы mod n). Степени T дают n различных вращений; TᵏS дают n различных отражений с осями через O под углами k·180°/n к первой оси. Любая симметрия задаётся образом одного ребра и его ориентацией, поэтому других нет. При нечётном n каждая ось проходит через вершину и середину противоположной стороны; при чётном n половина осей через противоположные вершины, половина через середины противоположных сторон'),('circle_all','Любая ось описанной окружности является осью многоугольника')])
    return out


def formulas(p,q):
    D='2*(1-c)';X=f'{2*q}*b*(1-c)+{p}*a*(1-c)';Y=f'{p}*a*s';tx=f'{q}*b*(1-c)+{p}*a'
    return dict(definition='convex_equal',interiorBalance='n*z-180*(n-2)',adjacentBalance='t+z-180',interiorWeight='-1',adjacentWeight='n',turnBalance='n*t-360',initialReason='vertex_fan',translationX=tx,translationY=f'-{q}*b*s',denominator=D,centerX=X,centerY=Y,
        fixedX=f'(1-c)*({X})+s*({Y})-({D})*({tx})',fixedXWeight=f'{p}*a',fixedY=f'-s*({X})+(1-c)*({Y})+({D})*{q}*b*s',leftNumerator=f'{p*p}*a^2*s',nextEdgeX='c*h-s*k',nextEdgeY='s*h+c*k',isometryWeight='h^2+k^2',chainReason='edge_induction',centerReason='fixed_support',
        midpointX=f'{q}*b+{p}*a/2',midpointY='0',halfSide=f'{p}*a/2',radiusNumerator=f'({p}*a*(1-c))^2+({Y})^2',radiusDenominator=f'({D})^2',apothemNumerator=Y,apothemDenominator=D,perimeter=f'{p}*n*a',areaNumerator=f'{p*p}*n*a^2*s',areaDenominator='4*(1-c)',fanReason='rotation_sss',angleDenominator='n',centralNumerator='360',interiorNumerator='180*(n-2)',baseNumerator='90*(n-2)',halfCentralNumerator='180',angleReason='positive_rotation',radiusReason='right_half',reflectionX=f'{2*q}*b+{p}*a-x',reflectionY='y',rotationCount='n',axisCount='n',symmetryReason='dihedral_chain')


def source(response):
    if not isinstance(response,dict) or response.get('kind')!='regular_polygon_proof':fail('Неизвестный формат общего доказательства многоугольника.')
    g=response.get('given')
    if not isinstance(g,dict) or set(g)!={'p','q','domain'} or g.get('domain')!=DOMAIN or any(type(g[k]) is not int or not 1<=g[k]<=10 for k in ('p','q')) or response.get('fields')!=fields():fail('Неверная область или схема общего доказательства.')
    return g['p'],g['q']


def polynomial(raw,names):
    value=Expression(raw,names)
    if not polynomial_syntax(value):fail('Запиши многочлен без переменных знаменателей и неположительных степеней.')
    numerator,denominator=value.value;zero=(0,)*len(names)
    if set(denominator)!={zero}:fail('Знаменатель выражения должен быть ненулевой числовой константой.')
    out={k:v/denominator[zero] for k,v in numerator.items() if v}
    if len(out)>96 or any(sum(k)>4 or max(v.numerator.bit_length(),v.denominator.bit_length())>192 for k,v in out.items()):fail('Нужны степень≤4, не более96 членов и короткие точные коэффициенты.')
    return out


def parse(raw,response):
    source(response)
    if not isinstance(raw,str) or not raw.strip() or len(raw)>8192:fail('Заполни сертификат целиком, до8192 знаков.')
    def unique(pairs):
        out={}
        for key,value in pairs:
            if key in out:fail('Повторяющиеся поля запрещены.')
            out[key]=value
        return out
    try:values=json.loads(raw,object_pairs_hook=unique)
    except (ValueError,RecursionError):fail('Не удалось прочитать общий сертификат.')
    schema=fields()
    if not isinstance(values,dict) or set(values)!={f['key'] for f in schema} or any(not isinstance(v,str) or not v.strip() or len(v)>160 for v in values.values()):fail('Нужны все поля без лишних, каждое строкой до160 знаков.')
    actual={}
    for f in schema:
        key=f['key'];value=values[key]
        if f['kind']=='choice':
            if value not in {o['value'] for o in f['options']}:fail('Выбери предусмотренное основание перехода.')
            actual[key]=value
        else:actual[key]=polynomial(value,f['variables'])
    return values,actual


def matches(raw,response,target=None):
    if raw is None:return False
    p,q=source(response);_,actual=parse(raw,response);expected=formulas(p,q)
    for f in fields():
        key=f['key'];wanted=polynomial(expected[key],f['variables']) if f['kind']=='expression' else expected[key]
        if actual[key]!=wanted:return False
    unit=polynomial('c^2+s^2-1',('a','b','c','s'))
    if actual['fixedX']!=multiply(actual['fixedXWeight'],unit) or actual['fixedY']:return False
    names=('c','s','h','k')
    isometry=polynomial('(c*h-s*k)^2+(s*h+c*k)^2-h^2-k^2',names)
    if isometry!=multiply(actual['isometryWeight'],polynomial('c^2+s^2-1',names)):return False
    pythagoras=add(multiply(actual['apothemNumerator'],actual['apothemNumerator']),multiply(multiply(actual['halfSide'],actual['halfSide']),actual['radiusDenominator']))
    if pythagoras!=actual['radiusNumerator']:return False
    turn=add(multiply(actual['interiorWeight'],actual['interiorBalance']),multiply(actual['adjacentWeight'],actual['adjacentBalance']))
    return turn==actual['turnBalance']


def describe(raw,response):
    try:
        values,_=parse(raw,response)
        return '; '.join(f['label']+': '+(next(o['label'] for o in f['options'] if o['value']==values[f['key']]) if f['kind']=='choice' else values[f['key']]) for f in fields())
    except (AnswerError,KeyError,ValueError,TypeError):return '—'


def whole_system(i,j):
    p,q=i+1,j+1;answer=formulas(p,q)
    prompt=(f'Докажи общую систему свойств из определения: произвольное целое n≥3, строго выпуклый простой правильный n-угольник A₀…Aₙ₋₁ против часовой стрелки; все стороны равны {p}a>0, все внутренние углы равны z. Наличие центра, описанной/вписанной окружностей, равенство радиусов и готовые формулы НЕ являются посылками. '
        f'Только для выбора координат A₀=({q}b,0), A₁=({q}b+{p}a,0); b произвольно, a>0. Сначала выведи внешний поворот t из триангуляции ИЗ ВЕРШИНЫ и смежности. Затем c=cos t,s=sin t: c²+s²=1,s>0,c<1 следуют из0<t≤120°. M(h,k)=(ch−sk,sh+ck). '
        'Сам построй T(X)=MX+v, переводящее A₀ в A₁; по равным сторонам и одинаковым направленным поворотам докажи индукцией T(Aᵢ)=Aᵢ₊₁ для ВСЕХ индексов mod n. Выведи единственную неподвижную O через числители координат и положительный denominator. fixedX,fixedY — числители O−T(O), первый допускает множитель единичного тождества. Докажи изометрию M общим свидетелем, затем строго внутреннее положение O через ВСЕ левые полуплоскости, а не рисунок. '
        'Только после этого выведи равные радиусы, n равных равнобедренных центральных треугольников и все n касаний реальных сторон, внутренний/центральный/основания/половинный углы, апофему и R², периметр и площадь. angleDenominator общий для всех четырёх углов; radiusDenominator относится к R². Обоснуй симметрии отражением контура в обратном порядке. '
        'Все буквы формальны; n не ограничен конечным набором, a>0,b любое, c,s — указанные функции выведенного t. Вводи многочлены, умножение через*, степень через^; знаменатели формул указывай отдельными полями. Числовые пробы не заменяют общий сертификат. В равенствах вводи левую часть, справа0. В формулировке right_half буква p означает заданный коэффициент стороны.')
    response={'kind':'regular_polygon_proof','given':{'p':p,'q':q,'domain':DOMAIN},'fields':fields()}
    return {'ru':prompt,'en':prompt,'response':response,'answer':json.dumps(answer,separators=(',',':')),
        'hints':['Начни с n·z=180°(n−2), t+z=180°; здесь центр не нужен.','Равные стороны и одинаковые направленные повороты позволяют одной изометрии продвинуть весь контур по индукции.','Реши (I−M)O=v; det(I−M)=2(1−c)>0. Проверь фиксированность и строгие внутренние полуплоскости.','Проекция O на первую сторону — её середина. Поворот переносит это доказательство на все n сторон, а не только три.'],
        'solution':['Триангуляция из вершины и смежность дают n·t=360°. Для целого n≥3 имеем0<t≤120°, s>0,c<1. Это вывод без предположения центра.',
            f'T(X)=MX+({q}b(1−c)+{p}a,−{q}bs). Равенство длин рёбер и одинаковый поворот дают индукцию T(Aᵢ)=Aᵢ₊₁; M сохраняет длину, поскольку c²+s²=1.',
            f'O=({q}b+{p}a/2,{p}as/[2(1−c)]). Положительный determinant даёт единственность. Левый cross первой стороны равен {p*p}a²s/[2(1−c)]>0; изометрия переносит его на каждую сторону. Выпуклость даёт строго внутреннюю O.',
            'T фиксирует O, поэтому все радиусы равны. SSS и внутренняя O дают разбиение на n равных равнобедренных треугольников без перекрытия. Проекция O — строгая середина первой стороны и, по T, каждой стороны; один r>0 даёт все n касаний и диск внутри.',
            'Центральный угол360°/n, внутренний180°(n−2)/n, основания90°(n−2)/n, половина центрального180°/n. В прямоугольной половине R²=r²+(pa/2)², sin(t/2)=pa/(2R), cos(t/2)=r/R, 0<r<R. P=npa,S=Pr/2.',
            'Отражение S(x,y)=(2qb+pa−x,y) фиксирует O, меняет A₀,A₁ и весь контур в обратном порядке. Tᵏ и TᵏS дают ровно n вращений и n отражений; оси различаются на180°/n. Полный сертификат: '+json.dumps(answer,ensure_ascii=False)+'.']}


BODY=material('Выведи центр и всю систему свойств правильного n-угольника из равенства сторон и углов, не предполагая окружность.',
    ('Правильный многоугольник здесь определяется как строго выпуклый простой многоугольник с равными сторонами и углами, n — любое целое≥3. Общий центр и цикличность надо доказать.',
     'Триангуляция из одной вершины даёт n·z=180°(n−2). Внешний угол t=180°−z, поэтому n·t=360°. Центр в этом выводе не используется.',
     'При одинаковых длинах рёбер и внешних поворотах одна прямая изометрия T продвигает весь упорядоченный контур по индукции. Её линейная часть — поворот на t, не нулевой при любом конечном n≥3.',
     'Система (I−M)O=v имеет determinant2(1−cos t)>0. Её единственная точка O фиксируется T. Положительный левый cross первого ребра и сохранение ориентации дают положительные cross всех рёбер; по выпуклости O строго внутри.',
     'Поворот вокруг O переставляет все вершины: они равноудалены от O и лежат на одной окружности. Только теперь n центральных треугольников дают разбиение; они равны по SSS и равнобедренны.',
     'Высота центрального треугольника попадает в середину стороны. T переносит контакт на каждую сторону, расстояние r>0 одно. Диск лежит во всех внутренних полуплоскостях. Это доказывает вписанную окружность с реальными n касаниями.',
     'Центральный угол360°/n, внутренний180°(n−2)/n. Из половины равнобедренного треугольника R²=r²+(a/2)², a=2Rsin(180°/n), r=Rcos(180°/n),0<r<R. Площадь S=Pr/2, периметр P=na.',
     'Отражение через O и середину стороны меняет направление всего контура. Вместе с n степенями T получаем n осей. При нечётном n ось соединяет вершину с серединой противоположной стороны; при чётном — противоположные вершины либо середины сторон.',
     'Проверка — ограниченный универсальный сертификат полиномиальных равенств и явно выбранных геометрических переходов; это не распознавание произвольного свободного доказательства и не проверка нескольких чисел.'),
    (('Как доказать наличие центра, не предполагая его?','Выведем одинаковый внешний поворот из триангуляции из вершины.','Одна изометрия переводит весь контур по индукции; её неподвижная точка O вычисляется из линейной системы.','Строгие внутренние полуплоскости доказывают положение O; лишь после этого вводим радиусы.'),
     ('Пятиугольник с равными сторонами a>0 и углами: докажи центр и пять касаний, не предполагая окружности.','Триангуляция из вершины даёт5z=540°, z=108°. Внешний поворот72°; равные рёбра и этот поворот задают одну изометрию T, переводящую каждую вершину в следующую по индукции.',
      'Положим A₀=(0,0),A₁=(a,0),c=cos72°,s=sin72°. Система (I−M)O=(a,0) имеет положительный determinant2(1−c), поэтому O=(a/2,as/[2(1−c)]) существует единственно и фиксируется T.',
      'Левый cross первой стороны равенa²s/[2(1−c)]>0. T переносит это на каждую из пяти сторон, поэтому выпуклость помещает O строго внутрь. Теперь T сохраняет все OAᵢ: пять вершин лежат на одной окружности, пять центральных треугольников равны поSSS.',
      'Проекция O на A₀A₁ — его строгая середина, расстояниеr=as/[2(1−c)]>0. Поворот переносит середину и перпендикуляр на все пять сторон; диск лежит во всех внутренних полуплоскостях. Так выведены центр и все пять реальных касаний, а не постулированы числовым рисунком.')),
    (('Беру центр и равные радиусы как определение.','В этом задании определение — равные стороны и углы; центр надо построить и доказать.'),('Проверяю только три вершины или три касания.','Индукция должна охватить все n вершин и сторон.'),('Доказываю только n=3,4,6.','n формально и может быть любым целым≥3.')),
    (('Почему это не цикличный вывод?','Первый fan строится из вершины; центральный fan разрешён только после вывода O из изометрии и полуплоскостей.'),('Достаточно ли одинаковых длин сторон?','Нет: используется также одинаковый внутренний угол и строгая выпуклость.')))
TOPICS=[{'id':TOPIC_ID,'grade':9,'section':'Общие свойства правильных многоугольников','title':'Сначала докажи центр: общий правильный n-угольник','description':BODY['intro'],'formula':'','lesson':BODY,'order':426,'sat':'','satReady':False,'prerequisites':['g9-course-regular-polygons']}]
FAMILIES={TOPIC_ID:(whole_system,)}
LEVELS_BY_TOPIC={TOPIC_ID:('hard',)}
GOAL_EVIDENCE=[{'subject':'geometry','code':'9.1.2.2','topic':TOPIC_ID,'status':'F','evidence':'Для произвольного целого n≥3 авторский общий сертификат начинает с равных сторон/углов строго выпуклого простого контура. Триангуляция из вершины выводит внешний поворот; изометрия и индукция по всем рёбрам строят уникальную неподвижную O. Точные fixed-point тождества и все внутренние полуплоскости доказывают центр внутри без предположения цикличности. Далее SSS даёт равнобедренное разбиение, общие углы, равные радиусы, апофему, все n касаний, связи радиусов/стороны, площадь и n осей/вращений. Проверяется bounded сертификат, не произвольный свободный язык.'}]
