"""Labelled geometry recognition, exact predicates and authored counterexamples."""
import itertools
import json
import math
from fractions import Fraction as Q

from .curriculum_extensions import material
from .grading import AnswerError, parse_number

TOPICS=[];FAMILIES={};LEVELS_BY_TOPIC={};GOAL_EVIDENCE=[];LEGACY_LESSONS={}
YES=[('yes','Да'),('no','Нет')]
REL=[('lt','Меньше'),('eq','Равно'),('gt','Больше')]
def rel(a,b):return 'lt' if a<b else 'gt' if a>b else 'eq'
def n(v):return str(Q(v))
def number(key,label):return {'key':key,'kind':'number','label':label}
def choice(key,label,options):return {'key':key,'kind':'choice','label':label,'options':[{'value':v,'label':text} for v,text in options]}
def yes(key,label):return choice(key,label,YES)
def task(prompt,values,fields,diagram,steps):
    response={'kind':'function','fields':fields}
    if diagram:response['geometryDiagram']=diagram
    return {'ru':prompt,'en':prompt,'answer':json.dumps(values,ensure_ascii=False),'response':response,
            'hints':['Используй подписи, определения и точные условия; внешний вид схемы сам по себе не доказывает равенств или параллельности.',
                     'Проверь все требуемые элементы и граничные случаи; не заменяй необходимое условие достаточным.'], 'solution':list(steps)}
def segment(a,b,label=''):return {'from':a,'to':b,'label':label}
def transform(points,i,j):
    def move(p):
        x,y=p
        if i%2:x=-x
        for _ in range(j%4):x,y=-y,x
        return [float(x+i/4),float(y+j/4)]
    return {name:move(p) for name,p in points.items()}
def triangle_diagram(sides=None,angles=None,i=0,j=0,names=('A','B','C'),points=None):
    points=points or {names[0]:(-2,0),names[1]:(3,0),names[2]:(-.5,3)}
    edges=[segment(names[1],names[2],'' if sides is None else n(sides[0])),segment(names[2],names[0],'' if sides is None else n(sides[1])),segment(names[0],names[1],'' if sides is None else n(sides[2]))]
    labels=[] if angles is None else [{'vertex':names[k],'from':names[(k+1)%3],'to':names[(k+2)%3],'label':str(angles[k])+'°','right':angles[k]==90} for k in range(3)]
    return {'type':'triangle','points':transform(points,i,j),'segments':edges,'angles':labels,'notes':['Схема не в масштабе. Значения берутся из подписей и условия.']}

SIDE_TYPES=[('scalene','Разносторонний'),('isosceles','Равнобедренный, но не равносторонний'),('equilateral','Равносторонний'),('impossible','Такого треугольника нет')]
ANGLE_TYPES=[('acute','Остроугольный'),('right','Прямоугольный'),('obtuse','Тупоугольный'),('impossible','Такого треугольника нет')]
PERM=list(itertools.permutations(range(3)))
def side_classification(i,j):
    variant=10*i+j
    base=[(3,4,5),(4,4,4),(5,5,6),(5,5,8),(4,5,6),(3,4,6),(2,3,5),(1,2,4),(0,2,2)][variant//6%9]
    sides=[Q(base[k]*(j%3+1),2) for k in PERM[variant%6]];valid=min(sides)>0 and 2*max(sides)<sum(sides)
    side='impossible' if not valid else 'equilateral' if len(set(sides))==1 else 'isosceles' if len(set(sides))==2 else 'scalene'
    gap=2*max(sides)**2-sum(value**2 for value in sides)
    angle='impossible' if not valid else 'right' if gap==0 else 'obtuse' if gap>0 else 'acute'
    values={'exists':'yes' if valid else 'no','sides':side,'angles':angle}
    fields=[yes('exists','Существует невырожденный треугольник?'),choice('sides','Класс по сторонам (наиболее точный)',SIDE_TYPES),choice('angles','Класс по углам',ANGLE_TYPES)]
    return task('У треугольника ABC заданы BC=a='+n(sides[0])+', CA=b='+n(sides[1])+', AB=c='+n(sides[2])+'. Проверь существование и классифицируй по ОБОИМ основаниям. Равнобедренность в этом поле означает ровно две равные стороны. Вариант №'+str(10*i+j+1)+'.',values,fields,triangle_diagram(sides=sides,i=i,j=j),
                ['Все стороны должны быть положительными, сумма двух меньших — строго больше наибольшей. Здесь условие '+('выполнено.' if valid else 'нарушено.'),
                 'Если треугольник существует, число различных длин определяет класс по сторонам.',
                 'Сравни квадрат наибольшей стороны с суммой квадратов двух других: равенство — прямой угол, больше — тупой, меньше — острые. Ответы: '+side+', '+angle+'.'])

VALID_ANGLES=[(60,60,60),(45,45,90),(40,70,70),(100,40,40),(30,60,90),(30,50,100)]
def angle_classification(i,j):
    variant=10*i+j
    base=(VALID_ANGLES+[(30,40,50),(0,90,90),(-10,80,110),(20,20,160)])[variant//6%10]
    angles=[base[k] for k in PERM[variant%6]];valid=min(angles)>0 and sum(angles)==180
    side='impossible' if not valid else 'equilateral' if len(set(angles))==1 else 'isosceles' if len(set(angles))==2 else 'scalene'
    kind='impossible' if not valid else 'right' if max(angles)==90 else 'obtuse' if max(angles)>90 else 'acute'
    return task('Для ABC заданы ∠A='+str(angles[0])+'°, ∠B='+str(angles[1])+'°, ∠C='+str(angles[2])+'°. Проверь существование, затем определи оба класса. Схематическая форма рисунка не заменяет данные. Вариант №'+str(10*i+j+1)+'.',{'exists':'yes' if valid else 'no','sides':side,'angles':kind},
                [yes('exists','Существует невырожденный треугольник?'),choice('sides','Класс по сторонам',SIDE_TYPES),choice('angles','Класс по углам',ANGLE_TYPES)],triangle_diagram(angles=angles,i=i,j=j),
                ['Каждый внутренний угол положителен, их сумма180°. Здесь сумма '+str(sum(angles))+'°.',
                 'У существующего треугольника равные углы противолежат равным сторонам, и наоборот.',
                 'Максимальный угол определяет остроугольность/прямоугольность/тупоугольность. Результат: '+side+', '+kind+'.'])

def side_angle_order(i,j,reverse=False):
    base=VALID_ANGLES[(i+j)%len(VALID_ANGLES)] if reverse else [(3,4,5),(5,5,6),(5,6,5),(4,4,4),(4,5,6)][(i+j)%5]
    data=[base[k] for k in PERM[(i+j*2)%6]]
    labels=('a и b','b и c','a и c') if reverse else ('∠A и ∠B','∠B и ∠C','∠A и ∠C')
    values={'ab':rel(data[0],data[1]),'bc':rel(data[1],data[2]),'ac':rel(data[0],data[2]),'reason':'opposite'}
    fields=[choice(key,label,REL) for key,label in zip(('ab','bc','ac'),labels)]+[choice('reason','Почему сравнение переносится?',[('opposite','Большему углу противолежит большая сторона; равным — равные'),('adjacent','Нужно сравнивать прилежащие стороны')])]
    given=', '.join((f'∠{name}={value}°' if reverse else f'{edge}={value}') for name,edge,value in zip('ABC',('BC=a','CA=b','AB=c'),data))
    return task('В ABC '+given+'. Сравни '+('все три пары противоположных сторон a,b,c' if reverse else 'все три пары противоположных углов A,B,C')+'. Здесь a лежит напротив A, b — напротив B, c — напротив C; равенства допускаются. Вариант №'+str(10*i+j+1)+'.',values,fields,triangle_diagram(angles=data if reverse else None,sides=None if reverse else data,i=i,j=j),
                ['Сначала устанавливаем соответствие: BC↔A, CA↔B, AB↔C.',
                 'Порядок противоположных сторон и углов совпадает; равенство также переносится в обе стороны.',
                 'Для трёх пар получаем '+', '.join(values[k] for k in ('ab','bc','ac'))+'. Это сравнение по теореме, а не по длинам на схеме.'])
def order_from_sides(i,j):return side_angle_order(i,j)
def order_from_angles(i,j):return side_angle_order(i,j,True)

def circle_elements(i,j):
    r=2+i%4;names=list('ABCD');shift=j%4;names=names[shift:]+names[:shift];a,b,c,d=names
    points={'O':[0,0],a:[-r,0],b:[r,0],c:[r/2,r*math.sqrt(3)/2],d:[-r/2,r*math.sqrt(3)/2],'P':[0,r/2]}
    diagram={'type':'circle','points':transform(points,i,j),'segments':[segment('O',a),segment(a,b),segment(c,d)],'circles':[{'center':'O','radius':r,'label':'ω'}],
             'arcs':[{'center':'O','radius':r,'start':0,'end':60,'label':'γ','transform':{'reflect':bool(i%2),'quarterTurns':j%4}}], 'notes':['O — отмеченный центр; A,B,C,D лежат на границе, P — внутри.']}
    # Membership uses numerical distance, while arc rendering only follows the
    # explicit orientation transform. The exercise never names the segments.
    types=[('radius','Радиус'),('diameter','Диаметр (также хорда)'),('chord','Хорда, не диаметр'),('arc','Дуга'),('none','Ни один из перечисленных')]
    values={'center':'O','first':'radius','second':'diameter','third':'chord','curve':'arc','insideCircle':'no','insideDisk':'yes'}
    fields=[choice('center','Какая метка является центром?',[('O','O'),(a,a),(c,c),('P','P')]),choice('first','Отрезок O'+a,types),choice('second','Отрезок '+a+b+' (наиболее точный термин)',types),choice('third','Отрезок '+c+d,types),choice('curve','Выделенная кривая γ',types),yes('insideCircle','Точка P принадлежит окружности?'),yes('insideDisk','Точка P принадлежит кругу?')]
    return task(f'На размеченном чертеже окружности ω радиуса{r} назови элементы и различи границу и всю внутреннюю область. Отрезок {a}{b} проходит через O. Не считай внутреннюю точку элементом границы. Вариант №{10*i+j+1}.',values,fields,diagram,
                ['Радиус соединяет центр с точкой границы; диаметр — хорда через центр.',
                 f'O{a} — радиус, {a}{b} — диаметр, {c}{d} — хорда без центра; γ — часть окружности, то есть дуга.',
                 'Окружность состоит из точек на расстоянии r, круг — из точек на расстоянии не больше r. P внутри, поэтому принадлежит кругу, но не окружности.'])

def central_inscribed(i,j):
    radius=2+i%3;theta=30+(10*i+j)%121
    rad=math.radians(theta);points={'O':[0,0],'A':[radius,0],'B':[radius*math.cos(rad),radius*math.sin(rad)],'C':[radius*math.cos(rad/2+math.pi),radius*math.sin(rad/2+math.pi)]}
    diagram={'type':'circle','points':transform(points,i,j),'segments':[segment('O','A'),segment('O','B'),segment('C','A'),segment('C','B')],'circles':[{'center':'O','radius':radius,'label':'ω'}],
             'angles':[{'vertex':'O','from':'A','to':'B','label':'α'},{'vertex':'C','from':'A','to':'B','label':'β'}],'notes':['O — центр; A,B,C лежат на окружности. Малая дуга AB равна '+str(theta)+'°. C лежит на другой дуге.']}
    types=[('central','Центральный'),('inscribed','Вписанный'),('other','Иной')]
    return task(f'На рисунке O — центр, C не лежит на малой дуге AB. Мера малой дуги AB={theta}°. Определи типы отмеченных α=∠AOB и β=∠ACB, затем вычисли обе меры. Вариант №{10*i+j+1}.',{'alphaType':'central','betaType':'inscribed','alpha':n(theta),'beta':n(Q(theta,2))},
                [choice('alphaType','Тип α',types),choice('betaType','Тип β',types),number('alpha','Мера α, градусы'),number('beta','Мера β, градусы')],diagram,
                ['Угол с вершиной в центре — центральный; с вершиной на границе и сторонами-хордами — вписанный.',
                 f'α опирается на малую дугу AB и равен её мере {theta}°.',f'β опирается на ту же дугу и равен половине: {n(Q(theta,2))}°.'])

def line_circle(i,j):
    radius=Q(i%5+2);distance=[Q(0),radius/2,radius,radius+Q(j+1,2)][(i+j)%4]
    kind='secant' if distance<radius else 'tangent' if distance==radius else 'external';count=2 if distance<radius else 1 if distance==radius else 0
    diagram={'type':'circle','points':{'O':[0,0],'H':[0,float(distance)],'L':[-float(radius)*2,float(distance)],'T':[float(radius)*2,float(distance)]},'segments':[segment('L','T','ℓ'),segment('O','H','d='+n(distance))],'circles':[{'center':'O','radius':float(radius),'label':'ω, r='+n(radius)}],'notes':['OH — перпендикуляр от центра к прямой ℓ; d — расстояние, не произвольный отрезок.']}
    return task(f'Окружность радиуса r={n(radius)} и прямая ℓ на расстоянии d={n(distance)} от O. По точным данным распознай положение и число точек пересечения; на схеме все объекты подписаны. Вариант №{10*i+j+1}.',{'position':kind,'count':str(count),'relation':rel(distance,radius)},
                [choice('position','Положение ℓ',[('secant','Секущая'),('tangent','Касательная'),('external','Внешняя прямая')]),number('count','Число общих точек'),choice('relation','Сравнение d и r',REL)],diagram,
                ['Сравниваем именно кратчайшее расстояние от центра с радиусом.',f'd={n(distance)}, r={n(radius)}: сравнение {rel(distance,radius)}.',
                 'При d<r две общие точки (секущая), при d=r одна (касательная), при d>r ни одной. Здесь '+str(count)+'.'])

CIRCLE_POS=[('outside','Внешнее расположение без пересечения'),('external_touch','Внешнее касание'),('cross','Две точки пересечения'),('internal_touch','Внутреннее касание'),('inside','Одна внутри другой, центры различны'),('concentric','Концентрические разные'),('coincident','Совпадают')]
def two_circles(i,j):
    radius=Q(i%4+3);small=Q(j%3+1,2);case=(i+j)%7
    distance=[radius+small+1,radius+small,radius,radius-small,(radius-small)/2,Q(0),Q(0)][case]
    if case==6:small=radius
    status=CIRCLE_POS[case][0];count='many' if case==6 else 'two' if case==2 else 'one' if case in (1,3) else 'zero'
    diagram={'type':'circle','points':{'O1':[0,0],'O2':[float(distance),0]},'segments':[segment('O1','O2','d='+n(distance))],
             'circles':[{'center':'O1','radius':float(radius),'label':'ω₁, R='+n(radius)},{'center':'O2','radius':float(small),'label':'ω₂, r='+n(small),'dashed':True}], 'notes':['При d=0 метки центров совпадают; пунктир различает вторую границу.']}
    return task(f'Даны окружности ω₁ и ω₂: R={n(radius)}, r={n(small)}, расстояние центров d={n(distance)}. Назови точное положение и число общих точек. Учитывай d=0 и равенство радиусов. Вариант №{10*i+j+1}.',{'position':status,'count':count},
                [choice('position','Взаимное положение',CIRCLE_POS),choice('count','Число общих точек',[('zero','0'),('one','1'),('two','2'),('many','Бесконечно много')])],diagram,
                [f'Сравниваем d с R+r={n(radius+small)} и |R−r|={n(abs(radius-small))}.',
                 'Отдельно при d=0: равные радиусы означают совпадение, разные — концентрические окружности без общих точек.',
                 'При положительном d равенства границ дают касания, промежуток между ними — две точки; вне промежутка пересечений нет. Здесь '+dict(CIRCLE_POS)[status]+'.'])

PAIR_TYPES=[('corresponding','Соответственные'),('alternate','Накрест лежащие внутренние'),('same','Односторонние внутренние'),('alternate_ext','Накрест лежащие внешние'),('same_ext','Односторонние внешние'),('other','Не одна из указанных специальных пар')]
def pair_type(top,bottom):
    if top==bottom:return 'corresponding'
    if (top,bottom) in ((2,0),(3,1)):return 'alternate'
    if (top,bottom) in ((2,1),(3,0)):return 'same'
    if (top,bottom) in ((0,2),(1,3)):return 'alternate_ext'
    if (top,bottom) in ((0,3),(1,2)):return 'same_ext'
    return 'other'
def transversal(i,j,vertical=False,measures=None):
    points={'P':[0,2],'Q':[0 if vertical else 1,-2],'U':[0 if vertical else -1,6],'D':[0 if vertical else 2,-6],'A':[-4,2],'B':[4,2],'C':[-4,-2],'E':[4,-2]}
    # Rotations/reflections move every ray and label together, preserving incidence.
    labels=[str((k+i+3*j)%8+1) for k in range(8)]
    angles=[]
    for index,vertex in enumerate(('P','Q')):
        left,right=('A','B') if index==0 else ('C','E')
        rays=[(right,'U'),('U',left),(left,'D'),('D',right)]
        for slot,(a,b) in enumerate(rays):
            key=index*4+slot;label=labels[key]
            if measures and key in measures:label+=' = '+str(measures[key])+'°'
            angles.append({'vertex':vertex,'from':a,'to':b,'label':label,'right':bool(measures and measures.get(key)==90)})
    return labels,{'type':'transversal','points':transform(points,i,j),'segments':[segment('A','B','a'),segment('C','E','b'),segment('U','D','t')],'angles':angles,'notes':['Чертёж схематический: параллельность и величины углов нельзя заключать по масштабу. Углы заданы соседними лучами.']}

def identify_pairs(i,j):
    labels,diagram=transversal(i,j);top=2+i%2;bottom=(i+j)%4;options=[(label,'∠'+label) for label in labels[4:]]
    values={'corresponding':labels[4+top],'alternate':labels[4+(0 if top==2 else 1)],'same':labels[4+(1 if top==2 else 0)],'pair':pair_type((i+j//4)%4,bottom)}
    a=(i+j//4)%4
    return task(f'Прямые a,b пересечены t. Для ∠{labels[top]} выбери по одному углу при ДРУГОМ пересечении для трёх указанных пар. Затем самостоятельно классифицируй пару ∠{labels[a]} и ∠{labels[4+bottom]}. Параллельность НЕ дана. Вариант №{10*i+j+1}.',values,
                [choice('corresponding','Соответственный данному',options),choice('alternate','Накрест лежащий внутренний',options),choice('same','Односторонний внутренний',options),choice('pair','Тип дополнительной пары',PAIR_TYPES)],diagram,
                ['Внутренние углы направлены в полосу между a,b. Сторона секущей определяется ориентацией лучей, а не номером метки.',
                 'Соответственные занимают одинаковые места у двух пересечений; внутренние накрест лежащие — по разным сторонам секущей, односторонние — по одной.',
                 'Соответственные ∠'+values['corresponding']+', накрест ∠'+values['alternate']+', односторонний ∠'+values['same']+'; дополнительная пара '+values['pair']+'.'])

def parallel_angles(i,j,criterion):
    top=2+i%2;kind=(i+j)%3;bottom=top if kind==0 else (0 if top==2 else 1) if kind==1 else (1 if top==2 else 0)
    alpha=30+(7*i+j)%100;beta=180-alpha if kind==2 else alpha;correct=(i+j)%2==0
    if criterion and not correct:beta+=1
    labels,diagram=transversal(i,j,measures={top:alpha,4+bottom:beta} if criterion else {top:alpha})
    typ=pair_type(top,bottom);rule='supplement' if kind==2 else 'equal'
    if criterion:
        values={'pair':typ,'parallel':'yes' if correct else 'no','check':n(alpha+beta if kind==2 else alpha-beta)}
        fields=[choice('pair','Самостоятельно распознай тип пары',PAIR_TYPES),yes('parallel','Обязаны ли a,b быть параллельными по данным?'),number('check','Проверка: сумма для односторонних, иначе первый минус второй')]
        prompt=f'На схеме ∠{labels[top]}={alpha}°, ∠{labels[4+bottom]}={beta}°. Сначала распознай пару, затем проверь соответствующий признак параллельности. Не используй вид рисунка.'
    else:
        values={'pair':typ,'second':n(beta),'rule':rule};fields=[choice('pair','Тип пары',PAIR_TYPES),number('second','Мера ∠'+labels[4+bottom]+', градусы'),choice('rule','Использованное свойство',[('equal','Углы равны'),('supplement','Сумма равна180°')])]
        prompt=f'Дано a∥b и ∠{labels[top]}={alpha}°. По ориентации лучей распознай пару с ∠{labels[4+bottom]}, вычисли второй угол и укажи свойство.'
    return task(prompt+f' Вариант №{10*i+j+1}.',values,fields,diagram,
                ['Сначала по положению лучей получаем тип '+typ+'.',
                 'Для соответственных и накрест лежащих условие параллельности — равенство; для внутренних односторонних — сумма180°. Свойства параллельных являются обратным направлением этих утверждений.',
                 f'Проверяем численно: α={alpha}°, β={beta}°. '+('Критерий выполнен.' if not criterion or correct else 'Критерий нарушен, значит эти прямые не параллельны.')])
def parallel_criterion(i,j):return parallel_angles(i,j,True)
def parallel_property(i,j):return parallel_angles(i,j,False)

def common_perpendicular(i,j):
    beta=90 if (i+j)%2==0 else 40+(i*3+j)%40;labels,diagram=transversal(i,j,vertical=True,measures={0:90,4:beta})
    return task(f'Прямые a,b различны, каждая пересекает t. ∠{labels[0]}=90°, ∠{labels[4]}={beta}°. Установи, перпендикулярна ли b прямой t и параллельны ли a,b. Схема не является измерением. Вариант №{10*i+j+1}.',{'perpendicular':'yes' if beta==90 else 'no','parallel':'yes' if beta==90 else 'no','reason':'both' if beta==90 else 'onlyone'},
                [yes('perpendicular','b⊥t?'),yes('parallel','a∥b?'),choice('reason','Основание вывода',[('both','Две различные прямые перпендикулярны одной третьей'),('onlyone','Только одна перпендикулярна: соответственные углы различны')])],diagram,
                ['Перпендикулярность означает прямой угол; первый уже равен90°.',f'У второго пересечения угол {beta}° '+('также прямой.' if beta==90 else 'не прямой.'),
                 'Две различные прямые, перпендикулярные общей третьей, параллельны; иначе данные90° и другой соответственный угол исключают параллельность.'])

def vector(a,b):return (b[0]-a[0],b[1]-a[1])
def cross(a,b):return a[0]*b[1]-a[1]*b[0]
def dot(a,b):return a[0]*b[0]+a[1]*b[1]
def quad_predicates(points):
    edges=[vector(points[k],points[(k+1)%4]) for k in range(4)]
    turns=[cross(edges[k],edges[(k+1)%4]) for k in range(4)]
    convex=all(value>0 for value in turns) or all(value<0 for value in turns)
    if not convex:return {'convex':False}
    pairs=[cross(edges[0],edges[2])==0,cross(edges[1],edges[3])==0];para=all(pairs);trap=sum(pairs)==1
    lengths=[dot(edge,edge) for edge in edges]
    rectangle=para and dot(edges[0],edges[1])==0;rhombus=para and len(set(lengths))==1
    if not trap:trapkind='none'
    else:
        bases=(0,2) if pairs[0] else (1,3);legs=(1,3) if pairs[0] else (0,2)
        trapkind='isosceles' if lengths[legs[0]]==lengths[legs[1]] else 'right' if any(dot(edges[base],edges[leg])==0 for base in bases for leg in legs) else 'oblique'
    return {'convex':True,'pairs':pairs,'parallelogram':para,'trapezoid':trap,'trapezoidType':trapkind,'rectangle':rectangle,'rhombus':rhombus,'square':rectangle and rhombus}
def quadrilateral_diagram(points):
    return {'type':'quadrilateral','points':{name:list(map(float,p)) for name,p in zip('ABCD',points)},'segments':[segment('ABCD'[k],'ABCD'[(k+1)%4]) for k in range(4)],'notes':['Вершины перечислены по границе; точные координаты приведены в условии.']}
QUADS=[[(0,0),(6,0),(8,3),(2,3)],[(0,0),(6,0),(6,3),(0,3)],[(0,0),(5,0),(8,4),(3,4)],[(0,0),(4,0),(4,4),(0,4)],[(0,0),(8,0),(6,3),(2,3)],[(0,0),(8,0),(5,3),(0,3)],[(0,0),(8,0),(7,3),(2,3)],[(0,0),(6,0),(7,3),(1,4)]]
def quadrilateral_classification(i,j):
    raw=QUADS[(i+j)%8];raw=raw[j%4:]+raw[:j%4];points=[(Q(x+i-5),Q(y+j-4)) for x,y in raw];pred=quad_predicates(points)
    fields=[yes(key,label) for key,label in [('parallelogram','Параллелограмм?'),('trapezoid','Трапеция (ровно одна пара)?'),('rectangle','Прямоугольник?'),('rhombus','Ромб?'),('square','Квадрат?')]]
    fields.append(choice('trapezoidType','Вид трапеции',[('none','Не трапеция'),('isosceles','Равнобедренная'),('right','Прямоугольная'),('oblique','Произвольная, ни один из двух специальных видов')]))
    values={key:'yes' if pred[key] else 'no' for key in ('parallelogram','trapezoid','rectangle','rhombus','square')};values['trapezoidType']=pred['trapezoidType']
    diagonal1=vector(points[0],points[2]);diagonal2=vector(points[1],points[3]);edges=[vector(points[k],points[(k+1)%4]) for k in range(4)]
    values.update(diagonalsEqual='yes' if dot(diagonal1,diagonal1)==dot(diagonal2,diagonal2) else 'no',rightAngle='yes' if any(dot(edges[k],edges[(k+1)%4])==0 for k in range(4)) else 'no',legSum='180' if pred['trapezoid'] else '∅',baseAngles='na' if not pred['trapezoid'] else 'yes' if pred['trapezoidType']=='isosceles' else 'no')
    fields.extend((yes('diagonalsEqual','Равны ли диагонали этой фигуры?'),yes('rightAngle','Есть ли прямой внутренний угол?'),{'key':'legSum','kind':'roots','label':'Сумма углов при боковой стороне трапеции; если не трапеция, ∅'},choice('baseAngles','Равны ли углы при каждом основании трапеции?',[('yes','Да'),('no','Нет'),('na','Это не трапеция')])) )
    return task('Координаты выпуклого ABCD по порядку: '+', '.join(name+'('+n(x)+';'+n(y)+')' for name,(x,y) in zip('ABCD',points))+'. Назови ВСЕ подходящие классы. Здесь трапеция имеет РОВНО одну пару параллельных противоположных сторон; квадрат одновременно прямоугольник, ромб и параллелограмм.',values,fields,quadrilateral_diagram(points),
                ['Сравниваем векторы противоположных сторон: нулевое векторное произведение означает параллельность. Пары: '+str(pred['pairs'])+'.',
                 'Две пары дают параллелограмм, ровно одна — трапецию. Для трапеции сравниваем боковые стороны и проверяем перпендикулярность основанию.',
                 'В параллелограмме прямой угол выделяет прямоугольник, равенство сторон — ромб; оба условия дают квадрат. Все подходящие классы учитываются одновременно.',
                 'У любой трапеции сумма углов при боковой стороне180°. У равнобедренной углы при каждом основании и диагонали равны; у прямоугольной два прямых угла. Равенство диагоналей данной фигуры проверяем по квадратам длин.'])

SUFFICIENT=[('обе пары противоположных сторон параллельны','yes','no'),('ровно одна пара противоположных сторон параллельна','no','yes'),('хотя бы одна пара противоположных сторон параллельна','unknown','unknown'),('диагонали равны','unknown','unknown'),('одна пара противоположных сторон равна','unknown','unknown'),('одна и та же пара противоположных сторон равна и параллельна','yes','no'),('диагонали делятся точкой пересечения пополам','yes','no'),('две соседние стороны равны','unknown','unknown'),('три внутренних угла прямые','yes','no'),('обе пары противоположных углов равны','yes','no')]
def quadrilateral_sufficiency(i,j):
    text,para,trap=SUFFICIENT[(i+j)%10];options=[('yes','Обязательно да'),('no','Обязательно нет'),('unknown','Данных недостаточно')]
    return task(f'У невырожденного выпуклого четырёхугольника известно ТОЛЬКО: {text}. Не добавляй свойства по рисунку. Определение трапеции: ровно одна пара параллельных сторон. Что следует обязательно? Вариант №{10*i+j+1}.',{'parallelogram':para,'trapezoid':trap},[choice('parallelogram','Это параллелограмм?',options),choice('trapezoid','Это трапеция?',options)],None,
                ['Определение параллелограмма требует обе пары параллельных сторон; определение трапеции здесь исключает параллелограммы.',
                 'Равные диагонали или только одна пара равных сторон сами по себе не задают параллелограмм. В недостаточном случае нужны фигуры разных классов, удовлетворяющие условию.',
                 'Выводы по данному условию: параллелограмм '+para+', трапеция '+trap+'.'])

def counterexample(i,j):
    rule=('parallel_pair','equal_diagonals','equal_opposite')[(i+j)%3]
    text={'parallel_pair':'Если AB∥CD, то ABCD — параллелограмм','equal_diagonals':'Если AC=BD, то ABCD — параллелограмм','equal_opposite':'Если AB=CD, то ABCD — параллелограмм'}[rule]
    base=QUADS[4] if rule in ('parallel_pair','equal_diagonals') else [(0,0),(5,0),(6,3),(3,7)]
    points=[(Q(x+i-5),Q(y+j-4)) for x,y in base]
    fields=[number(axis+name,axis+'-координата '+name) for name in 'ABCD' for axis in 'xy']
    vertices=[{'x':'x'+name,'y':'y'+name,'label':name} for name in 'ABCD']
    return {'ru':f'Опровергни утверждение «{text}». Самостоятельно задай ВСЕ четыре вершины строго выпуклого ABCD по порядку обхода: условие утверждения должно выполняться, но хотя бы одна пара противоположных сторон должна быть непараллельной. Подходит любой точный контрпример, не только образец. Вариант №{10*i+j+1}.',
            'en':'Construct a strictly convex quadrilateral counterexample.',
            'answer':json.dumps({axis+name:n(value) for name,p in zip('ABCD',points) for axis,value in zip('xy',p)}),
            'response':{'kind':'geometry_counterexample','rule':rule,'fields':fields,'sameScale':True,'figurePreview':{'vertices':vertices,'closed':True}},
            'hints':['Нужен пример, где предпосылка истинна, а заключение ложно; отсутствие самого условия не опровергает утверждение.',
                     'Вводи вершины по границе без самопересечений. Таблица и чертёж показывают только собственный ввод.'],
            'solution':['Выбираем выпуклый четырёхугольник, удовлетворяющий данной предпосылке.',
                        'Проверяем точными векторами, что не обе пары противоположных сторон параллельны. Одной верной вершины недостаточно.',
                        'Для равных диагоналей подходит равнобедренная трапеция; для одной параллельной пары — любая невырожденная трапеция. Для одной равной пары можно изменить её направление, сохранив длину.']}

def parse_counterexample(raw):
    if not isinstance(raw,str) or not raw or len(raw)>512:raise AnswerError('Введи все восемь координат; предел512 знаков.')
    def unique(pairs):
        result={}
        for key,value in pairs:
            if key in result:raise AnswerError('Повторяющиеся координаты не допускаются.')
            result[key]=value
        return result
    try:value=json.loads(raw,object_pairs_hook=unique)
    except (ValueError,RecursionError):raise AnswerError('Не удалось прочитать координаты.') from None
    keys={axis+name for name in 'ABCD' for axis in 'xy'}
    if not isinstance(value,dict) or set(value)!=keys:raise AnswerError('Нужны обе координаты каждой вершины A,B,C,D.')
    points=[]
    for name in 'ABCD':
        pair=[]
        for axis in 'xy':
            raw=value[axis+name]
            if not isinstance(raw,str) or not raw.strip() or len(raw)>32:raise AnswerError('Координаты вводятся точными числами или дробями.')
            number=parse_number(raw)
            if number is None or abs(number)>10000:raise AnswerError('Координаты должны быть по модулю не больше10000.')
            pair.append(number)
        points.append(tuple(pair))
    return points
def matches(raw,response,target=None):
    if raw is None:return False
    points=parse_counterexample(raw);pred=quad_predicates(points)
    if not pred['convex'] or pred['parallelogram']:return False
    a,b,c,d=points;rule=response.get('rule')
    if rule=='parallel_pair':return cross(vector(a,b),vector(c,d))==0
    if rule=='equal_diagonals':return dot(vector(a,c),vector(a,c))==dot(vector(b,d),vector(b,d))
    if rule=='equal_opposite':return dot(vector(a,b),vector(a,b))==dot(vector(c,d),vector(c,d))
    raise AnswerError('Неизвестное условие контрпримера.')
def describe(raw,response):
    try:return ', '.join(name+'('+n(x)+';'+n(y)+')' for name,(x,y) in zip('ABCD',parse_counterexample(raw)))
    except (AnswerError,TypeError,ValueError):return '—'

def all_trig(i,j):
    leg1,leg2,hyp=[(3,4,5),(5,12,13),(8,15,17),(7,24,25),(20,21,29)][(i+j)%5];scale=Q(i%3+1,2)
    leg1*=scale;leg2*=scale;hyp*=scale
    names=list('ABC' if i%2==0 else 'KLM');names=names[j%3:]+names[:j%3];a,b,c=names
    alpha=a if j%2==0 else b;opposite=leg2 if alpha==a else leg1;adjacent=leg1 if alpha==a else leg2
    diagram=triangle_diagram(sides=[leg2,leg1,hyp],i=i,j=j,names=names,points={a:(float(leg1),0),b:(0,float(leg2)),c:(0,0)})
    diagram['angles']=[{'vertex':c,'from':a,'to':b,'label':'90°','right':True},{'vertex':alpha,'from':c,'to':b if alpha==a else a,'label':'α'}]
    edges=[a+b,b+c,c+a];options=[(edge,edge) for edge in edges]
    values={'hyp':a+b,'opposite':b+c if alpha==a else c+a,'adjacent':c+a if alpha==a else b+c,
            'sin':n(opposite/hyp),'cos':n(adjacent/hyp),'tg':n(opposite/adjacent),'ctg':n(adjacent/opposite)}
    fields=[choice('hyp','Гипотенуза',options),choice('opposite','Противолежащий α катет',options),choice('adjacent','Прилежащий α катет',options)]+[number(key,key+' α (точная дробь)') for key in ('sin','cos','tg','ctg')]
    return task(f'В прямоугольном {a}{b}{c} ∠{c}=90°, α=∠{alpha}. Длины {a}{c}={n(leg1)}, {b}{c}={n(leg2)}, {a}{b}={n(hyp)}. Самостоятельно укажи роли сторон и ВСЕ четыре отношения для отмеченного угла; ориентация рисунка не задаёт прилежащий катет. Вариант №{10*i+j+1}.',values,fields,diagram,
                [f'Гипотенуза напротив прямого угла: {a}{b}. Для α противолежащий катет {values["opposite"]}, прилежащий {values["adjacent"]}.',
                 f'sin α=противолежащий/гипотенуза={values["sin"]}; cos α=прилежащий/гипотенуза={values["cos"]}.',
                 f'tg α=противолежащий/прилежащий={values["tg"]}; ctg α=прилежащий/противолежащий={values["ctg"]}. Последние два взаимно обратны, а sin²+cos²=1.'])

THEORY=(
 'Невырожденный треугольник имеет положительные стороны со строгим неравенством суммы двух меньших и положительные углы с суммой180°. По сторонам: разносторонний, равнобедренный, равносторонний; в полях классы по сторонам взаимоисключающие. По углам: остроугольный, прямоугольный, тупоугольный. Равнобедренный может быть любого из этих угловых видов.',
 'Большему углу противолежит большая сторона; равным углам — равные стороны, и наоборот. При BC=a,CA=b,AB=c противоположные углы соответственно A,B,C. Для наибольшей стороны z сравнение z² с x²+y² определяет вид по углам.',
 'Окружность — граница d=r, круг — область d≤r. Радиус идёт от центра к границе, хорда соединяет две граничные точки, диаметр — хорда через центр, дуга — часть границы. Центральный угол имеет вершину в центре, вписанный — на окружности; для одной дуги вписанный равен половине центрального.',
 'Для прямой на расстоянии d от центра: d<r даёт секущую с двумя точками, d=r касательную с одной, d>r внешнюю без точек. Для двух окружностей сравни d с R+r и |R−r|. Равенства дают внешнее и внутреннее касания; между границами две общие точки. При d=0 равные радиусы дают совпадение, разные — концентрические разные окружности.',
 'При секущей соответственные занимают одинаковые места у пересечений. Внутренние накрест лежащие находятся в полосе и по разные стороны секущей; внутренние односторонние — по одну. Есть также внешние пары. Номер метки не определяет тип: следи за лучами. Рисунок схематический.',
 'Равенство соответственных либо внутренних накрест лежащих, а также сумма180° внутренних односторонних — три признака параллельности. При уже данных параллельных получаем соответствующие свойства. Две различные прямые, перпендикулярные третьей, параллельны; одной перпендикулярности недостаточно.',
 'Параллелограмм имеет две пары параллельных противоположных сторон. Здесь трапеция имеет РОВНО одну пару, поэтому не включает параллелограммы. У равнобедренной трапеции равны боковые стороны, углы при каждом основании и диагонали; у прямоугольной боковая перпендикулярна основанию и два прямых угла. У любой трапеции сумма углов при боковой стороне180°. Прямоугольник и ромб включаются в параллелограммы, квадрат одновременно прямоугольник и ромб.',
 'Точные координатные проверки: векторы параллельны при нулевом определителе, перпендикулярны при нулевом скалярном произведении, длины равны при равных квадратах длин. Для контрпримера нужны истинная предпосылка и ложное заключение; выпуклый порядок всех четырёх вершин обязателен.',
 'Для отмеченного острого угла прямоугольного треугольника: sin=противолежащий/гипотенуза, cos=прилежащий/гипотенуза, tg=противолежащий/прилежащий, ctg=прилежащий/противолежащий. Гипотенуза напротив прямого угла; при выборе другого острого угла роли катетов меняются.')
EXAMPLES={
 'triangles':(('Стороны против A,B,C равны5,5,8.','Неравенство5+5>8 выполнено.','Две стороны равны, значит A=B; напротив8 угол C больше обоих.','64>25+25, поэтому треугольник равнобедренный тупоугольный.'),('Углы A=45°,B=90°,C=45°.','Все положительны, сумма180°.','Равны A,C, поэтому BC=AB; напротив B лежит наибольшая CA.','Это равнобедренный прямоугольный треугольник; две классификации независимы.')),
 'circles':(('R=5,r=3,d=2: как расположены окружности?','|R−r|=2, R+r=8.','d=|R−r|>0, значит внутреннее касание.','Одна общая точка; при d=0 и R=r было бы совпадение, а не касание.'),('Дуга AB равна80°, O — центр, C на другой дуге.','∠AOB центральный и равен80°.','∠ACB вписанный и равен40°.','Тип определяется вершиной и сторонами угла; внутренний угол с произвольной вершиной не становится центральным.')),
 'transversals':(('Два угла внутри полосы по разные стороны секущей равны67°.','Это внутренние накрест лежащие — тип определяется расположением лучей.','Их равенство является признаком параллельности.','Если прямые уже параллельны, равенство было бы свойством; обратное направление требует проверки условия.'),('Внутренние односторонние равны112° и69°.','Сумма181°, а не180°.','Признак не выполнен; при этих точных данных прямые не параллельны.','Внешнее сходство горизонтальных линий на схеме не отменяет числовое противоречие.')),
 'quadrilaterals':(('AB∥CD: обязательно ли это параллелограмм?','Нет: известно лишь одно отношение параллельности.','A(0;0),B(8;0),C(6;3),D(2;3) дают выпуклую трапецию.','AB∥CD, но BC не параллельна AD: предпосылка истинна, заключение ложно.'),('У квадрата какие классы?','Обе пары противоположных сторон параллельны, все углы прямые.','Все стороны равны: квадрат — прямоугольник, ромб и параллелограмм.','Трапецией он не является при определении РОВНО одной параллельной пары.')),
 'trig':(('Катеты3 и4, гипотенуза5; напротив α катет3.','Прилежащий катет4; роли устанавливаются относительно α.','sin α=3/5, cos α=4/5.','tg α=3/4, ctg α=4/3; замена угла меняет эти отношения местами.'),('Катеты5 и12, гипотенуза13; напротив β катет12.','sin β=12/13, cos β=5/13.','tg β=12/5, ctg β=5/12.','Проверки: sin²+cos²=1, tg·ctg=1; поворот рисунка ничего не меняет.'))}

def add(slug,grade,title,families,goals):
    identifier=f'g{grade}-geometry-concepts-{slug}'
    body=material('Распознавай все подписанные элементы и проверяй определения по точным данным, а не по внешнему виду.',THEORY,EXAMPLES[slug],
                  (('Делаю вывод по масштабу схемы.','Используй подписи и условия.'),('Проверяю только одну вершину или один случай.','Нужно выполнить весь набор условий.'),('Считаю необходимое условие достаточным.','Найди контрпример или примени точную теорему.')),
                  (('Трапеция включает параллелограмм в этом уроке?','Нет: ровно одна пара параллельных сторон.'),('При d=0,R=r две окружности касаются?','Нет, совпадают.'),('Чему равен tg·ctg острого угла?','1.')))
    TOPICS.append({'id':identifier,'grade':grade,'section':'Геометрические понятия и распознавание','title':title,'description':body['intro'],'formula':r'$\text{условие}\Rightarrow\text{проверяемый вывод}$','lesson':body,'order':390+len(TOPICS),'sat':'','satReady':False,'prerequisites':[]})
    FAMILIES[identifier]=families;LEVELS_BY_TOPIC[identifier]=tuple('hard' for _ in families)
    for code,status,text in goals:GOAL_EVIDENCE.append({'subject':'geometry','code':code,'topic':identifier,'status':status,'evidence':text})
add('triangles',7,'Виды треугольников и противоположные элементы',(side_classification,angle_classification,order_from_sides,order_from_angles),
    [('7.1.1.13','F','Обе классификации, все допустимые угловые/сторонние виды, перестановки, равенства и невозможные положительные/вырожденные/неположительные условия проверяются самостоятельно.'),
     ('7.1.1.20','P','Прямые и обратные сравнения всех пар сторон/углов с перестановками и равенствами вводятся самостоятельно; общее доказательство теоремы пока не проверяется.')])
add('circles',7,'Разметка окружности и все взаимные положения',(circle_elements,central_inscribed,line_circle,two_circles),
    [(code,'F','Распознаются подписанные центр, радиус, диаметр, хорда, дуга, круг/окружность, центральный/вписанный углы и их меры; точные d,r,R покрывают все положения прямой/окружностей, оба касания, концентричность и совпадение.') for code in ('7.1.1.28','7.1.1.29','7.1.2.11','7.1.2.12')])
add('transversals',7,'Углы секущей: распознавание, признаки и свойства',(identify_pairs,parallel_criterion,parallel_property,common_perpendicular),
    [(code,'F','Пары определяются по подписанным лучам переставленного схематического рисунка без данного названия; все три признака и обратные свойства, ложные численные случаи и общий перпендикуляр проверяются.') for code in ('7.1.2.3','7.1.2.5','7.1.2.7')])
add('quadrilaterals',8,'Классы четырёхугольников и собственный контрпример',(quadrilateral_classification,quadrilateral_sufficiency,counterexample),
    [(code,'F','Точные предикаты всех четырёх вершин распознают параллелограммы, включённые классы и все виды трапеций при РОВНО одной параллельной паре; различаются достаточные условия, вводится любой собственный выпуклый контрпример.') for code in ('8.1.1.3','8.1.1.11')])
add('trig',8,'Четыре тригонометрических отношения отмеченного угла',(all_trig,),
    [('8.1.3.2','F','Самостоятельно выбираются все роли сторон и вводятся sin,cos,tg,ctg точными числами для разных имён, обоих острых углов, поворотов/отражений и пяти рациональных пифагоровых троек.')])
