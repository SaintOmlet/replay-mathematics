"""Exact authored polygon dissections and general area derivations.

Convex submitted pieces are checked against an exact ear triangulation of each
simple source/target polygon. Containment, zero interior overlaps and equality
of covered areas certify equality of the closed regions: a nonempty missing
relative interior neighbourhood would have positive area. Orthogonal rational
maps certify congruence of every actual piece, not just equality of two totals.
"""
import json
from fractions import Fraction as Q

from .curriculum_extensions import material
from .expressions import Expression,polynomial_syntax
from .grading import AnswerError,parse_number

TOPIC_ID='g8-authored-area-dissections';LEGACY_LESSONS={}
MODES=('parallelogram','rectangle_rearrange','concave_l','triangle','trapezoid','rhombus','parallelogram_formula')
MAX_PIECES=8


def fail(message='Не удалось проверить точное разбиение площади.'):
    raise AnswerError(message)


def cross(a,b,c):return (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
def twice_area(polygon):return sum(p[0]*q[1]-p[1]*q[0] for p,q in zip(polygon,polygon[1:]+polygon[:1]))
def area(polygon):return abs(twice_area(polygon))/2 if polygon else Q(0)


def simplified(polygon):
    points=[]
    for p in polygon:
        if not points or p!=points[-1]:points.append(p)
    if len(points)>1 and points[0]==points[-1]:points.pop()
    changed=True
    while changed and len(points)>=3:
        changed=False
        for i in range(len(points)):
            if cross(points[i-1],points[i],points[(i+1)%len(points)])==0:
                points.pop(i);changed=True;break
    return points if len(points)>=3 and area(points)>0 else []


def ccw(points):return points if twice_area(points)>0 else list(reversed(points))


def clip_left(polygon,a,b):
    if not polygon:return []
    result=[];previous=polygon[-1];dp=cross(a,b,previous)
    for current in polygon:
        dc=cross(a,b,current)
        if (dp>=0)!=(dc>=0):
            t=dp/(dp-dc);result.append(tuple(previous[k]+t*(current[k]-previous[k]) for k in range(2)))
        if dc>=0:result.append(current)
        previous,dp=current,dc
    return simplified(result)


def intersection(first,second):
    result=ccw(first)
    for a,b in zip(ccw(second),ccw(second)[1:]+ccw(second)[:1]):result=clip_left(result,a,b)
    return result


def on_segment(p,a,b):return cross(a,b,p)==0 and all(min(a[k],b[k])<=p[k]<=max(a[k],b[k]) for k in range(2))


def intersect_edges(a,b,c,d):
    first,second,third,fourth=cross(a,b,c),cross(a,b,d),cross(c,d,a),cross(c,d,b)
    return first*second<0 and third*fourth<0 or any(on_segment(p,u,v) for p,u,v in ((a,c,d),(b,c,d),(c,a,b),(d,a,b)))


def simple_polygon(points):
    if not 3<=len(points)<=8 or len(set(points))!=len(points) or not area(points):fail('Контур должен быть простым невырожденным многоугольником.')
    n=len(points)
    for i in range(n):
        if cross(points[i-1],points[i],points[(i+1)%n])==0:fail('Соседние стороны не должны лежать на одной прямой.')
        for j in range(i+1,n):
            if j==i+1 or i==0 and j==n-1:continue
            if intersect_edges(points[i],points[(i+1)%n],points[j],points[(j+1)%n]):fail('Стороны контура пересекаются или касаются вне общей вершины.')
    return ccw(points)


def triangles(polygon):
    points=simple_polygon(polygon);result=[]
    while len(points)>3:
        for i in range(len(points)):
            a,b,c=points[i-1],points[i],points[(i+1)%len(points)]
            if cross(a,b,c)<=0:continue
            if any(all(cross(u,v,p)>=0 for u,v in ((a,b),(b,c),(c,a))) for k,p in enumerate(points) if k not in ((i-1)%len(points),i,(i+1)%len(points))):continue
            result.append([a,b,c]);points=points[:i]+points[i+1:];break
        else:fail('Не удалось получить точное разбиение исходного контура.')
    return result+[points]


def contained(piece,container_triangles):return sum((area(intersection(piece,t)) for t in container_triangles),Q(0))==area(piece)


def transform(point,piece):
    x,y=point;return piece['a']*x+piece['b']*y+piece['tx'],piece['c']*x+piece['d']*y+piece['ty']


def geometry(mode,i,j):
    if mode in ('parallelogram','parallelogram_formula'):
        w,h=Q(10+i),Q(3+j);t=Q(j-4,5)*w
        return [(0,0),(w,0),(w+t,h),(t,h)],[(0,0),(w,0),(w,h),(0,h)],1,{'width':w,'height':h,'shift':t}
    if mode=='rhombus':
        w,h=Q(3+i,2),Q(2+j,3)
        return [(-w,0),(0,-h),(w,0),(0,h)],[(0,0),(2*w,0),(2*w,h),(0,h)],1,{'width':w,'height':h}
    if mode=='rectangle_rearrange':
        w,h=Q(3+i),Q(2+j)
        return [(0,0),(2*w,0),(2*w,h),(0,h)],[(0,0),(w,0),(w,2*h),(0,2*h)],1,{'width':w,'height':h}
    if mode=='concave_l':
        w,h=Q(3+i),Q(2+j)
        return [(0,0),(2*w,0),(2*w,h),(w,h),(w,2*h),(0,2*h)],[(0,0),(3*w,0),(3*w,h),(0,h)],1,{'width':w,'height':h}
    if mode=='triangle':
        a,h=Q(6+i),Q(3+j);t=Q(j-4,3)*a
        return [(0,0),(a,0),(t,h)],[(0,0),(a,0),(a,h),(0,h)],2,{'a':a,'height':h,'shift':t,'width':a,'copyX':a+t}
    a,b,h=Q(7+i),Q(2+j%4),Q(3+j);t=Q(j-4,4)*(a+b)
    return [(0,0),(a,0),(t+b,h),(t,h)],[(0,0),(a+b,0),(a+b,h),(0,h)],2,{'a':a,'b':b,'height':h,'shift':t,'width':a+b,'copyX':a+b+t}


def expr(key,label):return {'key':key,'kind':'expression','label':label}
def choose(key,label,options):return {'key':key,'kind':'choice','label':label,'options':[{'value':v,'label':t} for v,t in options]}


def proof_fields(mode):
    if mode=='rhombus':
        fields=[expr(key,label) for key,label in [('halfA','Половина диагонали a в общем выводе'),('halfB','Половина диагонали b'),('pieceArea','Площадь одного из четырёх треугольников от диагоналей'),('rectangleWidth','Ширина собранного прямоугольника через диагональ a'),('rectangleHeight','Высота собранного прямоугольника через диагональ b'),('wholeArea','Площадь собранного прямоугольника'),('area','Общая площадь ромба через диагонали a,b')]]
        fields += [{'key':'pieceCount','kind':'number','label':'Сколько треугольников образуют диагонали в общем выводе?'}]
        fields.append(choose('reason','Почему такое разбиение обосновывает формулу для любого ромба?',[('diagonals','Диагонали перпендикулярны и делятся пополам; четыре прямоугольных треугольника с катетами a/2,b/2 собираются движениями без наложений'),('rectangle','Все ромбы являются прямоугольниками'),('given_formula','Достаточно принять саму доказываемую формулу')]))
    elif mode=='parallelogram_formula':
        fields=[expr(key,label) for key,label in [('base','Основание параллелограмма и прямоугольника'),('height','Перпендикулярная высота'),('footX','x основания перпендикуляра из D(t,h)'),('footY','y основания перпендикуляра'),('perpDot','Скалярное произведение основания и высоты'),('wrapPeriod','Период горизонтального переноса полос'),('wholeArea','Площадь собранного прямоугольника'),('area','Площадь исходного параллелограмма')]]
        fields.append(choose('reason','Почему вывод работает при любом действительном сдвиге t?',[('finite_wrap','Конечные вертикальные полосы ширины a переносятся на целые периоды без наложений: любой горизонтальный срез параллелограмма имеет длину a'),('internal_only','Основание высоты обязательно внутри стороны'),('given_formula','Саму формулу площади можно принять как посылку')]))
    elif mode in ('triangle','trapezoid'):
        fields=[expr(k,t) for k,t in [('copyX','x-сдвиг общего полуповорота (−x+copyX;−y+copyY)'),('copyY','y-сдвиг общего полуповорота'),('base','Основание достроенного параллелограмма/прямоугольника'),('height','Перпендикулярная высота между основаниями'),('footX','x основания перпендикуляра из C (для треугольника) или D (для трапеции)'),('footY','y основания перпендикуляра'),('perpDot','Скалярное произведение вектора основания и вектора высоты'),('wrapPeriod','Период горизонтального переноса полос'),('wholeArea','Площадь прямоугольника после сборки'),('area','Площадь ОДНОГО исходного многоугольника')]]
        fields.append(choose('reason','Почему общий вывод верен при любом действительном сдвиге t?', [('finite_wrap','Полуповорот даёт вторую равную копию; конечные вертикальные полосы ширины основания переводятся на целые периоды без перекрытий, поскольку каждый горизонтальный срез параллелограмма имеет эту ширину'),('internal_only','Высота обязана проходить внутри фигуры'),('target_formula','Просто принять доказываемую формулу площади')] ))
    else:
        fields=[{'key':key,'kind':'number','label':label} for key,label in [('sourceArea','Площадь одной исходной фигуры'),('targetArea','Площадь итоговой фигуры'),('pieceSum','Сумма площадей всех твоих частей'),('unitSquare','Площадь квадрата со стороной1 в выбранной единице длины')]]
        fields.extend([choose('positivity','Свойство невырожденной области',[('positive','Площадь положительна; части с нулевой площадью не заменяют область'),('signed','Площадь может стать отрицательной при обходе по часовой стрелке')]),choose('congruence','Почему площадь каждой части сохраняется?', [('isometry','Каждая часть перенесена одним движением; ортогональная матрица проверена для всех её вершин'),('equal_total','Достаточно совпадения суммарных чисел')]),choose('additivity','Когда допустимо сложить площади частей?', [('disjoint_cover','Проверены полное покрытие исходной/итоговой области и отсутствие пересечений внутренних частей'),('overlap_ok','Перекрытие внутренних частей допустимо')]),choose('distinction','Что устанавливает именно предъявленное разбиение?', [('certificate','Равновеликость и равносоставленность данными частями; одно равенство чисел не удостоверяет эти разрезы и движения'),('numbers_only','Любое разбиение правильно, если числа площадей равны')])])
    return fields+[choose('units','Размерность площади',[('square','Квадрат выбранной единицы длины'),('length','Единица длины'),('unitless','Безразмерное число')])]


def source(response):
    if not isinstance(response,dict) or response.get('kind')!='area_dissection':fail('Неизвестный формат разбиения.')
    g=response.get('given')
    if not isinstance(g,dict) or set(g)!={'mode','p','q'} or g.get('mode') not in MODES or any(type(g[k]) is not int or not 0<=g[k]<=9 for k in ('p','q')):fail('Неверные параметры разбиения.')
    mode=g['mode'];original,target,copies,params=geometry(mode,g['p'],g['q'])
    if response.get('proofFields')!=proof_fields(mode) or type(response.get('sourceCopies')) is not int or response.get('sourceCopies')!=copies or response.get('source')!=[[str(Q(v)) for v in p] for p in original] or response.get('target')!=[[str(Q(v)) for v in p] for p in target]:fail('Состав исходных контуров и полей изменён.')
    return mode,[tuple(map(Q,p)) for p in original],[tuple(map(Q,p)) for p in target],copies,params


def rational(raw):
    if not isinstance(raw,str) or not raw.strip() or len(raw)>80:fail('Координата или коэффициент — короткое точное число.')
    value=parse_number(raw)
    if value is None or abs(value)>10000 or max(value.numerator.bit_length(),value.denominator.bit_length())>48:fail('Нужны рациональные координаты/коэффициенты в пределах10000.')
    return value


def polynomial(raw,mode):
    names=('a','b') if mode=='rhombus' else ('a','h','t') if mode in ('triangle','parallelogram_formula') else ('a','b','h','t');value=Expression(raw,names)
    if not polynomial_syntax(value):fail('В общем выводе нужны многочлены без переменных знаменателей и скрытых исключений.')
    numerator,denominator=value.value;zero=(0,)*len(names)
    if set(denominator)!={zero}:fail('Только ненулевой числовой знаменатель.')
    result={p:c/denominator[zero] for p,c in numerator.items() if c}
    if len(result)>32 or any(sum(p)>3 for p in result):fail('Общий вывод ограничен степенью3 и32 слагаемыми.')
    return result


def parse(raw,response):
    mode,original,target,copies,params=source(response)
    if not isinstance(raw,str) or not raw.strip() or len(raw)>8192:fail('Заполни разбиение и вывод, вместе до8192 знаков.')
    def unique(pairs):
        out={}
        for key,value in pairs:
            if key in out:fail('Повторяющиеся поля разбиения запрещены.')
            out[key]=value
        return out
    try:values=json.loads(raw,object_pairs_hook=unique)
    except (ValueError,RecursionError):fail('Не удалось прочитать части и движения.')
    if not isinstance(values,dict) or set(values)!={'pieces','proof'} or not isinstance(values['pieces'],list) or not 2<=len(values['pieces'])<=MAX_PIECES:fail('Нужны от2до8 действительных частей и полный вывод.')
    pieces=[]
    for p in values['pieces']:
        if not isinstance(p,dict) or set(p)!={'copy','vertices','a','b','c','d','tx','ty'} or p['copy'] not in [str(k) for k in range(copies)]:fail('У каждой части выбери исходную копию и задай все поля движения.')
        text=p['vertices']
        if not isinstance(text,str) or len(text)>600:fail('Вершины части — до600 знаков.')
        rows=[row.strip() for row in text.replace('\n','|').split('|') if row.strip()]
        if not 3<=len(rows)<=6:fail('Каждая часть — выпуклый многоугольник с3–6 вершинами.')
        points=[]
        for row in rows:
            xy=row.split(';')
            if len(xy)!=2:fail('Вершины вводятся x;y, по одной строке или через |.')
            points.append(tuple(map(rational,xy)))
        polygon=simple_polygon(points)
        if any(cross(polygon[n-1],polygon[n],polygon[(n+1)%len(polygon)])<=0 for n in range(len(polygon))):fail('Каждая отдельная часть должна быть строго выпуклой; вогнутую раздели ещё.')
        piece={key:rational(p[key]) for key in ('a','b','c','d','tx','ty')};piece.update(copy=int(p['copy']),vertices=polygon)
        a,b,c,d=(piece[key] for key in ('a','b','c','d'))
        if a*a+c*c!=1 or b*b+d*d!=1 or a*b+c*d!=0 or abs(a*d-b*c)!=1:fail('Матрица каждой части должна задавать движение: ортогональные единичные столбцы, определитель±1.')
        piece['image']=ccw([transform(point,piece) for point in polygon]);pieces.append(piece)
    proof=values['proof'];schema=proof_fields(mode)
    if not isinstance(proof,dict) or set(proof)!={f['key'] for f in schema}:fail('Нужны все поля вывода площади без лишних.')
    parsed={}
    for f in schema:
        key=f['key'];value=proof[key]
        if not isinstance(value,str) or not value.strip() or len(value)>160:fail('Каждое поле вывода — непустая строка до160 знаков.')
        if f['kind']=='choice':
            if value not in {o['value'] for o in f['options']}:fail('Выбери предложенное геометрическое обоснование.')
            parsed[key]=value
        elif f['kind']=='number':parsed[key]=rational(value)
        else:parsed[key]=polynomial(value,mode)
    return values,pieces,parsed


def proof_answer(mode,original,target):
    if mode=='rhombus':return dict(halfA='a/2',halfB='b/2',pieceArea='a*b/8',rectangleWidth='a',rectangleHeight='b/2',wholeArea='a*b/2',area='a*b/2',pieceCount='4',reason='diagonals',units='square')
    if mode=='parallelogram_formula':return dict(base='a',height='h',footX='t',footY='0',perpDot='0',wrapPeriod='a',wholeArea='a*h',area='a*h',reason='finite_wrap',units='square')
    if mode in ('triangle','trapezoid'):
        base='a' if mode=='triangle' else 'a+b'
        return {'copyX':'a+t' if mode=='triangle' else 'a+b+t','copyY':'h','base':base,'height':'h','footX':'t','footY':'0','perpDot':'0','wrapPeriod':base,'wholeArea':f'({base})*h','area':f'({base})*h/2','reason':'finite_wrap','units':'square'}
    return dict(sourceArea=str(area(original)),targetArea=str(area(target)),pieceSum=str(area(original)),unitSquare='1',positivity='positive',congruence='isometry',additivity='disjoint_cover',distinction='certificate',units='square')


def matches(raw,response,target_key=None):
    if raw is None:return False
    mode,original,target,copies,_=source(response);_,pieces,proof=parse(raw,response);source_triangles,target_triangles=triangles(original),triangles(target)
    for p in pieces:
        if not contained(p['vertices'],source_triangles) or not contained(p['image'],target_triangles):return False
    for index,p in enumerate(pieces):
        for q in pieces[index+1:]:
            if p['copy']==q['copy'] and area(intersection(p['vertices'],q['vertices']))>0:return False
            if area(intersection(p['image'],q['image']))>0:return False
    if any(sum((area(p['vertices']) for p in pieces if p['copy']==k),Q(0))!=area(original) for k in range(copies)):return False
    if sum((area(p['image']) for p in pieces),Q(0))!=area(target):return False
    expected=proof_answer(mode,original,target)
    for f in proof_fields(mode):
        key=f['key'];value=expected[key]
        if proof[key]!=(polynomial(value,mode) if f['kind']=='expression' else Q(value) if f['kind']=='number' else value):return False
    return True


def describe(raw,response):
    try:
        values,pieces,_=parse(raw,response)
        return str(len(pieces))+' собственных частей; '+ '; '.join(
            f['label']+': '+(next(option['label'] for option in f['options'] if option['value']==values['proof'][f['key']])
                              if f['kind']=='choice' else values['proof'][f['key']])
            for f in response['proofFields'])
    except (AnswerError,ValueError,KeyError,TypeError):return '—'


def encode_piece(points,copy=0,a=1,b=0,c=0,d=1,tx=0,ty=0):
    return {'copy':str(copy),'vertices':' | '.join(str(Q(x))+';'+str(Q(y)) for x,y in points),**{key:str(Q(v)) for key,v in zip(('a','b','c','d','tx','ty'),(a,b,c,d,tx,ty))}}


def wrapped_pieces(original,copies,params):
    width,height=params['width'],params['height'];pieces=[]
    for copy in range(copies):
        shift=params.get('copyX',0) if copy else 0
        placed=[(shift-x,height-y) for x,y in original] if copy else original
        low=(min(p[0] for p in placed)/width).__floor__();high=(max(p[0] for p in placed)/width).__ceil__()
        for k in range(low,high):
            left,right=k*width,(k+1)*width
            part=clip_left(ccw(placed),(left,1),(left,0));part=clip_left(part,(right,0),(right,1))
            if not part:continue
            if copy:pieces.append(encode_piece([(shift-x,height-y) for x,y in part],copy,a=-1,d=-1,tx=shift-k*width,ty=height))
            else:pieces.append(encode_piece(part,copy,tx=-k*width))
    if len(pieces)==1:
        # The zero-shear rectangle still asks for an actual dissection.
        piece=pieces[0];points=original
        pieces=[dict(piece,vertices=encode_piece([points[0],points[1],points[2]])['vertices']),dict(piece,vertices=encode_piece([points[0],points[2],points[3]])['vertices'])]
    return pieces


def task(i,j,mode):
    original,target,copies,p=geometry(mode,i,j);original=[tuple(map(Q,point)) for point in original];target=[tuple(map(Q,point)) for point in target]
    if mode in ('parallelogram','parallelogram_formula','triangle','trapezoid'):pieces=wrapped_pieces(original,copies,p)
    elif mode=='rhombus':
        w,h=p['width'],p['height']
        pieces=[encode_piece([(0,0),(w,0),(0,h)]),encode_piece([(0,0),(w,0),(0,-h)],a=-1,d=1,tx=w,ty=h),encode_piece([(0,0),(-w,0),(0,-h)],a=-1,d=-1,tx=w),encode_piece([(0,0),(-w,0),(0,h)],a=1,d=-1,tx=2*w,ty=h)]
    elif mode=='rectangle_rearrange':
        w,h=p['width'],p['height'];pieces=[encode_piece([(0,0),(w,0),(w,h),(0,h)]),encode_piece([(w,0),(2*w,0),(2*w,h),(w,h)],tx=-w,ty=h)]
    else:
        w,h=p['width'],p['height'];pieces=[encode_piece([(0,0),(2*w,0),(2*w,h),(0,h)]),encode_piece([(0,h),(w,h),(w,2*h),(0,2*h)],tx=2*w,ty=-h)]
    response={'kind':'area_dissection','given':{'mode':mode,'p':i,'q':j},'source':[[str(v) for v in point] for point in original],'target':[[str(v) for v in point] for point in target],'sourceCopies':copies,'proofFields':proof_fields(mode)}
    text='Исходный контур: '+', '.join(chr(65+k)+'('+str(x)+';'+str(y)+')' for k,(x,y) in enumerate(original))+'. Итоговый контур: '+', '.join('Q'+str(k+1)+'('+str(x)+';'+str(y)+')' for k,(x,y) in enumerate(target))+'. '
    if mode in ('triangle','trapezoid'):
        text+='Используй ДВЕ отдельные одинаковые исходные фигуры (копии0 и1). Сам разрежь каждую и собери указанный прямоугольник, не растягивая частей. В общем выводе '+('A(0;0),B(a;0),C(t;h), a,h>0' if mode=='triangle' else 'A(0;0),B(a;0),C(t+b;h),D(t;h), a,b,h>0')+'; t — ЛЮБОЕ действительное число, включая внешнее основание высоты. Построй вторую копию полуповоротом, получи параллелограмм и переведи его вертикальные полосы ширины основания на целые периоды в прямоугольник. В полях вывода используй формальные a,'+('b,' if mode=='trapezoid' else '')+'h,t, а не числовые координаты этой задачи. '
    elif mode=='rhombus':text+='Используй ОДИН ромб (копия0). Сам разрежь его и собери данный прямоугольник движениями частей. В ОБЩЕМ выводе a,b>0 — полные диагонали любого ромба, не числовые координаты этой задачи. Самостоятельно запиши половины диагоналей, площадь одного из четырёх треугольников от диагоналей, их число, обе стороны прямоугольника и обе площади. Можно предъявить другое верное разбиение, но общий вывод по диагоналям обоснуй отдельно. '
    elif mode=='parallelogram_formula':text+='Используй ОДИН параллелограмм (копия0). Сам разрежь его и собери указанный прямоугольник. В ОБЩЕМ выводе A(0,0),B(a,0),C(t+a,h),D(t,h), a,h>0; t — любое действительное число, включая внешнюю высоту. Запиши основание и перпендикулярную высоту, основание перпендикуляра, период переноса полос и общий вывод площади через a,h,t, не подставляя числовые размеры. '
    else:text+='Используй ОДНУ исходную фигуру (копия0). Разрежь её на собственные части и собери итоговую. Затем примени свойства площади; равенство двух чисел не доказывает допустимость показанных разрезов. '
    text+='Нужно от2до8 выпуклых частей, у каждой3–6 вершин по порядку обхода. Вершины вводи точными рациональными координатами x;y через | или по строкам. Для каждой части задай движение (x′=a·x+b·y+tx, y′=c·x+d·y+ty); матрица должна быть ортогональной. Проверяются покрытие КАЖДОЙ исходной копии, отсутствие наложений и полное покрытие итога, а не только сумма площадей. Границы соседних частей могут совпадать. Чертёж показывает только твои части, не оценивая правильность.'
    answer={'pieces':pieces,'proof':proof_answer(mode,original,target)}
    result={'ru':text,'en':text,'response':response,'answer':json.dumps(answer,separators=(',',':')),'hints':['В матрице движения оба столбца единичны и перпендикулярны; растяжение с определителем1 всё равно не является движением.','Для параллелограмма раздели область вертикальными линиями x=k·основание. Каждая часть переводится на −k·основание; каждый горизонтальный срез заполняет ровно один период.','У треугольника и трапеции h — перпендикулярное расстояние между горизонтальными прямыми. Сдвиг t может выходить за основание. Площадь прямоугольника равна основание·высота, а исходная фигура составляет половину двух копий.'],
            'solution':['Разбиение — конечное семейство замкнутых многоугольников с непересекающимися внутренностями, объединение которых равно исходной области. Проверка проводится отдельно для каждой исходной копии.','Каждое собственное движение сохраняет попарные расстояния и площадь. Преобразованные части должны так же без наложений заполнить итоговый контур. Отрицательная ориентация обхода не делает площадь отрицательной.','У параллелограмма каждый горизонтальный срез имеет одну и ту же ширину B. Конечные вертикальные полосы шириныB можно перевести на целыеB; взятые по модулюB срезы заполняют [0;B] без перекрытия внутренних частей. Это работает при любом конечном действительном сдвиге, а не только при внутренней высоте.','Две копии треугольника полуповоротом со сдвигом(a+t;h) составляют параллелограмм основанияa и высотыh. Для трапеции сдвиг(a+b+t;h) даёт основаниеa+b. После разрезания и сборки получаем прямоугольник; из аддитивности2S=Bh, значитS=Bh/2.','Один возможный сертификат: '+json.dumps(answer,ensure_ascii=False)+'. Другие настоящие разрезы и движения принимаются по геометрии; совпадение с этим образцом не требуется.']}

    if mode=='rhombus':
        result['hints']=['Диагонали ромба перпендикулярны и делятся пополам; разрез по ним даёт четыре прямоугольных треугольника.','a,b — ПОЛНЫЕ диагонали: катеты a/2,b/2, площадь каждого ab/8. Их четыре, а не два.']
        result['solution']=['Диагонали дают четыре прямоугольных треугольника с катетами a/2,b/2 и площадью ab/8 каждый.','Четыре части движениями заполняют прямоугольник ширины a и высоты b/2; ромб используется один раз.','Аддитивность и сохранение площади при движениях дают S=4·ab/8=ab/2 для любых положительных диагоналей.','Один допустимый полный сертификат: '+json.dumps(answer,ensure_ascii=False)+'. Другие разрезы принимаются по действительным покрытиям и движениям.']
    elif mode=='parallelogram_formula':
        result['hints']=['Высота h перпендикулярна основанию a; боковая сторона её не заменяет.','Перенеси выступающие полосы на целые a. ОДИН параллелограмм заполняет прямоугольник a×h, его площадь не делится пополам.']
        result['solution']=['В общем A(0,0),B(a,0),C(t+a,h),D(t,h) основание a, высота h. Основание перпендикуляра из D — (t,0), скалярное произведение основания и высоты0.','Любой горизонтальный срез имеет длину a. Перенос конечных вертикальных полос на целые периоды a без наложений заполняет прямоугольник a×h при любом действительном t.','Площадь ОДНОГО параллелограмма равна площади собранного прямоугольника: S=ah.','Один допустимый полный сертификат: '+json.dumps(answer,ensure_ascii=False)+'. Другие разрезы с теми же геометрическими свойствами принимаются.']
    return result


def parallelogram(i,j):return task(i,j,'parallelogram')
def rectangle_rearrange(i,j):return task(i,j,'rectangle_rearrange')
def concave_l(i,j):return task(i,j,'concave_l')
def triangle(i,j):return task(i,j,'triangle')
def trapezoid(i,j):return task(i,j,'trapezoid')
def rhombus(i,j):return task(i,j,'rhombus')
def parallelogram_formula(i,j):return task(i,j,'parallelogram_formula')


BODY=material('Разрежь фигуру своими координатами и собери новую настоящими движениями; затем обоснуй площадь, включая внешнюю высоту.',
 ('Площадь невырожденной многоугольной области положительна; выбор направления обхода не меняет её. Единичный квадрат имеет площадь1. Равные движением фигуры имеют равные площади. При конечном разбиении без наложений площадь целого равна сумме площадей частей.',
  'Равновеликие фигуры имеют равные площади. Равносоставленность предъявленными частями требует конкретных разрезов и движений, полного покрытия исходного и итогового контуров и отсутствия пересечений внутренних частей. Равенство чисел не проверяет конкретное ошибочное разбиение.',
  'Каждая часть здесь выпукла, но исходная фигура может быть вогнутой. Вводятся все её вершины в порядке обхода. Нельзя добавить кусок с нулевой площадью, перекрыть дыру вторым слоем или оставить недостающую исходную копию.',
  'Движение части: (x′;y′)=(ax+by+tx;cx+dy+ty). Столбцы(a;c),(b;d) должны иметь длину1 и скалярное произведение0. Это проверяет переносы, повороты и отражения с рациональными коэффициентами; один определитель±1 без ортогональности недостаточен.',
  'Параллелограмм основанияB и перпендикулярной высотыh режется вертикальными полосами x=kB. Перенося полосу на−kB, заполняем прямоугольникB×h: на любой высоте исходный срез — промежуток длиныB, который по модулюB покрывает ровно один период. При любом конечном сдвиге полос конечное число, даже когда высота внешняя.',
  'ТреугольникA(0;0),B(a;0),C(t;h): полуповоротP↦(a+t;h)−P даёт вторую копию, вместе образующую параллелограмм основанияa и высотыh. Прямоугольник после разрезов имеет площадьah. Две равные копии дают2S=ah, откудаS=ah/2. t произволен, h>0 — перпендикулярная высота.',
  'ТрапецияA(0;0),B(a;0),C(t+b;h),D(t;h): полуповорот со сдвигом(a+b+t;h) достраивает параллелограмм основанияa+b и высотыh. После разрезов2S=(a+b)h; S=(a+b)h/2. Наклонная сторона вместоh даёт неверный результат.',
  'Общий вывод записывается формальными многочленами: собственный сдвиг полуповорота, основание, высота, основание перпендикуляра, период полос, площадь собранного прямоугольника и одной исходной фигуры. Числовые разрезы проверяются точной геометрией, а общий вывод — тождественно; произвольный свободный текст система не распознаёт.'),
 (('Параллелограмм(0;0),(4;0),(6;3),(2;3).','Разрежем вертикальюx=4; правый треугольник перенесём на−4 поx.','Левая часть и перенесённая правая заполняют прямоугольник4×3.','Площадь12, части действительно покрывают обе области.'),
  ('Треугольник(0;0),(4;0),(−3;2): высота внешняя.','Вторая копия получаетсяP↦(1;2)−P.','Две копии образуют параллелограмм; полосы ширины4 переводятся в прямоугольник4×2.','2S=8, значитS=4; длина наклонной стороны в высоту не подставляется.'),
  ('Трапеция с основаниямиa,b и высотойh.','Копия полуповоротом продолжает основания до общей длиныa+b.','Разрезами и переносами получаем прямоугольник(a+b)×h.','Из аддитивности и равенства копий2S=(a+b)h.')),
 (('Суммы площадей равны, значит разрез правильный.','Возможны одновременно дырка и перекрытие; проверяются обе геометрические области.'),('Матрица имеет определитель1, значит движение.','Нужна ортогональность: сдвиговая деформация не сохраняет длины.'),('t отрицателен, формула перестаёт работать.','t определяет горизонтальный сдвиг, перпендикулярная высота остаётсяh.'),('Площадь считают в метрах.','Площадь измеряется в квадрате единицы длины.')),
 (('Можно ли отражать отдельную часть?','Да, отражение сохраняет длины и площадь.'),('Допустима общая сторона двух частей?','Да, общие границы имеют нулевую площадь; внутренние части пересекаться не должны.'),('Почему проверяются обе исходные копии?','Иначе можно дважды использовать одну и ту же часть и потерять другую.')))
BODY['theory'].extend(['Для параллелограмма A(0,0),B(a,0),C(t+a,h),D(t,h), a,h>0, высота h перпендикулярна основанию. Разрезание и перенос полос дают ОДИН прямоугольник a×h из ОДНОГО параллелограмма, поэтому S=ah. Деление на2 относится к треугольнику, не параллелограмму. Общий вывод не требует внутреннего основания высоты.',
 'В ромбе диагонали перпендикулярны и делятся пополам. При полных диагоналях a,b>0 каждая из четырёх частей имеет катеты a/2,b/2 и площадь ab/8. Поэтому S=4·ab/8=ab/2. Эти четыре треугольника движениями также собираются в прямоугольник a×(b/2); квадрат является частным случаем ромба.'])
BODY['examples'].extend([{'prompt':'Ромб с полными диагоналями6 и4: выведи площадь разрезанием.','steps':['Катеты четырёх треугольников3 и2, площадь каждого3.','Движениями собери прямоугольник6×2 без наложений; четыре части покрывают обе фигуры.','S=4·3=12=6·4/2. В общем катеты a/2,b/2 дают S=4·ab/8=ab/2.']},
 {'prompt':'Параллелограмм A(0,0),B(a,0),C(t+a,h),D(t,h): выведи S.','steps':['Основание a, высота h; основание перпендикуляра из D имеет координаты(t,0).','Каждый горизонтальный срез имеет ширину a. Перенос вертикальных полос на целые a собирает один прямоугольник a×h, даже при внешней высоте.','Одна исходная фигура переходит в один прямоугольник, S=ah без деления на2.']}])
TOPICS=[{'id':TOPIC_ID,'grade':8,'section':'Площади и разбиения','title':'Свои разрезы и общий вывод площади','description':BODY['intro'],'formula':'','lesson':BODY,'order':270,'sat':'','satReady':False,'prerequisites':['g8-authored-polygon-contours']}]
FAMILIES={TOPIC_ID:(parallelogram,rectangle_rearrange,concave_l,triangle,trapezoid,rhombus,parallelogram_formula)}
LEVELS_BY_TOPIC={TOPIC_ID:('hard',)*7}
GOAL_EVIDENCE=[{'subject':'geometry','code':code,'topic':TOPIC_ID,'status':'F','evidence':evidence} for code,evidence in (
 ('8.1.3.9','Собственные выпуклые части для выпуклого/вогнутого контура, точные ортогональные движения и реальные покрытия проверяются отдельно; применяются положительность, нормировка единичного квадрата, инвариантность и аддитивность с квадратными единицами.'),
 ('8.1.3.10','Самостоятельное разрезание и сборка проверяют покрытие каждой исходной копии и итогового контура, отсутствие наложений внутренних частей и изометрию каждого куска. Равенство чисел площади не заменяет свидетельство; разные разрезы и движения допустимы.'),
 ('8.1.3.11','Собственные разрезы ромба и параллелограмма собираются движениями в прямоугольник с точной проверкой всех покрытий. Ученик отдельно выводит общие формулы S=ab/2 по полным диагоналям ромба и S=ah по основанию/перпендикулярной высоте параллелограмма, с половинами диагоналей, площадью четырёх прямоугольных треугольников, внешним основанием высоты и конечным переносом полос.'),
 ('8.1.3.12','Две собственно разрезанные копии произвольного в генераторной сетке треугольника собираются в прямоугольник; общий полуповорот, основание перпендикуляра, высота, период полос и тождественный вывод2S=ah вводятся формально. Общий аргумент работает при любом действительном горизонтальном сдвиге, включая внешнюю высоту; применение существующего банка дополнено реальным построением.'),
 ('8.1.3.13','Две разрезанные копии трапеции с различными основаниями, обоими знаками произвольного сдвига и внешним основанием высоты собираются в прямоугольник; собственный общий полуповорот и символический вывод2S=(a+b)h проверяются вместе с перпендикулярнойh. Ограниченный сертификат не распознаёт произвольный свободный текст.'))]
