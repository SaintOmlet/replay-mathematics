"""Author-written universal coordinate certificates, not numerical examples."""
import json

from .curriculum_extensions import material

TOPIC_ID='g9-symbolic-vector-certificates';LEGACY_LESSONS={}
REASONS=[('real_commutativity','Коммутативность умножения действительных координат'),('real_distributivity','Распределительный закон для действительных координат'),('real_associativity','Сочетательный закон умножения действительных координат'),('sum_squares','Сумма квадратов неотрицательна; равна нулю только при двух нулях'),('nonzero_half_multiple','Ненулевые векторы связаны множителем 1/2'),('common_midpoint','Одна точка является серединой обеих диагоналей'),('nonnegative_lengths','Неотрицательные длины с равными квадратами равны'),('nonzero_dot_zero','Скалярное произведение двух ненулевых векторов равно нулю'),('same_point','Одна точка принадлежит всем трём медианам'),('numeric_trials','Несколько численных подстановок доказывают общий случай')]
CONCLUSIONS=[('parallel_half','Отрезки параллельны, первый вдвое короче'),('bisect','Диагонали делятся точкой пересечения пополам'),('equal_diagonals','Диагонали равны'),('perpendicular','Диагонали перпендикулярны'),('altitude','Медиана является высотой'),('right_angle','Угол при точке C прямой'),('medians_concurrent','Все три медианы пересекаются в одной точке'),('none','Геометрическое следствие не обосновано')]


def expr(key,label,kind='scalar',coordinates=False):return {'key':key,'label':label,'kind':'expression','valueType':kind,**({'coordinatesOnly':True} if coordinates else {})}
def choice(key,label,items):return {'key':key,'label':label,'kind':'choice','options':[{'value':v,'label':text} for v,text in items]}


def make(i,j,mode):
    a,b=i+1,j+1;A=f'{a}*u';B=f'{b}*v';fields=[];answers={}
    def add(key,label,value,kind='scalar',coordinates=False):
        fields.append(expr(key,label,kind,coordinates));answers[key]=value
    universal='Все координаты — произвольные действительные числа. Численные примеры не заменяют тождества. '
    standard='u=(p,q), v=(r,s), w=(t,z). '
    geometry=f'Треугольник или параллелограмм невырожден: u,v неколлинеарны. Из вершины A исходят векторы AB={A}, AC={B} (для параллелограмма вместо AC используй AD). '
    conclusions={'midline':'parallel_half','parallelogram':'bisect','rectangle':'equal_diagonals','rhombus':'perpendicular','isosceles':'altitude','thales':'right_angle','medians':'medians_concurrent'}
    reason={'commutative':'real_commutativity','distributive':'real_distributivity','homogeneity':'real_associativity','positive':'sum_squares','midline':'nonzero_half_multiple','parallelogram':'common_midpoint','rectangle':'nonnegative_lengths','rhombus':'nonzero_dot_zero','isosceles':'nonzero_dot_zero','thales':'nonzero_dot_zero','medians':'same_point'}[mode]
    if mode=='commutative':
        prompt=f'Докажи коммутативность ({A})·({B})=({B})·({A}). '
        add('left','Левая часть через p,q,r,s',f'{a*b}*p*r+{a*b}*q*s',coordinates=True)
        add('right','Правая часть через p,q,r,s',f'{a*b}*r*p+{a*b}*s*q',coordinates=True)
        add('difference','Разность частей как тождество','0',coordinates=True)
    elif mode=='distributive':
        prompt=f'Докажи распределительный закон ({A}+{B})·w={a}·(u·w)+{b}·(v·w). '
        add('left','Левая часть через произвольные координаты',f'{a}*p*t+{b}*r*t+{a}*q*z+{b}*s*z',coordinates=True)
        add('right','Правая часть через произвольные координаты',f'{a}*(p*t+q*z)+{b}*(r*t+s*z)',coordinates=True)
        add('difference','Разность частей как тождество','0',coordinates=True)
    elif mode=='homogeneity':
        standard='u=(p,q), v=(r,s); k — произвольное действительное число, включая 0 и отрицательные. '
        prompt=f'Докажи однородность (k·({A}))·({B})=k·(({A})·({B})). '
        add('left','Левая часть через координаты и k',f'{a*b}*k*p*r+{a*b}*k*q*s',coordinates=True)
        add('right','Правая часть через координаты и k',f'k*({a*b}*p*r+{a*b}*q*s)',coordinates=True)
        add('difference','Разность частей как тождество','0',coordinates=True)
    elif mode=='positive':
        prompt=f'Докажи неотрицательность ({A}+{B})·({A}+{B}) и укажи точное условие равенства нулю. '
        add('square','Скалярный квадрат через координаты',f'({a}*p+{b}*r)^2+({a}*q+{b}*s)^2',coordinates=True)
        fields.append(choice('zero','Когда сумма квадратов равна нулю?', [('both_coordinates_zero','Обе координаты вектора равны 0'),('either_coordinate_zero','Достаточно одной нулевой координаты'),('u_and_v_zero','Только если u=v=0'),('always_positive','Всегда строго положительна')]))
        answers['zero']='both_coordinates_zero'
    elif mode=='midline':
        prompt=geometry+'M,N — середины AB,AC. Докажи теорему о средней линии MN. Все радиус-векторы отсчитываются от A. '
        add('first','AM через u,v',f'{A}/2','vector');add('second','AN через u,v',f'{B}/2','vector')
        add('edge','MN = AN−AM',f'({B}-{A})/2','vector');add('base','BC = AC−AB',f'{B}-{A}','vector')
        add('difference','MN−BC/2 как тождество','0*u','vector')
    elif mode=='parallelogram':
        prompt=geometry+'ABCD — параллелограмм. Докажи, что диагонали делятся пополам. Начало радиус-векторов — A. '
        add('first','AC через u,v',f'{A}+{B}','vector');add('second','BD через u,v',f'{B}-{A}','vector')
        add('midpointFirst','Середина AC, радиус-вектор из A',f'({A}+{B})/2','vector')
        add('midpointSecond','Середина BD: AB+BD/2',f'{A}+({B}-{A})/2','vector');add('difference','Разность двух радиус-векторов середин','0*u','vector')
    elif mode=='rectangle':
        standard='u=(p,q), v=k·(−q,p), где p²+q²>0 и k≠0. Это произвольные ненулевые перпендикулярные векторы. '
        prompt=f'Стороны прямоугольника ABCD: AB={A}, AD={B}. Докажи равенство диагоналей. '
        add('orthogonality','dot(u,v) после подстановки координат','0')
        add('first','AC через u,v',f'{A}+{B}','vector');add('second','DB через u,v',f'{A}-{B}','vector')
        add('residual','dot(AC,AC)−dot(DB,DB) как тождество','0')
    elif mode in ('rhombus','isosceles','thales'):
        if mode=='rhombus':
            prompt=f'ABCD — невырожденный ромб с AB={A}, AD={B}. Поэтому dot({A},{A})−dot({B},{B})=0. Докажи перпендикулярность диагоналей. '
            first,second,witness=f'{A}+{B}',f'{A}-{B}','1';labels=('AC','DB')
        elif mode=='isosceles':
            prompt=f'ABC — невырожденный равнобедренный треугольник с AB={A}, AC={B}. Поэтому dot({A},{A})−dot({B},{B})=0. M — середина BC. Докажи AM⊥BC. '
            first,second,witness=f'({A}+{B})/2',f'{B}-{A}','-1/2';labels=('AM','BC')
        else:
            prompt=f'O — центр окружности, OA={A}, OB=−{A}, OC={B}; u,v неколлинеарны. A,B — концы диаметра, C на окружности. Поэтому dot({A},{A})−dot({B},{B})=0. Докажи, что угол ACB прямой. '
            first,second,witness=f'{A}-{B}',f'-{A}-{B}','-1';labels=('CA','CB')
        prompt+=' Все заданные векторы u,v неколлинеарны; это исключает нулевые стороны и диагонали. '
        add('first',labels[0]+' через u,v',first,'vector');add('second',labels[1]+' через u,v',second,'vector')
        add('residual','Скалярное произведение двух найденных векторов',f'dot({first},{second})')
        add('premise','Левая часть данного равенства квадратов длин',f'dot({A},{A})-dot({B},{B})')
        add('witness','Множитель: произведение векторов = множитель × левая часть предпосылки',witness)
    else:
        prompt=geometry+'M — середина BC, N — середина AC, L — середина AB. Докажи пересечение всех трёх медиан в точке G, которая делит каждую в отношении 2:1 от вершины. Начало — A. '
        add('midpointA','AM через u,v',f'({A}+{B})/2','vector');add('midpointB','AN через u,v',f'{B}/2','vector');add('midpointC','AL через u,v',f'{A}/2','vector')
        add('centroid','AG через u,v',f'({A}+{B})/3','vector')
        add('onA','Точка на 2/3 пути по AM, радиус-вектор из A',f'2/3*({A}+{B})/2','vector')
        add('onB','Точка на 2/3 пути из B в N: AB+2BN/3',f'{A}+2/3*({B}/2-{A})','vector')
        add('onC','Точка на 2/3 пути из C в L: AC+2CL/3',f'{B}+2/3*({A}/2-{B})','vector')
    fields.append(choice('reason','Общее обоснование последнего перехода',REASONS));answers['reason']=reason
    if mode in conclusions:
        fields.append(choice('conclusion','Геометрическое следствие',CONCLUSIONS));answers['conclusion']=conclusions[mode]
    fields.append(choice('scope','Для каких исходных данных доказан вывод?', [('all','Для всех данных, удовлетворяющих перечисленным предпосылкам'),('sample','Только для нескольких численных примеров')]))
    answers['scope']='all'
    response={'kind':'vector_proof','given':{'mode':mode,'a':a,'b':b},'fields':fields}
    premise_mode=mode in ('rhombus','isosceles','thales')
    return {'ru':standard+universal+prompt+' Заполни все шаги своим выражением. dot(u,v) означает скалярное произведение; обычное u*v запрещено. Деление только на ненулевые числовые константы. '+('В координатных полях не используй готовый dot() или названия векторов. ' if mode in ('commutative','distributive','homogeneity','positive') else '')+'Не выбирай правило, если его предпосылки не подтверждены.',
            'en':f'Universal vector proof: {mode} {a} {b}','response':response,'answer':json.dumps(answers,ensure_ascii=False),
            'hints':['Начни с определения: векторы складываются покоординатно, dot((p,q),(r,s))=pr+qs. Координаты остаются произвольными.',
                     'Сначала самостоятельно найди оба нужных вектора; только затем вычисли тождество или скалярное произведение.' if mode not in ('commutative','distributive','homogeneity','positive') else 'Раскрой обе стороны через произвольные действительные координаты и сравни коэффициенты.',
                     'Явно используй данное равенство норм: вырази остаток как его левую часть, умноженную на собственный множитель.' if premise_mode else 'Финальный вывод должен следовать для всех допустимых исходных векторов; одной картинки недостаточно.'],
            'solution':[f['label']+': '+answers[f['key']] for f in fields]+(['Предпосылка равна нулю. Проверенное полиномиальное тождество остаток = множитель × предпосылка даёт нулевой dot. Неколлинеарность исключает нулевые векторы, поэтому прямой угол обоснован.'] if premise_mode else ['Все равенства являются точными тождествами произвольных координат, а не результатом численной подстановки.']),}


def commutative(i,j):return make(i,j,'commutative')
def distributive(i,j):return make(i,j,'distributive')
def homogeneity(i,j):return make(i,j,'homogeneity')
def positive(i,j):return make(i,j,'positive')
def midline(i,j):return make(i,j,'midline')
def parallelogram(i,j):return make(i,j,'parallelogram')
def rectangle(i,j):return make(i,j,'rectangle')
def rhombus(i,j):return make(i,j,'rhombus')
def isosceles(i,j):return make(i,j,'isosceles')
def thales(i,j):return make(i,j,'thales')
def medians(i,j):return make(i,j,'medians')


BODY=material('Докажи общее свойство или геометрическую теорему собственными символическими шагами.',
 ('Вектор u=(p,q) имеет произвольные действительные координаты. u+v=(p+r,q+s), ku=(kp,kq), dot(u,v)=pr+qs. Тождество координат доказывает утверждение сразу для всех векторов, в отличие от конечного числа примеров.',
  'Коммутативность: pr+qs=rp+sq по законам действительных чисел. Распределительность: (p+r)t+(q+s)z=(pt+qz)+(rt+sz). Однородность: (kp)r+(kq)s=k(pr+qs). Эти выводы не предполагают заранее доказываемых свойств dot.',
  'Скалярный квадрат dot(u,u)=p²+q²≥0. Он равен нулю тогда и только тогда, когда p=q=0, то есть u — нулевой вектор. Для ненулевых u,v: dot(u,v)=|u||v|cosθ; поэтому dot=0 равносильно перпендикулярности. Если один вектор нулевой, заключать о прямом угле нельзя.',
  'Геометрические данные переводятся в векторы относительно выбранного начала. Середина отрезка с радиус-векторами a,b имеет вектор (a+b)/2. Разность b−a — вектор из первой точки во вторую. Не путай точку и направленный вектор стороны.',
  'Равенство длин переписывается как dot(a,a)−dot(b,b)=0. Чтобы законно использовать его в доказательстве, запиши найденное скалярное произведение как полиномиальный множитель этой предпосылки. Сам остаток обычно не является нулевым тождеством без предпосылки.',
  'Неколлинеарность исходных сторон гарантирует невырожденность треугольника/параллелограмма и ненулевые нужные стороны/диагонали. Для прямоугольника v=k(−q,p), u=(p,q), p²+q²>0,k≠0 задаёт все возможные пары ненулевых перпендикулярных сторон.',
  'Язык сертификата ограничен точными полиномами и константными делителями. Он проверяет перечисленные универсальные цепочки, но не произвольное свободное доказательство. Подменять общий вывод несколькими числами нельзя.'),
 (('Докажи распределительность dot(u+v,w).','Пусть u=(p,q),v=(r,s),w=(t,z). Левая часть равна (p+r)t+(q+s)z.',
   'После раскрытия: pt+rt+qz+sz=(pt+qz)+(rt+sz). Это правая часть dot(u,w)+dot(v,w).','Разность — нулевой многочлен; использован распределительный закон действительных чисел, а не доказываемое свойство dot.'),
  ('В ромбе AB=u,AD=v докажи перпендикулярность диагоналей.','AC=u+v, DB=u−v; dot(AC,DB)=dot(u,u)−dot(v,v).',
   'Дано |u|=|v|, поэтому предпосылка dot(u,u)−dot(v,v)=0. Множитель равен 1.','Ромб невырожден, диагонали ненулевые. Их dot=0, следовательно они перпендикулярны. Просто написать 0 без сведения к данной предпосылке недостаточно.'),
  ('В треугольнике AB=u, AC=v, M,N — середины сторон.','AM=u/2,AN=v/2, значит MN=(v−u)/2. BC=v−u.',
   'Тождество MN−BC/2=0 доказывает связь векторов с множителем 1/2.','Треугольник невырожден, BC≠0. Поэтому MN∥BC и |MN|=|BC|/2.'),
  ('Почему медианы пересекаются в отношении 2:1?','Возьми A=0,B=u,C=v. M=(u+v)/2,N=v/2,L=u/2; G=(u+v)/3.',
   'Точка на 2/3 пути из A к M: 2M/3=G. Из B к N: u+2(v/2−u)/3=G. Из C к L: v+2(u/2−v)/3=G.','Все три вычисления — тождества произвольных u,v. Неколлинеарность обеспечивает ненулевые медианы; отношения от вершин равны 2:1.')),
 (('Проверяю утверждение на u=(1,0),v=(0,1).','Это только пример, не доказательство для произвольных координат.'),('Считаю dot нулевым без данной предпосылки.','Предъяви точный множитель предпосылки равенства норм.'),('Из нулевого вектора вывожу прямой угол.','Для ортогональности направлений нужны два ненулевых вектора.'),('Сокращаю p/p.','Теряется случай p=0; переменные знаменатели в сертификате запрещены.')),
 (('Почему квадрат нормы неотрицателен?','Это сумма квадратов действительных координат.'),('Можно ли p=q=0?','Для общего свойства да; для ненулевой геометрической стороны это исключено условием.'),('Численная картинка доказывает теорему?','Нет: нужен общий символический вывод с допустимыми предпосылками.')))
TOPICS=[{'id':TOPIC_ID,'grade':9,'section':'Векторный метод доказательства','title':'Собственные векторные сертификаты общих теорем','description':BODY['intro'],'formula':'','lesson':BODY,'order':525,'sat':'','satReady':False,'prerequisites':['g9-dot-product']}]
FAMILIES={TOPIC_ID:(commutative,distributive,homogeneity,positive,midline,parallelogram,rectangle,rhombus,isosceles,thales,medians)}
LEVELS_BY_TOPIC={TOPIC_ID:('hard',)*11}
GOAL_EVIDENCE=[{'subject':'geometry','code':'9.1.3.4','topic':TOPIC_ID,'status':'F','evidence':'Свойства скалярного произведения самостоятельно обосновываются точными координатными тождествами: коммутативность, распределительность, однородность, неотрицательность и нулевой случай. Теория связывает dot с длинами и углом; прежние вычисления сохранены.'},
 {'subject':'geometry','code':'9.1.4.7','topic':TOPIC_ID,'status':'P','evidence':'Самостоятельные общие векторные цепочки доказывают среднюю линию, свойства диагоналей параллелограмма/прямоугольника/ромба, высоту равнобедренного треугольника, теорему Фалеса и пересечение медиан. Свободные задачи с произвольными дополнительными построениями вне ограниченного языка остаются открытыми.'}]
