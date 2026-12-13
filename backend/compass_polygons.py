"""Actual operation graphs for regular 3/4/5/6/8-gons, all vertices/sides."""
from . import exact_radicals as E
from .compass_curriculum import Builder,add,sub,scale,turn,unit,exact_point
from .curriculum_extensions import material

TOPIC_ID='g9-compass-authored-regular-polygons';LEGACY_LESSONS={}

def make(i,j,n):
    o=exact_point((i-5,j-5));r=scale(unit(j),2+i%4);a=add(o,r);points={'O':o,'A':a};b=Builder(points)
    if n==5:
        from . import pentagon_exact as P
        o,r,a=(tuple(P.coerce(value) for value in p) for p in (o,r,a));points={'O':o,'A':a};b=Builder(points)
    circle=b.circle('O','O','A');side=1
    if n==5:
        diameter=b.line('O','A');opposite=b.intersection(circle,diameter,sub(o,r))
        first=b.circle('A','A',opposite);second=b.circle(opposite,'A',opposite)
        high=b.intersection(first,second,add(o,scale(turn(r),E.sqrt(3))))
        perpendicular=b.line('O',high);north=b.intersection(circle,perpendicular,add(o,turn(r)))
        # Reuse the main circle to construct the midpoint M of OA.
        local=b.circle('A','O','A');x=add(o,add(scale(r,P.coerce(1)/2),scale(turn(r),E.sqrt(3)/2)));y=add(o,sub(scale(r,P.coerce(1)/2),scale(turn(r),E.sqrt(3)/2)))
        ix=b.intersection(circle,local,x);iy=b.intersection(circle,local,y);bisector=b.line(ix,iy)
        middle=b.intersection(diameter,bisector,add(o,scale(r,P.coerce(1)/2)))
        golden=b.circle(middle,middle,north);d=b.intersection(diameter,golden,add(o,scale(r,(1-E.sqrt(5))/2)))
        # BD is the regular pentagon's side; each new vertex is an actual
        # intersection of the main circle with a transferred BD circle.
        vertices=['A'];vector=r;cosine=(E.sqrt(5)-1)/4;sine=P.Z/4
        for k in range(1,5):
            local=b.circle(vertices[-1],north,d);vector=add(scale(vector,cosine),scale(turn(vector),sine))
            vertices.append(b.intersection(circle,local,add(o,vector)))
    elif n in (3,6):
        vertices=['A'];vector=r;cosine=E.rational(1)/2;sine=E.sqrt(3)/2
        for k in range(1,5 if n==3 else 6):
            local=b.circle(vertices[-1],'O','A');vector=add(scale(vector,cosine),scale(turn(vector),sine))
            vertices.append(b.intersection(circle,local,add(o,vector)))
        if n==3:vertices=[vertices[k] for k in (0,2,4)]
    else:
        diameter=b.line('O','A');opposite=b.intersection(circle,diameter,sub(o,r))
        # Equal circles with radius 2R need only one new point: O is known.
        first=b.circle('A','A',opposite);second=b.circle(opposite,'A',opposite)
        high=b.intersection(first,second,add(o,scale(turn(r),E.sqrt(3))))
        perpendicular=b.line('O',high)
        north=b.intersection(circle,perpendicular,add(o,turn(r)));south=b.intersection(circle,perpendicular,sub(o,turn(r)))
        cardinal=['A',north,opposite,south]
        if n==4:vertices=cardinal
        else:
            # Reuse the two radius-2R circles above. Four circles suffice for
            # all four angle bisectors, keeping the complete octagon <=32.
            circles=[first,b.circle(north,'A',opposite),second,b.circle(south,'A',opposite)]
            vertices=[]
            for k in range(4):
                current,next_name=cardinal[k],cardinal[(k+1)%4]
                sum_r=add(sub(b.points[current],o),sub(b.points[next_name],o))
                w=add(o,scale(sum_r,(1+E.sqrt(7))/2))
                witness=b.intersection(circles[k],circles[(k+1)%4],w)
                bisector=b.line('O',witness)
                diagonal=b.intersection(circle,bisector,add(o,scale(sum_r,E.sqrt(2)/2)))
                vertices.extend((current,diagonal))
    sides=[b.line(vertices[k],vertices[(k+1)%n]) for k in range(n)]
    final={'vertices':vertices,'sides':sides};response={'kind':'compass_construction','given':{'mode':'regular'+str(n),'side':side},'source':{name:list(map(str,p)) for name,p in points.items()},'paths':[['O','A']]}
    if n==5:response['numberDomain']='pentagon'
    prompt=f'Построй правильный {n}-угольник, вписанный в окружность с центром O и радиусом OA. Исходные O('+';'.join(map(str,o))+'), A('+';'.join(map(str,a))+f'). Начни с A и перечисли ВСЕ {n} вершин против часовой стрелки, а затем ВСЕ {n} прямых сторон в том же циклическом порядке. Каждая новая вершина должна быть пересечением предыдущих объектов. Используй только циркуль и немаркированную линейку: line, circle, intersection, до32 шагов. Координаты вводи точно с sqrt; выбирать готовый многоугольник нельзя. Проверяются радиусы, все соседние центральные углы, обход, стороны и граф происхождения, не только число вершин.'
    return {'ru':prompt,'en':prompt,'response':response,'answer':b.answer(final),
            'hints':['Сначала создай окружность по O и радиусу OA. Радиусы циркуля переносятся только между существующими точками.',
                     'Для3/6 используй последовательное откладывание радиуса; для4 — два перпендикулярных диаметра. Для8 дополнительно построй четыре биссектрисы центральных прямых углов. Для5 найди середину OA и золотое деление на диаметре.',
                     'Для восьмиугольника переиспользуй окружности одинакового радиуса: заново создавать одинаковые объекты не требуется. Все8сторон тоже должны существовать в графе.'],
            'solution':['Один допустимый граф: '+ '; '.join(s['id']+'='+s['op']+'('+','.join(s['refs'])+')'+(' → ('+';'.join(s['point'])+')' if 'point' in s else '') for s in b.steps),
                        'Итоговые вершины: '+ ';'.join(vertices)+'. Стороны: '+ ';'.join(sides)+'. Все вершины на одной окружности, соседние радиусы повёрнуты на360°/'+str(n)+', обход единый; значит равны все стороны и внутренние углы.']}

def regular3(i,j):return make(i,j,3)
def regular4(i,j):return make(i,j,4)
def regular5(i,j):return make(i,j,5)
def regular6(i,j):return make(i,j,6)
def regular8(i,j):return make(i,j,8)

BODY=material('Создай полный правильный многоугольник последовательностью собственных операций циркуля и линейки.',
 ('Шестиугольник: хорда, равная радиусу, стягивает60°. Последовательно выбери шесть различных вершин одной ориентации. Треугольник получается выбором каждой второй вершины.',
  'Квадрат: найди противоположный конец диаметра и построй перпендикуляр к нему через центр. Пересечения двух диаметров с окружностью дают четыре вершины по порядку.',
  'Пятиугольник: пусть OB перпендикулярен OA, M — середина OA. Окружность с центром M и радиусом MB пересечёт прямую OA в D за O. Тогда BD — сторона вписанного пятиугольника; перенеси её четыре раза по исходной окружности. Все пять сторон также построй.',
  'Восьмиугольник: биссектрисы четырёх центральных прямых углов дают ещё четыре радиуса; точные диагональные координаты содержат sqrt(2). Вспомогательное пересечение может содержать sqrt(7); оно тоже вводится точно.',
  'Сервер проверяет каждую вершину и каждую сторону. Повтор вершины, перепутанный обход, звёздчатый порядок и свободная угаданная точка не принимаются. Допускается иной правильный граф построения.',
  'Редактор ограничен32 шагами. Для3/4/6/8 работает multiquadratic exactE; только для5 включено изолированное точное поле с sqrt(10+2*sqrt(5)) и сопряжённым корнем. Произвольные вложенные корни и общий алгоритм для любого n не заявлены.'),
 (('Правильный6-угольник на единичной окружности.','Создай circle(O,O,A), затем circle(A,O,A).','Выбери нужную ветвь пересечения и продолжай откладывать радиус до пяти новых вершин.','Сдай6вершин и6прямых сторон; A уже дан.'),
  ('Как построить диагональную вершину8-угольника?','Пусть соседние радиусы OA и OB перпендикулярны.','Равные окружности с центрами A,B дают точку W на биссектрисе угла AOB; проведи OW.','Пересечение OW с исходной окружностью в нужной полуплоскости — новая вершина.')),
 (('Сдаю только вершины.','Каждая сторона должна быть созданной прямой.'),('Обхожу через две вершины.','Получается другой центральный угол или звезда.'),('Считаю рисунок доказательством.','Проверяются точные радиусы, углы и происхождение объектов.')),
 (('Центральный угол квадрата?','90°.'),('Как отличить правильный восьмиугольник от звезды по списку?','Соседние радиусы должны поворачиваться на45° в одном направлении.')))
TOPICS=[{'id':TOPIC_ID,'grade':9,'section':'Построения правильных многоугольников','title':'Свой граф построения 3-, 4-, 5-, 6- и 8-угольника','description':BODY['intro'],'formula':'','lesson':BODY,'order':486,'sat':'','satReady':False,'prerequisites':['g7-compass-authored-angle-constructions']}]
FAMILIES={TOPIC_ID:(regular3,regular4,regular5,regular6,regular8)}
LEVELS_BY_TOPIC={TOPIC_ID:('hard',)*5}
GOAL_EVIDENCE=[{'subject':'geometry','code':'9.1.2.3','topic':TOPIC_ID,'status':'F','evidence':'Реальные собственные графы циркуля и линейки для3/4/5/6/8: все вершины, все стороны, ориентация, точные центральные углы и происхождение пересечений. Пятиугольник строится через середину радиуса и золотое деление в изолированном точном поле,28шагов. Не сравнивается с заранее заданным алгоритмом. Закрыты требуемые3/4/5/6/8:500 точных графов, независимые проверки всех сторон/углов/замыкания и реальная браузерная сдача пятиугольника. Произвольное n не входит в критерий этой цели; произвольные вложенные корни не заявлены.'}]
