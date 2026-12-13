"""Any authored contour of the requested class, checked with exact predicates."""
import itertools
import json
from fractions import Fraction as Q

from . import exact_radicals as E
from .curriculum_extensions import material
from .grading import AnswerError

TOPIC_ID='g8-authored-polygon-contours';LEGACY_LESSONS={}
CLASSES={'convex':'Выпуклый многоугольник','concave':'Невыпуклый простой многоугольник','crossed':'Самопересекающаяся замкнутая ломаная'}
LETTERS='ABCDEFG'
BASE={4:((0,0),(6,0),(6,6),(0,6)),5:((0,0),(6,0),(8,3),(6,6),(0,6)),6:((0,0),(6,0),(8,3),(6,6),(0,6),(-2,3)),7:((0,0),(4,-1),(7,1),(8,4),(5,7),(1,6),(-1,3))}
def number(raw):
    if not isinstance(raw,str) or not raw.strip() or len(raw)>80:raise AnswerError('Координата вводится точным числом или дробью до 80 знаков.')
    value=E.parse(raw).as_fraction()
    if abs(value)>10000:raise AnswerError('Координаты должны быть в пределах 10000.')
    return value
def source(response):
    if not isinstance(response,dict) or response.get('kind')!='polygon_draw' or type(response.get('n')) is not int or not 4<=response['n']<=7 or response.get('requested') not in tuple(CLASSES):raise AnswerError('Неизвестное задание на собственный контур.')
    anchor=response.get('anchor')
    if not isinstance(anchor,list) or len(anchor)!=2:raise AnswerError('Нужна исходная точка A.')
    return response['n'],tuple(number(value) for value in anchor),response['requested']
def turn(a,b,c):return (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
def on_segment(a,b,p):return turn(a,b,p)==0 and min(a[0],b[0])<=p[0]<=max(a[0],b[0]) and min(a[1],b[1])<=p[1]<=max(a[1],b[1])
def edge_relation(a,b,c,d):
    u,v,w,z=turn(a,b,c),turn(a,b,d),turn(c,d,a),turn(c,d,b)
    if u*v<0 and w*z<0:return 'cross'
    if any((value==0 and on_segment(start,end,point)) for value,start,end,point in ((u,a,b,c),(v,a,b,d),(w,c,d,a),(z,c,d,b))):return 'touch'
    return 'disjoint'
def classify(points):
    n=len(points)
    if len(set(points))!=n:return None
    turns=[turn(points[i-1],points[i],points[(i+1)%n]) for i in range(n)]
    if any(value==0 for value in turns):return None
    crossings=0
    for i,j in itertools.combinations(range(n),2):
        if (i-j)%n in (1,n-1):continue
        relation=edge_relation(points[i],points[(i+1)%n],points[j],points[(j+1)%n])
        if relation=='touch':return None
        crossings+=relation=='cross'
    if crossings:return 'crossed'
    area2=sum(points[i][0]*points[(i+1)%n][1]-points[i][1]*points[(i+1)%n][0] for i in range(n))
    if area2==0:return None
    return 'convex' if all(value>0 for value in turns) or all(value<0 for value in turns) else 'concave'
def pair_code(i,j):return ''.join(sorted((LETTERS[i],LETTERS[j])))
def side_codes(n):return {pair_code(i,(i+1)%n) for i in range(n)}
def diagonal_codes(n):return {pair_code(i,j) for i,j in itertools.combinations(range(n),2)}-side_codes(n)
def parse(raw,response):
    n,_,_=source(response)
    if not isinstance(raw,str) or not raw.strip() or len(raw)>4096:raise AnswerError('Заполни вершины, класс и все пары; предел ответа 4096 знаков.')
    def unique(pairs):
        result=dict(pairs)
        if len(result)!=len(pairs):raise AnswerError('Поля контура не должны повторяться.')
        return result
    try:value=json.loads(raw,object_pairs_hook=unique)
    except (ValueError,RecursionError):raise AnswerError('Не удалось прочитать собственный контур.') from None
    if not isinstance(value,dict) or set(value)!={'vertices','isPolygon','convexity','sides','diagonals'}:raise AnswerError('Нужны вершины, распознавание многоугольника, выпуклость, стороны и диагонали.')
    rows=value['vertices']
    if not isinstance(rows,list) or len(rows)!=n:raise AnswerError('Число введённых вершин должно совпадать с заданным.')
    points=[]
    for row in rows:
        if not isinstance(row,dict) or set(row)!={'x','y'}:raise AnswerError('Каждая вершина задаётся ровно координатами x и y.')
        points.append((number(row['x']),number(row['y'])))
    if value['isPolygon'] not in ('yes','no') or value['convexity'] not in ('convex','concave','not_polygon'):raise AnswerError('Укажи, является ли контур простым многоугольником, и его вид.')
    def pairs(key):
        items=value[key]
        if not isinstance(items,list) or len(items)>21:raise AnswerError('Пары вершин вводятся списком без повторений.')
        result=set()
        for item in items:
            if not isinstance(item,str) or len(item)!=2 or item[0]==item[1] or any(letter not in LETTERS[:n] for letter in item):raise AnswerError('Пара состоит из двух разных имён вершин этого контура.')
            canonical=''.join(sorted(item))
            if canonical in result:raise AnswerError('Одна пара не должна повторяться, включая обратный порядок букв.')
            result.add(canonical)
        return result
    return points,value['isPolygon'],value['convexity'],pairs('sides'),pairs('diagonals')
def matches(raw,response,target=None):
    if raw is None:return False
    n,anchor,requested=source(response);points,is_polygon,convexity,sides,diagonals=parse(raw,response)
    if points[0]!=anchor or any(abs(coordinate-anchor[axis])>12 for point in points for axis,coordinate in enumerate(point)):return False
    actual=classify(points)
    if actual is None or actual!=requested:return False
    polygon=actual!='crossed'
    return is_polygon==('yes' if polygon else 'no') and convexity==(actual if polygon else 'not_polygon') and sides==side_codes(n) and diagonals==(diagonal_codes(n) if polygon else set())
def describe(raw,response):
    if raw is None:return '—'
    try:
        points,is_polygon,convexity,sides,diagonals=parse(raw,response)
        return '; '.join(LETTERS[index]+'('+str(point[0])+'; '+str(point[1])+')' for index,point in enumerate(points))+'; простой многоугольник: '+{'yes':'да','no':'нет'}[is_polygon]+'; '+{'convex':'выпуклый','concave':'невыпуклый','not_polygon':'не является простым многоугольником'}[convexity]+'; стороны/звенья: '+', '.join(sorted(sides))+'; диагонали: '+(', '.join(sorted(diagonals)) or 'нет')
    except (AnswerError,TypeError,ValueError):return '—'
def make(i,j,requested):
    n=4+i%4;anchor=(Q(i-5),Q(j-4));points=list(BASE[n])
    if requested=='concave':points[2 if n<7 else 3]=(2,1) if n==4 else (2,2) if n<7 else (3,2)
    if requested=='crossed':points[1],points[2]=points[2],points[1]
    transformed=[]
    for x,y in points:
        if i%2:x=-x
        for _ in range(j%4):x,y=-y,x
        transformed.append((Q(x)+anchor[0],Q(y)+anchor[1]))
    assert classify(transformed)==requested
    response={'kind':'polygon_draw','n':n,'anchor':[str(value) for value in anchor],'requested':requested}
    polygon=requested!='crossed';answer={'vertices':[{'x':str(x),'y':str(y)} for x,y in transformed],'isPolygon':'yes' if polygon else 'no','convexity':requested if polygon else 'not_polygon','sides':sorted(side_codes(n)),'diagonals':sorted(diagonal_codes(n)) if polygon else []}
    prompt='Создай собственный контур из '+str(n)+' вершин '+','.join(LETTERS[:n])+': '+CLASSES[requested].lower()+'. Вершина A закреплена в ('+str(anchor[0])+';'+str(anchor[1])+'); все x должны отличаться от xA не больше чем на12, все y — от yA не больше чем на12. Остальные вершины выбери сам: принимается ЛЮБОЙ правильный контур этого класса. Вершины идут в написанном порядке, последняя соединяется с A. Координаты точные, дроби допустимы. Все вершины различны, соседние звенья не лежат на одной прямой; наложения, касания несоседних звеньев и попадание вершины на чужое звено запрещены. Для самопересекающейся ломаной нужны настоящие пересечения внутренних точек звеньев. Отметь все стороны/звенья и все диагонали многоугольника; диагонали могут выходить наружу невыпуклой фигуры. Для самопересекающейся ломаной выбери «не многоугольник» и не назначай диагонали многоугольника. Площадь самопересекающегося контура без дополнительного правила заполнения здесь не определяем.'
    return {'ru':prompt,'en':prompt,'response':response,'answer':json.dumps(answer,separators=(',',':')),'hints':['Рисунок показывает только твои вершины и отмеченные пары. Направление обхода может быть любым.','Диагональ соединяет любые две несоседние вершины простого многоугольника, даже если часть диагонали лежит снаружи.'],'solution':['Первую вершину ставим в заданную A; остальные выбираем самостоятельно в разрешённом квадрате. Контур замыкается только последним звеном к A.','Проверяем отсутствие повторов, выпрямленных соседних звеньев, касаний и наложений. Настоящее пересечение несоседних звеньев исключает простой многоугольник.','Для простого контура одинаковые строгие направления всех поворотов дают выпуклость; разные — невыпуклость. Число сторон равно числу вершин, все стороны отмечаются отдельно.','Все пары несоседних вершин — диагонали, их n(n−3)/2. Для самопересекающейся ломаной не применяем определения диагоналей и площади простого многоугольника. Один допустимый пример приведён ниже, но ответ с ним не сравнивается: проверяются свойства твоего собственного контура.',json.dumps(answer,ensure_ascii=False)]}
def convex(i,j):return make(i,j,'convex')
def concave(i,j):return make(i,j,'concave')
def crossed(i,j):return make(i,j,'crossed')
BODY=material('Нарисуй собственный контур, назови все стороны и диагонали и проверь его по точным геометрическим условиям.',
 ('Вершины простого многоугольника различны; последовательные стороны образуют замкнутый контур, имеют только общую вершину, несоседние стороны не пересекаются. В этом уроке соседние стороны не лежат на одной прямой: лишняя точка на прямом звене не считается новой вершиной.',
  'Выпуклый многоугольник лежит по одну сторону от прямой каждой стороны; эквивалентно все внутренние углы меньше180°. У невыпуклого простого многоугольника есть внутренний угол больше180°. Повороты при обходе выпуклого контура все одного знака; обход по часовой стрелке тоже допустим.',
  'Самопересекающаяся замкнутая ломаная в этом уроке не является простым многоугольником. Её перекрёстные звенья не становятся новыми вершинами автоматически. Для площади такого рисунка нужно отдельно выбрать правило заполнения; подписанная сумма по формуле координат может взаимно сократиться и не задаёт площадь нарисованных частей.',
  'Стороны соединяют соседние вершины, включая последнюю с первой. Диагонали — все пары несоседних вершин. Их n(n−3)/2: от каждой вершины можно провести n−3, каждая пара посчитана дважды. В невыпуклом многоугольнике диагональ может частично лежать вне фигуры.',
  'Для координатных проверок поворот задаётся определителем (B−A)×(C−A). Пересечение внутренних точек двух отрезков требует, чтобы их концы лежали строго по разные стороны прямой другого отрезка. Нулевая ориентация требует отдельной проверки касания/наложения и не считается настоящим перекрёстным пересечением.',
  'Здесь принимается любой собственный контур требуемого класса с заданной A и в разрешённом квадрате. Ни одна оставшаяся вершина, сторона или диагональ не заполняется автоматически. Порядок ввода задаёт границу; две независимые группы отметок позволяют отдельно показать знание сторон и диагоналей.'),
 (('A(0;0),B(4;0),C(4;3),D(0;3).','Контур простой, все повороты положительны: выпуклый.','Стороны AB,BC,CD,AD; диагонали AC,BD.','Обход A,D,C,B тоже даёт выпуклую фигуру, хотя знаки всех поворотов поменяются.'),
  ('A(0;0),B(6;0),C(2;1),D(0;6).','Контур не имеет самопересечений; поворот при C имеет противоположный знак.','Это невыпуклый простой четырёхугольник.','Его диагонали всё равно AC и BD; положение BD вне части фигуры не отменяет определения.'),
  ('A(0;0),B(4;3),C(4;0),D(0;3).','AB и CD пересекаются во внутренних точках.','Это самопересекающаяся замкнутая ломаная, не простой четырёхугольник.','Звенья AB,BC,CD,AD сохраняются. Диагонали простого многоугольника и площадь без правила заполнения здесь не назначаются.'),
  ('A(0;0),B(2;0),C(4;0),D(0;3).','A,B,C на одной прямой; два соседних звена не образуют новый угол при B.','В этом формате такой контур не принимается как четырёхугольник.','Сдвиг B с прямой должен также сохранить требуемую выпуклость и отсутствие пересечений.')),
 (('Считаю только пересечения линий, не отрезков.','Нужно проверить попадание точки пересечения внутрь обоих звеньев.'),('Внешняя диагональ невыпуклой фигуры не считается.','Определение использует несоседние вершины, а не внутренность диагонали.'),('У бантика площадь по координатам0, значит частей нет.','Подписанные площади могут сократиться; площадь самопересекающегося контура требует соглашения.')),
 (('Сколько диагоналей у семиугольника?','7·4/2=14.'),('Что замыкает контур?','Звено последней вершины к первой.'),('Выпуклость зависит от направления обхода?','Нет, меняется лишь общий знак поворотов.')))
TOPICS=[{'id':TOPIC_ID,'grade':8,'section':'Многоугольники и собственные чертежи','title':'Свой многоугольник: контур, выпуклость и все диагонали','description':BODY['intro'],'formula':r'$d=\frac{n(n-3)}2$','lesson':BODY,'order':445,'sat':'','satReady':False,'prerequisites':['g8-course-quadrilaterals']}]
FAMILIES={TOPIC_ID:(convex,concave,crossed)}
LEVELS_BY_TOPIC={TOPIC_ID:('hard',)*3}
GOAL_EVIDENCE=[{'subject':'geometry','code':'8.1.1.1','topic':TOPIC_ID,'status':'F','evidence':'Принимается любой самостоятельно заданный выпуклый/невыпуклый простой контур и настоящий самопересекающийся контрпример в точных рациональных координатах. Явно вводятся все вершины, стороны/звенья и диагонали. Проверяются замкнутый порядок, пересечения, касания, наложения, повороты, повторные вершины и все несоседние пары; площадь самопересечений без правила заполнения не определяется.'}]
