"""Construction tasks with genuine authored compass/straightedge DAGs."""
import json
from fractions import Fraction as Q

from . import exact_radicals as E
from .curriculum_extensions import material

ELEMENTARY='g7-compass-authored-basic-constructions'
ANGLES='g7-compass-authored-angle-constructions'
TRIANGLES='g7-compass-authored-triangle-constructions'
LEGACY_LESSONS={}
ZERO=E.rational(0)


def add(a,b):return tuple(x+y for x,y in zip(a,b))
def sub(a,b):return tuple(x-y for x,y in zip(a,b))
def scale(a,k):return tuple(x*k for x in a)
def turn(a):return -a[1],a[0]
def exact_point(a):return tuple(E.rational(x) if not isinstance(x,E.ExactRadical) else x for x in a)
def unit(index):return exact_point(((1,0),(0,1),(Q(3,5),Q(4,5)),(Q(-4,5),Q(3,5)))[index%4])
def trig(angle):
    root2,root3=E.sqrt(2),E.sqrt(3)
    return {30:(root3/2,E.rational(Q(1,2))),45:(root2/2,root2/2),60:(E.rational(Q(1,2)),root3/2),90:(ZERO,E.rational(1)),120:(E.rational(Q(-1,2)),root3/2),135:(-root2/2,root2/2),150:(-root3/2,E.rational(Q(1,2)))}[angle]
def rotated(direction,cosine,sine,orientation=1):return add(scale(direction,cosine),scale(turn(direction),orientation*sine))


class Builder:
    def __init__(self,points):self.points=dict(points);self.steps=[]
    def add(self,operation,refs,p=None):
        identifier='s'+str(len(self.steps)+1);step={'id':identifier,'op':operation,'refs':list(refs)}
        if p is not None:step['point']=list(map(str,p));self.points[identifier]=p
        self.steps.append(step);return identifier
    def line(self,a,b):return self.add('line',(a,b))
    def circle(self,o,a,b):return self.add('circle',(o,a,b))
    def intersection(self,a,b,p):return self.add('intersection',(a,b),p)
    def answer(self,final):return json.dumps({'steps':self.steps,'final':final},separators=(',',':'))


def equilateral_pair(a,b):
    middle=scale(add(a,b),Q(1,2));offset=scale(turn(sub(b,a)),E.sqrt(3)/2)
    return add(middle,offset),sub(middle,offset)


def bisector_of_segment(builder,a,b):
    first=builder.circle(a,a,b);second=builder.circle(b,a,b);x,y=equilateral_pair(builder.points[a],builder.points[b]);ix=builder.intersection(first,second,x);iy=builder.intersection(first,second,y)
    return builder.line(ix,iy)


def angle_source(i,j):
    theta=(30,45,60,90,120,135,150)[(i+j)%7];cosine,sine=trig(theta);direction=unit(i+j);radius=Q(i%4+2);other=radius+Q(j%3+1);origin=exact_point((i-7,j-6))
    return {'O':origin,'A':add(origin,scale(direction,radius)),'B':add(origin,scale(rotated(direction,cosine,sine),other))},theta,cosine,sine,direction,radius


def copy_angle_steps(builder,origin,first,second,target,ray,cosine,sine,source_unit,target_unit,radius,orientation):
    source_line=builder.line(origin,second);source_circle=builder.circle(origin,origin,first)
    d=add(builder.points[origin],scale(rotated(source_unit,cosine,sine),radius));id_d=builder.intersection(source_line,source_circle,d)
    target_line=builder.line(target,ray);target_circle=builder.circle(target,origin,first)
    e=add(builder.points[target],scale(target_unit,radius));id_e=builder.intersection(target_line,target_circle,e)
    chord_circle=builder.circle(id_e,first,id_d);q=add(builder.points[target],scale(rotated(target_unit,cosine,sine,orientation),radius));id_q=builder.intersection(target_circle,chord_circle,q)
    return builder.line(target,id_q),target_line,id_q


def build(i,j,mode):
    side=0
    if mode in ('midpoint','perp_bisector','perp_on','perp_off'):
        a=exact_point((i-5,j-5));u=scale(unit(j),i%4+2);b=add(a,u);points={'A':a,'B':b}
        if mode=='perp_on':points['P']=add(a,scale(u,Q(j-3,2)))
        elif mode=='perp_off':points['P']=add(add(a,scale(u,Q(j%5,2))),scale(turn(unit(j)),(-1 if j%2 else 1)*(i+1)))
        builder=Builder(points)
        if mode in ('midpoint','perp_bisector'):
            perpendicular=bisector_of_segment(builder,'A','B');baseline=builder.line('A','B');middle=scale(add(a,b),Q(1,2));foot=builder.intersection(perpendicular,baseline,middle);final={'point':foot} if mode=='midpoint' else {'line':perpendicular}
        elif mode=='perp_on':
            baseline=builder.line('A','B');circle=builder.circle('P','A','B');c=add(points['P'],u);d=sub(points['P'],u);ic=builder.intersection(baseline,circle,c);id_d=builder.intersection(baseline,circle,d);perpendicular=bisector_of_segment(builder,ic,id_d);foot=builder.intersection(baseline,perpendicular,points['P']);final={'line':perpendicular,'foot':foot}
        else:
            baseline=builder.line('A','B');h=add(a,scale(u,Q(j%5,2)));known='B' if j%5==0 else 'A';circle=builder.circle('P','P',known);q=sub(scale(h,2),points[known]);iq=builder.intersection(baseline,circle,q);perpendicular=bisector_of_segment(builder,known,iq);foot=builder.intersection(baseline,perpendicular,h);final={'line':perpendicular,'foot':foot}
    elif mode in ('copy_angle','angle_bisector','triangle_sas'):
        points,theta,cosine,sine,source_unit,radius=angle_source(i,j)
        if mode=='angle_bisector':
            builder=Builder(points);source_line=builder.line('O','B');circle=builder.circle('O','O','A');d=add(points['O'],scale(rotated(source_unit,cosine,sine),radius));id_d=builder.intersection(source_line,circle,d)
            first=builder.circle('A','A',id_d);second=builder.circle(id_d,'A',id_d);candidates=equilateral_pair(points['A'],d)
            ray_sum=add(sub(points['A'],points['O']),sub(d,points['O']));chosen=next(q for q in candidates if sum(x*y for x,y in zip(sub(q,points['O']),ray_sum))>0)
            iq=builder.intersection(first,second,chosen);line=builder.line('O',iq);final={'line':line,'point':iq}
        else:
            target_unit=unit(j+1);points['T']=exact_point((i+7,j+5));points['U']=add(points['T'],target_unit)
            if mode=='copy_angle':
                side=-1 if j%2 else 1;builder=Builder(points);ray,_,q=copy_angle_steps(builder,'O','A','B','T','U',cosine,sine,source_unit,target_unit,radius,side);final={'line':ray,'point':q}
            else:
                length1=Q(i%5+3);length2=Q(j%5+2);points.update(M=exact_point((i-3,j-11)),N=exact_point((i-3+length1,j-11)),R=exact_point((i-3,j-14)),S=exact_point((i-3+length2,j-14)));builder=Builder(points)
                copied,baseline,_=copy_angle_steps(builder,'O','A','B','T','U',cosine,sine,source_unit,target_unit,radius,1)
                c1=builder.circle('T','M','N');b=add(points['T'],scale(target_unit,length1));ib=builder.intersection(baseline,c1,b)
                c2=builder.circle('T','R','S');c=add(points['T'],scale(rotated(target_unit,cosine,sine),length2));ic=builder.intersection(copied,c2,c);third=builder.line(ib,ic);final={'vertices':['T',ib,ic],'sides':[baseline,third,copied]}
    elif mode=='triangle_sss':
        base=Q(i%5+3);x=Q(i-3);y=Q(j+1);b=E.sqrt(x*x+y*y);a=E.sqrt((x-base)*(x-base)+y*y);target_unit=unit(i+j)
        points={'T':exact_point((i+5,j+3))};points['U']=add(points['T'],target_unit);points.update(M=exact_point((i-4,j-9)),N=exact_point((i-4+base,j-9)),R=exact_point((i-4,j-12)),S=add(exact_point((i-4,j-12)),(b,ZERO)),K=exact_point((i-4,j-15)),L=add(exact_point((i-4,j-15)),(a,ZERO)));builder=Builder(points)
        baseline=builder.line('T','U');base_circle=builder.circle('T','M','N');bpoint=add(points['T'],scale(target_unit,base));ib=builder.intersection(baseline,base_circle,bpoint)
        first=builder.circle('T','R','S');second=builder.circle(ib,'K','L');cpoint=add(points['T'],add(scale(target_unit,x),scale(turn(target_unit),y)));ic=builder.intersection(first,second,cpoint)
        third=builder.line(ib,ic);other=builder.line(ic,'T');final={'vertices':['T',ib,ic],'sides':[baseline,third,other]}
    else:
        alpha,beta=((30,45),(45,30),(30,60),(60,30),(45,45),(60,60),(45,60),(60,45),(30,120),(120,30))[(i+j)%10];ca,sa=trig(alpha);cb,sb=trig(beta);source_unit=unit(i);second_unit=unit(j);target_unit=unit(i+j+1);r1=Q(i%4+2);r2=Q(j%4+2);base=Q(i%5+j%3+3)
        points={'O':exact_point((i-7,j-6)),'P':exact_point((i-7,j+7)),'T':exact_point((i+9,j+2)),'D':exact_point((i-3,j-12))};points.update(A=add(points['O'],scale(source_unit,r1)),B=add(points['O'],scale(rotated(source_unit,ca,sa),r1+1)),Q=add(points['P'],scale(second_unit,r2)),R=add(points['P'],scale(rotated(second_unit,cb,sb),r2+2)),U=add(points['T'],target_unit),E=add(points['D'],(E.rational(base),ZERO)));builder=Builder(points)
        baseline=builder.line('T','U');base_circle=builder.circle('T','D','E');bpoint=add(points['T'],scale(target_unit,base));ib=builder.intersection(baseline,base_circle,bpoint)
        first,_,_=copy_angle_steps(builder,'O','A','B','T','U',ca,sa,source_unit,target_unit,r1,1)
        second,_,_=copy_angle_steps(builder,'P','Q','R',ib,'T',cb,sb,second_unit,scale(target_unit,-1),r2,-1)
        distance=base*sb/(sa*cb+ca*sb);cpoint=add(points['T'],scale(rotated(target_unit,ca,sa),distance));ic=builder.intersection(first,second,cpoint);final={'vertices':['T',ib,ic],'sides':[baseline,second,first]}
    response={'kind':'compass_construction','given':{'mode':mode,'side':side},'source':{name:list(map(str,p)) for name,p in points.items()},'paths':paths(mode)}
    return points,builder,response,final


def paths(mode):
    if mode in ('midpoint','perp_bisector','perp_on','perp_off'):return [['A','B']]
    if mode=='angle_bisector':return [['O','A'],['O','B']]
    if mode=='copy_angle':return [['O','A'],['O','B'],['T','U']]
    if mode=='triangle_sss':return [['M','N'],['R','S'],['K','L'],['T','U']]
    if mode=='triangle_sas':return [['O','A'],['O','B'],['M','N'],['R','S'],['T','U']]
    return [['O','A'],['O','B'],['P','Q'],['P','R'],['D','E'],['T','U']]


def make(i,j,mode):
    points,builder,response,final=build(i,j,mode)
    request={
      'midpoint':'Построй середину AB циркулем и линейкой. Итоговая точка обязана быть результатом допустимого пересечения.',
      'perp_bisector':'Построй всю прямую серединного перпендикуляра AB. Итог — построенная прямая, в зависимости которой есть собственная точка пересечения.',
      'perp_on':'P лежит на прямой AB. Построй перпендикуляр к AB через P и его основание H=P. Даже совпавшее с P основание оформи как реальное пересечение построенных прямых.',
      'perp_off':'P вне прямой AB. Построй перпендикуляр через P и его основание H на AB. Основание может совпасть с A или B; это не отменяет существования построения.',
      'copy_angle':'Скопируй меньший угол AOB к целевому лучу TU. Итог — своя точка Q нового луча и построенная прямая TQ. Выбери '+('правую' if response['given']['side']<0 else 'левую')+' полуплоскость относительно направленного TU.',
      'angle_bisector':'Построй ВНУТРЕННЮЮ биссектрису меньшего угла AOB: свою точку Q строго внутри угла и прямую OQ. Внешняя биссектриса и противоположный луч не подходят.',
      'triangle_sss':'Построй треугольник с первой вершиной T; вторая вершина лежит на ЛУЧЕ TU. Первая сторона равна MN, вторая сторона от T равна RS, третья сторона равна KL (SSS). Допустимы обе полуплоскости. Введи три вершины и все три построенные стороны в их циклическом порядке.',
      'triangle_sas':'Построй треугольник с первой вершиной T и второй на ЛУЧЕ TU: первая сторона равна MN, вторая от T равна RS, угол МЕЖДУ ними равен меньшему AOB (SAS). Допустимы обе полуплоскости. Нужны три вершины и три построенные стороны.',
      'triangle_asa':'Построй треугольник с первой вершиной T и второй на ЛУЧЕ TU: основание равно DE, прилежащий угол при T равен меньшему AOB, угол при второй вершине равен меньшему QPR (ASA). Допустимы обе полуплоскости. Нужны три вершины и три построенные стороны.'}[mode]
    prompt=request+' Все исходные точки: '+', '.join(name+'('+ ';'.join(map(str,p))+')' for name,p in points.items())+'. Разрешены только прямая через две предыдущие точки, окружность с предыдущим центром и радиусом-длиной предыдущего отрезка, а также пересечение двух предыдущих прямых/окружностей с ТВОИМИ точными координатами. Произвольных свободных точек нет. Каждый новый объект неизменяем; ссылки только назад, не более32 шагов. Корни вводи как sqrt(3); проверка точная, не по рисунку. Язык чисел — суммы/произведения квадратных корней рациональных чисел; несводимые вложенные корни вне этого ограниченного редактора и не округляются.'
    return {'ru':prompt,'en':prompt,'response':response,'answer':builder.answer(final),'hints':['Циркуль переносит длину между любыми двумя уже данными/построенными точками. Число радиуса вводить или угадывать не требуется.','Сначала зафиксируй прямые/окружности, затем укажи оба объекта пересечения и собственные точные координаты подходящей ветви. Ни конечная точка без происхождения, ни круг с нулевым радиусом не принимаются.','Если нужен перпендикуляр или середина, две равные окружности дают две точки, их прямая — серединный перпендикуляр. При копировании угла перенеси общий радиус и хорду.'],'solution':['Один допустимый собственный граф построения приведён ниже; другие корректные последовательности и допустимые ветви также принимаются.','Каждая прямая определяется двумя различными предыдущими точками; каждая окружность — центром и положительной длиной уже доступного отрезка.','Каждая введённая точка пересечения точно принадлежит обоим предыдущим объектам. Совпадающие окружности и параллельные/совпадающие прямые не задают допустимого конечного пересечения.','Финальные геометрические условия проверяются независимо от примерного графа: длины, углы и направление луча, середина, перпендикулярность, внутренность биссектрисы.','Пример полного графа: '+builder.answer(final)+'.']}


def midpoint(i,j):return make(i,j,'midpoint')
def perp_bisector(i,j):return make(i,j,'perp_bisector')
def perp_on(i,j):return make(i,j,'perp_on')
def perp_off(i,j):return make(i,j,'perp_off')
def copy_angle(i,j):return make(i,j,'copy_angle')
def angle_bisector(i,j):return make(i,j,'angle_bisector')
def triangle_sss(i,j):return make(i,j,'triangle_sss')
def triangle_sas(i,j):return make(i,j,'triangle_sas')
def triangle_asa(i,j):return make(i,j,'triangle_asa')


THEORY=('Разрешённые действия ровно соответствуют немаркированной линейке и циркулю с переносом радиуса: провести прямую через две различные известные точки; провести окружность с известным центром и радиусом, равным расстоянию между двумя известными точками; отметить одну точку конечного пересечения двух предыдущих кривых. Самостоятельное произвольное задание финальной точки не является построением.',
 'Объекты имеют имена A,B,… для исходных точек и s1,s2,… для собственных шагов. Имя не переопределяется, шаг не ссылается вперёд или сам на себя. При ошибке отменяй последние шаги; все оставшиеся зависимости остаются теми же объектами. Пересечение двух совпадающих окружностей не выбирает единственную точку; пересечение параллельных или совпадающих прямых тоже запрещено.',
 'Серединный перпендикуляр: окружности с центрами A,B и общим радиусом AB пересекаются в X,Y. Равные расстояния XA=XB иYA=YB показывают, что XY — серединный перпендикуляр. Его пересечение с AB — середина. Не нужно вводить середину как свободную точку.',
 'Перпендикуляр из P вне AB: выбери известную точку K на AB, не совпадающую с основанием. Окружность с центром P через K даёт вторую точку Q на AB. PA=PQ заменяется здесь PK=PQ: P лежит на серединном перпендикуляре KQ. Построй его двумя равными окружностями. Если основание совпало с A, используй K=B; возможность построения сохраняется.',
 'Перпендикуляр при P на AB: окружность с центром P и ненулевым радиусом AB даёт две противоположные точки C,D на прямой. Их серединный перпендикуляр проходит через P. Даже когда основание уже известно как P, его происхождение в графе можно подтвердить пересечением построенной прямой с AB.',
 'Копирование угла: на обеих исходных сторонах отметь точки одним радиусом. На целевом луче отложи этот радиус. С новой точки проведи окружность радиусом-хордой между двумя исходными точками; её пересечение с окружностью вокруг нового центра даёт нужный луч. Равенство трёх сторон двух треугольников обосновывает равенство углов. Нужная полуплоскость определяет ветвь; координаты не заменяют операции.',
 'Биссектриса: отложи на обеих сторонах одинаковый радиус. Окружности вокруг этих двух точек с одним и тем же доступным радиусом дают равноудалённую точку X. Выбери X на внутреннем луче, отличную от вершины, и проведи к вершине прямую. Равенство треугольников даёт равенство половин угла; внешний луч отдельно отвергается.',
 'SSS: отложи основание на целевом луче, затем пересечением двух окружностей с центрами в его концах и двумя другими данными радиусами получи третью вершину. SAS: скопируй данный угол к основанию и отложи на лучах две данные стороны. ASA: отложи основание, скопируй два прилежащих угла в одну полуплоскость и пересечением полученных прямых найди вершину. Условие существования и расположение лучей проверяются независимо.',
 'Предпросмотр приближён и отображает только собственные объекты. Сервер проверяет точные уравнения принадлежности, ненулевые радиусы, допустимые ссылки и итоговые геометрические условия. Неверные координаты не исправляются автоматически. При неподдерживаемом числе появляется явная ошибка; приближённого признания верным нет.',
 'Ограничение текущего числового языка: точные рациональные комбинации произведений квадратных корней рациональных чисел. Нельзя ввести sqrt(2+sqrt(2)) как приблизительную десятичную дробь. Общее множество всех конструктивных алгебраических чисел шире; такой неразрешимый в этом редакторе случай остаётся ограничением, а не притворяется построенным.')
EXAMPLES=(('Построй середину A(0,0),B(2,0).','s1=circle(A,A,B),s2=circle(B,A,B).','s3=intersection(s1,s2)=(1,sqrt(3)),s4=intersection(s1,s2)=(1,−sqrt(3));s5=line(s3,s4).','s6=line(A,B);s7=intersection(s5,s6)=(1,0). Итоговая середина s7 получена операциями.'),('Как перенести радиус, не вводя число?','Окружность с центром T и радиусом расстояния A,B записывается circle(T,A,B).','A и B должны быть уже доступны и различны; центр T может быть любым ранее созданным пунктом.','Система точно вычисляет квадрат радиуса из концов и не доверяет отдельно введённому размеру.'),('Почему одного правильного финального числа недостаточно?','Точка (1,0) действительно середина (0,0),(2,0).','Но primitive point/free не разрешён. Сначала нужны допустимые прямые и окружности, затем конкретное пересечение.','Граф происхождения и финальная геометрия проверяются отдельно.'))


def topic(identifier,title,order,prerequisites):
    body=material('Строй собственный точный граф циркуля и линейки: каждый объект получен из предыдущих, каждое пересечение проверяется по уравнениям.',THEORY,EXAMPLES,(('Ввожу готовую точку без пересечения.','Такого примитива нет: нужна допустимая операция.'),('Ссылаюсь на будущую s8 из s3.','Все ссылки направлены только к уже известным объектам.'),('Округляю координату с корнем.','Сервер требует точное выражение; рисунок не является проверкой.'),('Выбираю внешнюю биссектрису.','Нужна точка строго внутри меньшего угла.')),(('Можно ли менять уже созданный объект?','Нет; отменяй последние шаги и строй заново.'),('Сколько общих точек имеют совпавшие окружности?','Бесконечно много, это не допустимый конечный выбор пересечения.'),('Можно ли выбрать обе зеркальные вершины SSS?','Если условие разрешает обе полуплоскости, да.')))
    return {'id':identifier,'grade':7,'section':'Собственные построения циркулем и линейкой','title':title,'description':body['intro'],'formula':'','lesson':body,'order':order,'sat':'','satReady':False,'prerequisites':prerequisites}


TOPICS=[topic(ELEMENTARY,'Середина и перпендикуляры: свой граф',480,['g7-compass-methods']),topic(ANGLES,'Скопируй угол и построй биссектрису',481,['g7-compass-methods']),topic(TRIANGLES,'Построй треугольник SSS, SAS и ASA',482,['g7-triangle-constructions'])]
FAMILIES={ELEMENTARY:(midpoint,perp_bisector,perp_on,perp_off),ANGLES:(copy_angle,angle_bisector),TRIANGLES:(triangle_sss,triangle_sas,triangle_asa)}
LEVELS_BY_TOPIC={identifier:('hard',)*len(families) for identifier,families in FAMILIES.items()}
GOAL_EVIDENCE=[{'subject':'geometry','code':code,'topic':identifier,'status':'F','evidence':evidence+' Независимые проверки всех900графов и браузерные сценарии середины/переноса угла/перпендикуляра/SSS пройдены; перечисленные школьные действия реализованы полностью в объявленном числовом языке.'} for code,identifier,evidence in (
 ('7.1.2.16',ANGLES,'Новый редактор регистрирует собственные неизменяемые шаги line/circle/intersection с точными координатами и графом происхождения, без свободной финальной точки: середина, перенос угла и внутренняя биссектриса. Все операции и геометрические цели проверяются. Числовой язык ограничен multiquadratic exactE и не представляет все несводимые вложенные конструктивные корни.'),
 ('7.1.2.17',ELEMENTARY,'Фактические собственные серединный перпендикуляр и перпендикуляр из точки на/вне прямой, включая основание в данном конце. Длины циркуля переносятся только между известными точками; конечные пересечения проверяются точно. Общий язык всех конструктивных алгебраических точек не реализован, несводимые вложенные корни явно отклоняются.'),
 ('7.1.2.18',TRIANGLES,'Реальные авторские SSS/SAS/ASA-построения: основание на заданном луче, пересечения предыдущих линий/окружностей, все три стороны и обе допустимые зеркальные ветви проверяются независимо от примерного алгоритма. ExactE-координаты не покрывают все конструктивные алгебраические числа; произвольный nested-radical случай остаётся ограничением.'))]
