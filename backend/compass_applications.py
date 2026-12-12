"""Exact authored constructions for Thales applications and trig ratios.

Uses only the existing immutable line/circle/intersection graph. Coordinates
are checked by its exact kernel; the sample sequence is never the rubric.
"""
from fractions import Fraction as Q
from . import exact_radicals as E
from .compass_curriculum import Builder,add,sub,scale,turn,unit,exact_point,bisector_of_segment
from .curriculum_extensions import material

TOPIC_ID='g8-compass-authored-proportions-and-angles';LEGACY_LESSONS={}

def parallel(builder,through,a,b):
    """A parallelogram branch: W=P+B-A, using two transferred radii."""
    p=builder.points[through];pa=builder.points[a];pb=builder.points[b]
    c1=builder.circle(through,a,b);c2=builder.circle(b,a,through)
    w=add(p,sub(pb,pa));iw=builder.intersection(c1,c2,w)
    return builder.line(through,iw)

def build(i,j,mode):
    e=unit(j);v=turn(e);origin=exact_point((i-5,j-5));side=-1 if j%2 else 1
    if mode=='divide_segment':
        n=2+(i+j)%6;a=origin;b=add(a,scale(e,8+i));u=add(a,scale(v,2+j%3));points={'A':a,'B':b,'U':u};builder=Builder(points)
        base=builder.line('A','B');aux=builder.line('A','U');previous='U'
        for k in range(2,n+1):
            circle=builder.circle(previous,'A','U');previous=builder.intersection(aux,circle,add(a,scale(sub(u,a),k)))
        # Through U, parallel to the segment from nU to B; Thales gives AP=AB/n.
        cut=parallel(builder,'U',previous,'B');first=builder.intersection(base,cut,add(a,scale(sub(b,a),Q(1,n))))
        divisions=[first];previous=first
        for k in range(2,n):
            circle=builder.circle(previous,'A',first);previous=builder.intersection(base,circle,add(a,scale(sub(b,a),Q(k,n))));divisions.append(previous)
        given={'mode':mode,'side':0,'n':n};final={'points':divisions};paths=[['A','B'],['A','U']]
        request=f'Раздели AB на {n} равных частей циркулем и линейкой. Вспомогательный луч AU дан вне прямой AB. Укажи ВСЕ {n-1} построенные точки по порядку от A к B. Числовая догадка без допустимого пересечения не принимается.'
    else:
        t=origin;points={'T':t,'U':add(t,e)}
        first=Q(2+i);second=Q(14+j)
        # Given segments are independent of the target ray, not prebuilt answers.
        m=exact_point((i-4,j+8));r=exact_point((i+7,j+10))
        points.update(M=m,N=add(m,scale(e,first)),R=r,S=add(r,scale(v,second)))
        if mode=='proportional_length':
            a=Q(3+j);points.update(V=add(t,v),A=exact_point((i-3,j-12)),B=exact_point((i-3+a,j-12)))
            builder=Builder(points);base=builder.line('T','U');aux=builder.line('T','V')
            circle=builder.circle('T','A','B');x=builder.intersection(base,circle,add(t,scale(e,a)))
            circle=builder.circle('T','R','S');y=builder.intersection(aux,circle,add(t,scale(v,second)))
            circle=builder.circle('T','M','N');z=builder.intersection(aux,circle,add(t,scale(v,first)))
            line=parallel(builder,z,y,x);q=builder.intersection(base,line,add(t,scale(e,a*first/second)))
            final={'point':q};paths=[['T','U'],['T','V'],['A','B'],['M','N'],['R','S']]
            request='Построй на луче TU отрезок TQ длины AB·MN/RS. Используй данные три отрезка и вспомогательный луч TV, но не измерительную линейку. Итог Q должен происходить от собственных допустимых пересечений.'
            side=0
        else:
            builder=Builder(points);base=builder.line('T','U');hip=builder.circle('T','R','S')
            plus=builder.intersection(base,hip,add(t,scale(e,second)));minus=builder.intersection(base,hip,sub(t,scale(e,second)))
            perpendicular=bisector_of_segment(builder,plus,minus)
            if mode=='angle_sine':
                circle=builder.circle('T','M','N');foot=builder.intersection(perpendicular,circle,add(t,scale(v,side*first)))
                offset=parallel(builder,foot,'T','U')
                w=add(scale(e,E.sqrt(second*second-first*first)),scale(v,side*first))
                q=builder.intersection(offset,hip,add(t,w))
            elif mode=='angle_cosine':
                circle=builder.circle('T','M','N');foot=builder.intersection(base,circle,add(t,scale(e,first)))
                axis=builder.intersection(perpendicular,hip,add(t,scale(v,side*second)))
                offset=parallel(builder,foot,'T',axis)
                w=add(scale(e,first),scale(v,side*E.sqrt(second*second-first*first)))
                q=builder.intersection(offset,hip,add(t,w))
            else:
                # tan: adjacent=second, opposite=first. cot: exchange those legs.
                adjacent,opposite=(second,first) if mode=='angle_tangent' else (first,second)
                if mode=='angle_tangent':foot=plus
                else:
                    circle=builder.circle('T','M','N');foot=builder.intersection(base,circle,add(t,scale(e,adjacent)))
                axis=builder.intersection(perpendicular,hip,add(t,scale(v,side*second)))
                offset=parallel(builder,foot,'T',axis)
                circle=builder.circle(foot,'M','N') if mode=='angle_tangent' else builder.circle(foot,'R','S')
                q=builder.intersection(offset,circle,add(t,add(scale(e,adjacent),scale(v,side*opposite))))
            ray=builder.line('T',q);final={'line':ray,'point':q};paths=[['T','U'],['M','N'],['R','S']]
            function={'angle_sine':'sin','angle_cosine':'cos','angle_tangent':'tg','angle_cotangent':'ctg'}[mode]
            request=f'Построй ОСТРЫЙ угол UTQ, у которого {function}(UTQ)=MN/RS. Точка Q должна лежать '+('слева' if side>0 else 'справа')+' от направленного TU. Сдай построенную прямую TQ и свою точку Q; отношение задаётся данными отрезками, а не готовым углом.'
        given={'mode':mode,'side':side}
    response={'kind':'compass_construction','given':given,'source':{name:list(map(str,p)) for name,p in points.items()},'paths':paths}
    return request,points,builder,response,final

def make(i,j,mode):
    request,points,builder,response,final=build(i,j,mode)
    coordinates=', '.join(name+'('+';'.join(map(str,p))+')' for name,p in points.items())
    return {'ru':request+' Исходные точки: '+coordinates+'. Разрешены только line, circle и intersection предыдущих объектов, до32 шагов. Координаты пересечений вводи точно, например sqrt(5). Все исходные длины положительны; для sin/cos MN<RS. Проверяется геометрический итог и происхождение каждого объекта, а не совпадение с примером алгоритма.',
            'en':request+' '+coordinates,'response':response,'answer':builder.answer(final),
            'hints':['Сначала выдели целевой луч и отрезки, длины которых разрешено переносить циркулем. Произвольной свободной точки в графе нет.',
                     'Для пропорции используй два луча и параллель через нужную отметку. Параллель можно построить четвёртой вершиной параллелограмма через два переноса радиуса.',
                     'При построении угла выбери гипотенузу и катеты из отношения. Острый угол требует положительного скалярного произведения; проверь сторону целевого луча.'],
            'solution':['Пример допустимого графа: '+ '; '.join(s['id']+'='+s['op']+'('+','.join(s['refs'])+')'+(' → ('+';'.join(s['point'])+')' if 'point' in s else '') for s in builder.steps),
                        'Итоговые ссылки: '+str(final)+'. Равные деления следуют из Фалеса и переноса одной длины; произведение пропорций — из параллельных на двух лучах; тригонометрический угол — из определений в построенном прямоугольном треугольнике. Все координаты дополнительно проверяются точными уравнениями кривых.']}

def divide_segment(i,j):return make(i,j,'divide_segment')
def proportional_length(i,j):return make(i,j,'proportional_length')
def angle_sine(i,j):return make(i,j,'angle_sine')
def angle_cosine(i,j):return make(i,j,'angle_cosine')
def angle_tangent(i,j):return make(i,j,'angle_tangent')
def angle_cotangent(i,j):return make(i,j,'angle_cotangent')

BODY=material('Построй пропорцию или угол своими операциями циркуля и линейки, затем проверь все искомые объекты.',
 ('Для деления AB на n частей на вспомогательном AU откладывают n одинаковых шагов. Через первую отметку проводят параллель линии от последней отметки к B. Фалес даёт первый отрезок AB/n; затем циркулем переносят его вдоль AB.',
  'Для длины a·m/r отложи a на одном луче, r и m на другом. Параллель через отметку m линии, соединяющей a и r, пересечёт первый луч на нужном расстоянии. Все величины строго положительны.',
  'Параллель через P к AB можно получить как прямую PW, где W=P+B−A — нужная ветвь двух окружностей с центрами P и B и радиусами AB и AP. Нулевая длина и совпавшие кривые не являются допустимой операцией.',
  'sinα=m/r: гипотенуза r, противолежащий катет m. cosα=m/r: гипотенуза r, прилежащий катет m. В обоих случаях0<m<r; второй катет sqrt(r²−m²).',
  'tgα=m/r: катеты r и m; ctgα=m/r: прилежащий m, противолежащий r. Точка нового луча выбирается в заданной полуплоскости с положительной проекцией на целевой луч, поэтому угол острый.',
  'Граф ограничен32 шагами, числовой язык — multiquadratic exactE. В банке деление n=2…7; большее n и несводимые вложенные корни этим редактором не заявлены.'),
 (('Раздели AB=12 на3 части.','Отложи на AU три одинаковых шага U,V,W.','Через U построй параллель WB; пересечение с AB — первая точка на расстоянии4 от A.','Перенеси AP циркулем ещё один раз; сдай обе внутренние точки4 и8.'),
  ('Построй sinα=3/5.','Гипотенуза5, противолежащий катет3.','Построй перпендикулярную высоту3 к целевому лучу и пересечение её параллели с окружностью радиуса5.','Положительная проекция4 выбирает острый угол. Дляcosα=3/5 поменяй катеты местами.'),
  ('Построй длину6·4/8.','На первом луче отметь6, на втором8 и4.','Через4 проведи параллель линии от8 к6.','Пересечение на первом луче даёт3; измерять линейкой нельзя.')),
 (('Сдаю только первую точку деления.','Нужны все n−1 точки в порядке от A к B.'),('Дляctg использую те же катеты, что дляtg.','ctg=прилежащий/противолежащий.'),('Пишу правильную координату без пересечения.','Каждая итоговая точка должна происходить из допустимых операций.')),
 (('Почему дляsin/cos нужен m<r?','Иначе острого угла с таким отношением нет.'),('Зачем проверять все точки деления?','Одна правильная точка не подтверждает полный набор равных частей.')))
TOPICS=[{'id':TOPIC_ID,'grade':8,'section':'Прикладные построения циркулем и линейкой','title':'Деление, пропорция и четыре тригонометрических угла','description':BODY['intro'],'formula':'','lesson':BODY,'order':485,'sat':'','satReady':False,'prerequisites':['g7-compass-authored-basic-constructions','g8-universal-thales-proportions']}]
FAMILIES={TOPIC_ID:(divide_segment,proportional_length,angle_sine,angle_cosine,angle_tangent,angle_cotangent)}
LEVELS_BY_TOPIC={TOPIC_ID:('hard',)*6}
GOAL_EVIDENCE=[{'subject':'geometry','code':code,'topic':TOPIC_ID,'status':'P' if code=='8.1.1.9' else 'F','evidence':evidence+('' if code=='8.1.1.9' else ' Независимо проверены все600графов блока; реальные браузерные сдачи четвёртого пропорционального и угла по синусу пройдены. Общий язык всех конструктивных чисел не является дополнительным ученическим действием этой цели.')} for code,evidence in (
 ('8.1.1.9','Все n−1 собственные точки деления при n=2…7 получаются реальными операциями циркуля/линейки; проверены граф происхождения, порядок и равные части. Этот явный граф ограничен32шагами; общая параметрическая программа для каждого целого n≥2 отдельно реализована в g8-universal-compass-division-program.'),
 ('8.1.1.10','Реальная конструкция длины a·m/r на заданном луче через два луча и свою параллель; радиусы переносятся только между предыдущими точками, неверная ветвь отвергается. Числовой язык ограничен exactE и не охватывает все конструктивные вложенные корни.'),
 ('8.1.3.5','Отдельные собственные циркульно-линейные построения sin,cos,tg,ctg по двум данным длинам, с острым углом/заданной полуплоскостью и точным графом пересечений. Все4отношения проверяются; общее поле всех конструктивных алгебраических координат не реализовано.'))]
