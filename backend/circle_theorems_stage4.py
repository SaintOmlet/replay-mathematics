"""Bounded universal circle certificates, independent of numerical diagrams.

All algebraic steps are exact polynomial identities. Geometric transitions
are explicitly named: equal radii/triangle sum, arc additivity, the monic-root
factor theorem, cotangent on (0,pi), or the support-line/Cauchy criterion.
Neither the inscribed-angle theorem nor the power formula is an axiom of its
own proof. A separate application validates every one of four actual contacts.
"""
import json
from fractions import Fraction as Q

from .curriculum_extensions import material
from .expressions import Expression,polynomial_syntax,add,multiply
from .grading import AnswerError,parse_number

TOPIC_ID='g9-universal-circle-theorems';LEGACY_LESSONS={}
MODES=('angle_diameter','angle_inside','angle_outside_a','angle_outside_c','chords','secants','cyclic_necessary','cyclic_sufficient','tangent_necessary','tangent_sufficient','contacts')


def fail(message='Не удалось проверить общий сертификат окружности.'):
    raise AnswerError(message)


def expr(key,label,names):return {'key':key,'label':label,'kind':'expression','variables':list(names)}
def choose(key,label,items):return {'key':key,'label':label,'kind':'choice','options':[{'value':v,'label':t} for v,t in items]}


def fields(mode):
    out=[]
    def e(key,label,names):out.append(expr(key,label,names))
    if mode.startswith('angle'):
        names=('u','v','w','z','x','y')
        e('triangleA','Левая часть суммы углов равнобедренного AOB =0',names)
        e('supplementA','Левая часть смежной суммы у O для дуги AD =0',names)
        if mode!='angle_diameter':
            e('triangleC','Левая часть суммы углов равнобедренного COB =0',names)
            e('supplementC','Левая часть смежной суммы у O для дуги DC =0',names)
        e('triangleWeight','Множитель суммы углов треугольника для исключения центрального угла',names)
        e('supplementWeight','Множитель смежной суммы',names)
        e('inscribed','Мера исходного вписанного угла через u,v',names)
        e('arc','Мера нужной дуги через центральные части x,y',names)
        e('secondSign','Знак второй центральной части: +1/−1 (для диаметра0)',names)
        e('conclusion','Левая часть равенства «дуга −2·вписанный угол=0»',names)
        out.append(choose('selectedArc','Какую дугу перехватывает угол?', [('no_B','Дугу AC, не содержащую вершину B; в диаметральном случае дугу AD без B'),('contains_B','Дугу, проходящую через B'),('minor_always','Всегда меньшую дугу независимо от B')] ))
        out.append(choose('basis','Основание первых переходов',[('radii_triangle_linear','Равные радиусы дают равные углы при основании; сумма треугольника180°; OB и OD — противоположные лучи'),('inscribed_target','Сразу применить доказываемый вписанный угол')] ))
    elif mode in ('chords','secants'):
        for key,label in [('circle','Квадратичная левая часть уравнения окружности на прямой'),('normalized','Приведённый квадратный многочлен после нормировки направления'),('unitWitness','Множитель (c²+s²−1) в тождестве circle−normalized')]:e(key,label,('d','r','c','s','k'))
        e('factor','Монический многочлен с двумя корнями a,b в факторизованной или раскрытой форме',('a','b','k'))
        for key,label in [('firstProduct','Баланс свободных коэффициентов для корней a,b: левая часть =0'),('secondProduct','Тот же баланс для второй секущей с корнями e,f'),('firstWeight','Множитель первого баланса'),('secondWeight','Множитель второго баланса'),('signedConclusion','Их результирующее равенство: левая часть =0'),('lengthProduct1','Произведение ПОЛОЖИТЕЛЬНЫХ длин первой пары отрезков'),('lengthProduct2','Произведение ПОЛОЖИТЕЛЬНЫХ длин второй пары отрезков'),('lengthConclusion','Левая часть равенства произведений положительных длин')]:e(key,label,('a','b','e','f','d','r'))
        out.append(choose('factorReason','Почему допустимо сравнить свободные коэффициенты?', [('monic_two_roots','Монический квадратный многочлен имеет два различных действительных корня пересечения; теорема о корнях даёт (k−a)(k−b), а равные многочлены имеют равные коэффициенты'),('power_target','Предположить доказываемую степень точки')] ))
        out.append(choose('order','Порядок и знаки корней',[('inside','a<0<b и e<0<f: P внутри обеих хорд'),('outside','0<a<b и0<e<f: P вне круга, оба направления обращены к нему')] ))
        out.append(choose('full','Какие отрезки участвуют в произведении?', [('inside_parts','PA·PB и PC·PD — обе внутренние части пересекающихся хорд'),('outside_full','PA·PB и PC·PD: PA,PC внешние части; PB,PD ПОЛНЫЕ расстояния от P до дальних пересечений'),('chord_only','Брать внешний отрезок и только внутреннюю длину хорды')] ))
    elif mode=='cyclic_necessary':
        names=('u','v','w','z','x','y')
        for key,label in [('angleA','Равенство удвоенного угла A и его дуги: левая часть =0'),('angleC','Равенство удвоенного угла C и его дуги: левая часть =0'),('arcs','Баланс полного оборота: левая часть =0'),('weightA','Множитель angleA'),('weightC','Множитель angleC'),('weightArcs','Множитель arcs'),('conclusion','Левая часть равенства суммы противоположных углов180°')]:e(key,label,names)
        out.append(choose('arcRule','Как выбраны дуги?', [('complementary','Для A берётся BCD, для C — DAB: обе не содержат своих вершин и вместе дают полный оборот'),('same_arc','Оба противоположных угла опираются на одну и ту же дугу')] ))
    elif mode=='cyclic_sufficient':
        names=('a','u','v','x','y')
        for key,label in [('dotB','Скалярное произведение BA·BC'),('crossB','Положительный модуль векторного произведения BA,BC'),('dotD','Скалярное произведение DA·DC'),('crossD','Положительный модуль векторного произведения DA,DC'),('circleNumerator','Числитель коэффициента f окружности X²+Y²−paX+fY=0'),('circleDenominator','Положительный знаменатель f'),('angleBalance','Баланс из cotB=−cotD после освобождения от положительных знаменателей'),('circleBalance','Числитель левой части уравнения окружности в D'),('witness','Множитель в тождестве circleBalance=witness·angleBalance'),('radiusNumerator','Числитель квадрата радиуса при знаменателе4v²'),('radiusDenominator','Положительный знаменатель квадрата радиуса')]:e(key,label,names)
        out.append(choose('angleReason','Почему из суммы угловπ следует использованный баланс?', [('cot_interior','Оба внутренних угла лежат в(0,π); cot(π−B)=−cotB, его выражение равно dot/|cross|'),('inscribed_converse','Сослаться на сам доказываемый признак вписанного четырёхугольника')] ))
        out.append(choose('side','Зачем задан строгий выпуклый порядок A,B,C,D?', [('opposite','B и D по разные стороны диагонали AC, v>0,y>0; это внутренние противоположные углы'),('irrelevant','Расположение точек и стороны диагонали не важны')] ))
    elif mode=='tangent_necessary':
        for key,label in [('firstSquare','Квадрат первой касательной длины из одной вершины'),('secondSquare','Квадрат второй касательной длины из той же вершины')]:e(key,label,('d','r'))
        for key,label in [('difference','Разность квадратов двух положительных касательных длин t,u'),('witness','Положительный множитель в difference=witness·(t−u)')]:e(key,label,('t','u'))
        for key,label in [('AB','Сторона AB через касательные x,y'),('BC','Сторона BC через y,z'),('CD','Сторона CD через z,w'),('DA','Сторона DA через w,x'),('conclusion','Левая часть равенства AB+CD−BC−DA=0')]:e(key,label,('x','y','z','w'))
        out.append(choose('equalTangents','Обоснование равенства касательных',[('right_positive','Оба радиуса перпендикулярны касательным; Пифагор даёт одинаковые квадраты, t+u>0 позволяет сократить разность'),('equal_picture','На рисунке отрезки выглядят равными')] ))
        out.append(choose('contacts','Сколько касаний требуется в предпосылке?', [('all_four','Все четыре СТОРОНЫ AB,BC,CD,DA, контакты строго на отрезках'),('three','Достаточно трёх сторон'),('extensions','Достаточно продолжений сторон')] ))
    elif mode=='tangent_sufficient':
        names=('a','b','c','x','y','r')
        for key,label in [('footX','x координата H на произвольной стороне с внешней единичной нормалью(a,b)'),('footY','y координата H'),('unit','Левая часть условия единичной нормали =0'),('distance','Левая часть равенства внутреннего расстояния от O до стороны r'),('incidence','a·Hx+b·Hy−c через исходные буквы'),('unitWeight','Множитель unit для получения incidence'),('distanceWeight','Множитель distance для получения incidence'),('radiusDifference','OH²−r² через исходные буквы'),('radiusWeight','Множитель unit для получения radiusDifference'),('perpendicular','Скалярное произведение OH·(−b,a)')]:e(key,label,names)
        out.append(choose('allSides','Как переносится общий локальный вывод на четырёхугольник?', [('all_four','Одна и та же точка O и r>0 удовлетворяют условиям КАЖДОЙ из четырёх сторон; недостаточно трёх или разных центров'),('three','Достаточно любых трёх сторон'),('different_centers','У каждой стороны может быть свой центр')] ))
        out.append(choose('sufficiency','Почему это именно вписанная окружность?', [('convex_support','Коши для единичной нормали помещает весь диск в каждый внутренний полуплан; строго выпуклый ограниченный четырёхугольник есть их пересечение, поэтому H лежат на четырёх сторонах, а не только продолжениях'),('pitot_only','Достаточно совпадения нарисованных длин без проверки центра и сторон')] ))
        out.append(choose('necessity','Обратная импликация для этой формулировки критерия',[('radii_normals','У вписанной окружности один внутренний центр и один положительный радиус; радиус к каждому из четырёх контактов перпендикулярен стороне и равен расстоянию до её прямой'),('none','Обратная импликация не нужна')] ))
    else:
        for key,label in [('ox','x центра O'),('oy','y центра O'),('radius','Положительный радиус')]+[(axis+side,axis+' контакта на стороне '+side) for side in ('AB','BC','CD','DA') for axis in ('x','y')]:out.append({'key':key,'kind':'number','label':label})
        out.append(choose('contacts','Что должно быть проверено?', [('all_four_segments','Один диск внутри четырёхугольника; каждый из4 радиусов перпендикулярен своей стороне; все4 точки строго на соответствующих отрезках'),('three','Хватит трёх контактов'),('extensions','Касания продолжений достаточны')] ))
    return out


def source(response):
    if not isinstance(response,dict) or response.get('kind')!='circle_theorem':fail('Неизвестный формат теорем окружности.')
    g=response.get('given')
    if not isinstance(g,dict) or set(g)!={'mode','p','q'} or g.get('mode') not in MODES or any(type(g[k]) is not int or not 1<=g[k]<=10 for k in ('p','q')) or response.get('fields')!=fields(g['mode']):fail('Неверные параметры общего сертификата.')
    return g['mode'],g['p'],g['q']


def polynomial(raw,names):
    value=Expression(raw,names)
    if not polynomial_syntax(value):fail('Нужны многочлены без переменных знаменателей или скрытых исключений.')
    numerator,denominator=value.value;zero=(0,)*len(names)
    if set(denominator)!={zero}:fail('Знаменатель может быть только ненулевой числовой константой.')
    out={p:c/denominator[zero] for p,c in numerator.items() if c}
    if len(out)>96 or any(sum(p)>4 or max(v.numerator.bit_length(),v.denominator.bit_length())>192 for p,v in out.items()):fail('Сертификат ограничен степенью4,96 слагаемыми и короткими точными коэффициентами.')
    return out


def rational(raw):
    value=parse_number(raw)
    if value is None or abs(value)>10000 or max(value.numerator.bit_length(),value.denominator.bit_length())>64:fail('В числовом поле нужно точное рациональное число до10000.')
    return value


def parse(raw,response):
    mode,_,_=source(response)
    if not isinstance(raw,str) or not raw.strip() or len(raw)>8192:fail('Заполни все части общего сертификата, вместе до8192 знаков.')
    def unique(pairs):
        out={}
        for key,value in pairs:
            if key in out:fail('Повторяющиеся поля доказательства запрещены.')
            out[key]=value
        return out
    try:text=json.loads(raw,object_pairs_hook=unique)
    except (ValueError,RecursionError):fail('Не удалось прочитать сертификат.')
    schema=fields(mode)
    if not isinstance(text,dict) or set(text)!={f['key'] for f in schema} or any(not isinstance(v,str) or not v.strip() or len(v)>160 for v in text.values()):fail('Нужны все поля без лишних; каждое — непустая строка до160 знаков.')
    actual={}
    for f in schema:
        key=f['key'];value=text[key]
        if f['kind']=='choice':
            if value not in {o['value'] for o in f['options']}:fail('Выбери предусмотренное геометрическое основание.')
            actual[key]=value
        elif f['kind']=='number':actual[key]=rational(value)
        else:actual[key]=polynomial(value,f['variables'])
    return text,actual


def contact_geometry(p,q):
    h,k,R=Q(p-5),Q(q-5),Q(p+1);u=Q(q,12);c,s=(1-u*u)/(1+u*u),2*u/(1+u*u)
    normals=[(Q(1),Q(0)),(Q(0),Q(1)),(Q(-1),Q(0)),(c,-s)];lines=[(a,b,a*h+b*k+R) for a,b in normals]
    vertices=[]
    for i in range(4):
        a,b,f=lines[i-1];c,d,g=lines[i];det=a*d-b*c;vertices.append(((f*d-b*g)/det,(a*g-f*c)/det))
    feet=[(h+R*a,k+R*b) for a,b in normals]
    return (h,k),R,lines,vertices,feet


def formulas(mode,p,q):
    if mode.startswith('angle'):
        alpha=f'{p}*u+{q}*v' if mode=='angle_diameter' else f'{p}*u';beta=f'{q}*v'
        answer={'triangleA':f'2*({alpha})+w-180','supplementA':'w+x-180','triangleWeight':'-1','supplementWeight':'1','selectedArc':'no_B','basis':'radii_triangle_linear'}
        if mode=='angle_diameter':return dict(answer,inscribed=alpha,arc='x',secondSign='0',conclusion=f'x-2*({alpha})')
        answer.update(triangleC=f'2*({beta})+z-180',supplementC='z+y-180')
        sign=-1 if mode=='angle_outside_a' else 1
        if mode=='angle_inside':inscribed=f'{alpha}+{beta}';arc='x+y';conclusion=f'x+y-2*({alpha}+{beta})'
        elif mode=='angle_outside_a':inscribed=f'{alpha}-{beta}';arc='x-y';conclusion=f'x-y-2*({alpha}-{beta})'
        else:inscribed=f'{beta}-{alpha}';arc='y-x';conclusion=f'y-x-2*({beta}-{alpha})'
        return dict(answer,inscribed=inscribed,arc=arc,secondSign=str(sign),conclusion=conclusion)
    if mode in ('chords','secants'):
        K=f'{p*p}*d^2-{q*q}*r^2';inside=mode=='chords'
        return {'circle':f'({p}*d+c*k)^2+(s*k)^2-({q}*r)^2','normalized':f'k^2+{2*p}*d*c*k+({K})','unitWitness':'k^2','factor':'(k-a)*(k-b)','firstProduct':f'a*b-({K})','secondProduct':f'e*f-({K})','firstWeight':'1','secondWeight':'-1','signedConclusion':'a*b-e*f','lengthProduct1':'-a*b' if inside else 'a*b','lengthProduct2':'-e*f' if inside else 'e*f','lengthConclusion':'-a*b+e*f' if inside else 'a*b-e*f','factorReason':'monic_two_roots','order':'inside' if inside else 'outside','full':'inside_parts' if inside else 'outside_full'}
    if mode=='cyclic_necessary':return {'angleA':f'2*x-({q}*v+w)','angleC':f'2*y-(z+{p}*u)','arcs':f'{p}*u+{q}*v+w+z-360','weightA':'1/2','weightC':'1/2','weightArcs':'1/2','conclusion':'x+y-180','arcRule':'complementary'}
    if mode=='cyclic_sufficient':
        dotB=f'{q*q}*u^2-{p*q}*a*u+v^2';dotD=f'x^2-{p}*a*x+y^2';f=f'{p*q}*a*u-{q*q}*u^2-v^2'
        return {'dotB':dotB,'crossB':f'{p}*a*v','dotD':dotD,'crossD':f'{p}*a*y','circleNumerator':f,'circleDenominator':'v','angleBalance':f'y*({dotB})+v*({dotD})','circleBalance':f'v*({dotD})-y*({f})','witness':'1','radiusNumerator':f'({p}*a*v)^2+({f})^2','radiusDenominator':'4*v^2','angleReason':'cot_interior','side':'opposite'}
    if mode=='tangent_necessary':return {'firstSquare':f'{p*p}*d^2-{q*q}*r^2','secondSquare':f'{p*p}*d^2-{q*q}*r^2','difference':'t^2-u^2','witness':'t+u','AB':'x+y','BC':'y+z','CD':'z+w','DA':'w+x','conclusion':'0','equalTangents':'right_positive','contacts':'all_four'}
    if mode=='tangent_sufficient':return {'footX':f'{p}*x+r*a','footY':f'{q}*y+r*b','unit':'a^2+b^2-1','distance':f'c-{p}*a*x-{q}*b*y-r','incidence':f'a*({p}*x+r*a)+b*({q}*y+r*b)-c','unitWeight':'r','distanceWeight':'-1','radiusDifference':'r^2*(a^2+b^2)-r^2','radiusWeight':'r^2','perpendicular':'r*a*(-b)+r*b*a','allSides':'all_four','sufficiency':'convex_support','necessity':'radii_normals'}
    center,radius,_,_,feet=contact_geometry(p,q)
    return dict(ox=str(center[0]),oy=str(center[1]),radius=str(radius),**{axis+side:str(point[k]) for side,point in zip(('AB','BC','CD','DA'),feet) for k,axis in enumerate(('x','y'))},contacts='all_four_segments')


def matches(raw,response,target=None):
    if raw is None:return False
    mode,p,q=source(response);_,actual=parse(raw,response)
    if mode=='contacts':
        _,_,lines,vertices,_=contact_geometry(p,q);O=(actual['ox'],actual['oy']);R=actual['radius']
        if R<=0 or actual['contacts']!='all_four_segments':return False
        for i,(a,b,c) in enumerate(lines):
            side=('AB','BC','CD','DA')[i];H=(actual['x'+side],actual['y'+side]);A,B=vertices[i],vertices[(i+1)%4]
            if c-a*O[0]-b*O[1]!=R or a*H[0]+b*H[1]!=c:return False
            if (H[0]-O[0],H[1]-O[1])!=(R*a,R*b):return False
            if sum((H[k]-O[k])**2 for k in range(2))!=R*R:return False
            if (H[0]-A[0])*(B[1]-A[1])!=(H[1]-A[1])*(B[0]-A[0]):return False
            t=(H[0]-A[0])/(B[0]-A[0]) if B[0]!=A[0] else (H[1]-A[1])/(B[1]-A[1])
            if not 0<t<1:return False
        return True
    expected=formulas(mode,p,q)
    for f in fields(mode):
        key=f['key'];wanted=polynomial(expected[key],f['variables']) if f['kind']=='expression' else expected[key]
        if actual[key]!=wanted:return False
    # In addition to source-derived terms, verify the actual authored links.
    if mode.startswith('angle'):
        first=add(multiply(actual['triangleWeight'],actual['triangleA']),multiply(actual['supplementWeight'],actual['supplementA']))
        if mode=='angle_diameter':return first==actual['conclusion']
        second=add(multiply(actual['triangleWeight'],actual['triangleC']),multiply(actual['supplementWeight'],actual['supplementC']))
        return add(first,second) == actual['conclusion'] if mode=='angle_inside' else add(first,{p:-v for p,v in second.items()})==actual['conclusion'] if mode=='angle_outside_a' else add(second,{p:-v for p,v in first.items()})==actual['conclusion']
    if mode in ('chords','secants'):
        names=('d','r','c','s','k');unit=polynomial('c^2+s^2-1',names)
        normalized=add(actual['circle'],{p:-v for p,v in actual['normalized'].items()})==multiply(actual['unitWitness'],unit)
        eliminated=add(multiply(actual['firstWeight'],actual['firstProduct']),multiply(actual['secondWeight'],actual['secondProduct']))
        lengths=add(actual['lengthProduct1'],{p:-v for p,v in actual['lengthProduct2'].items()})
        return normalized and eliminated==actual['signedConclusion'] and lengths==actual['lengthConclusion']
    if mode=='cyclic_necessary':return add(add(multiply(actual['weightA'],actual['angleA']),multiply(actual['weightC'],actual['angleC'])),multiply(actual['weightArcs'],actual['arcs']))==actual['conclusion']
    if mode=='cyclic_sufficient':return actual['circleBalance']==multiply(actual['witness'],actual['angleBalance'])
    if mode=='tangent_necessary':return multiply(actual['witness'],polynomial('t-u',('t','u')))==actual['difference'] and not add(add(actual['AB'],actual['CD']),{p:-v for p,v in add(actual['BC'],actual['DA']).items()})
    return add(multiply(actual['unitWeight'],actual['unit']),multiply(actual['distanceWeight'],actual['distance']))==actual['incidence'] and multiply(actual['radiusWeight'],actual['unit'])==actual['radiusDifference'] and not actual['perpendicular']


def describe(raw,response):
    try:
        text,_=parse(raw,response)
        return '; '.join(f['label']+': '+(next(o['label'] for o in f['options'] if o['value']==text[f['key']]) if f['kind']=='choice' else text[f['key']]) for f in response['fields'])
    except (AnswerError,KeyError,ValueError,TypeError):return '—'


def task(i,j,mode):
    p,q=i+1,j+1;diagram=None
    if mode.startswith('angle'):
        if mode=='angle_diameter':context=f'Окружность с центром O, B и D — концы диаметра; A отлична от них. Угол ABD=α={p}u+{q}v, 0<α<90°. C совпадает с D только в этом диаметральном случае. '
        else:
            context=f'B и D диаметрально противоположны. α=∠ABD={p}u, β=∠CBD={q}v; 0<α,β<90°. '
            context+= 'Строгий круговой порядок B,A,D,C: луч BD внутри угла ABC; выбранная дуга AC проходит через D, но не B. ' if mode=='angle_inside' else 'Строгий круговой порядок B,A,C,D и α>β: луч BD вне угла ABC. ' if mode=='angle_outside_a' else 'Строгий круговой порядок B,C,A,D и β>α: луч BD вне угла ABC. '
        context+='w=∠AOB, x — центральная мера дуги AD без B; для второго конца z=∠COB, y — центральная мера дуги DC без B. Все меры в градусах. Выведи теорему ВПЕРВЫЕ: разрешены равные радиусы, сумма треугольника и смежные углы, но не сама теорема о вписанном угле. Сам запиши исходные равенства, их исключающие множители, меру вписанного угла и нужной дуги. Для inside дуга может быть больше180°. '
        if mode=='angle_diameter':angles={'B':0,'D':180,'A':70+i+j}
        elif mode=='angle_inside':angles={'B':0,'D':180,'A':45+i+j,'C':240+i+j}
        elif mode=='angle_outside_a':angles={'B':0,'D':180,'A':35+i,'C':110+j}
        else:angles={'B':0,'D':180,'C':35+i,'A':110+j}
        diagram={'type':'circle','angles':angles}
    elif mode in ('chords','secants'):
        inside=mode=='chords'
        context=f'После движения осей O=(0;0), R={q}r>0, P=({p}d;0), d≥0. Первая ориентированная прямая X(k)=({p}d+ck;sk), c²+s²=1, имеет два различных пересечения с окружностью при k=a,b. Вторая произвольная квалифицированная секущая имеет корни e,f. '
        context+=f'P строго внутри: {p}d<{q}r; a<0<b,e<0<f, порядки A–P–B и C–P–D. ' if inside else f'P строго вне: {p}d>{q}r. Оба направления обращены к кругу, c<0 и {p*p}d²s²<{q*q}r²; 0<a<b,0<e<f, порядки P–A–B и P–C–D. '
        context+='Все d,r,c,s,a,b,e,f формальны при этих предпосылках. Не используй теорему о произведениях как посылку. Подставь параметрическую прямую в уравнение круга, нормируй ведущий коэффициент тождеством с c²+s²−1. Сам запиши монический многочлен с корнями a,b и баланс свободных коэффициентов для ОБЕИХ прямых, исключи общую константу. Затем перейди от знаковых параметров к положительным длинам. Внешняя часть и только длина хорды не заменяют полную секущую. '
    elif mode=='cyclic_necessary':
        context=f'Произвольные A,B,C,D идут строго по окружности в этом порядке. Последовательные положительные дуги AB={p}u,BC={q}v,CD=w,DA=z в градусах; вместе360°. x=∠DAB,y=∠BCD. Теорема о вписанном угле уже доказана отдельно. Сам запиши два равенства углов и их дуг, баланс полного оборота и линейную комбинацию, выводящую сумму ПРОТИВОПОЛОЖНЫХ углов. Не подменяй их соседними. '
    elif mode=='cyclic_sufficient':
        context=f'Дан произвольный строго выпуклый четырёхугольник в порядке A,B,C,D с ∠ABC+∠ADC=180°. После движения и выбора масштаба A=(0;0),C=({p}a;0),B=({q}u;v),D=(x;−y), a,v,y>0; u,x произвольны при выпуклости. Докажи, что D лежит на окружности ABC, не ссылаясь на доказываемый признак. Используй cot∠ABC=BA·BC/|BA×BC| и аналогично для D. Окружность через A,C имеет X²+Y²−{p}aX+fY=0; условие B определяет f. Сам вычисли dot/cross, f как числитель/знаменатель, баланс из суммы углов и числитель уравнения окружности в D. Покажи тождество этих балансов и положительный квадрат радиуса. '
    elif mode=='tangent_necessary':
        context=f'Строго выпуклый ABCD описан вокруг одной окружности, касающейся ВСЕХ четырёх сторон строго на отрезках. Для произвольной вершины OV={p}d, R={q}r, {p}d>{q}r>0; две положительные касательные длины t,u. Сначала докажи их равенство через прямоугольные треугольники/Пифагора и факторизацию t²−u². После этого положительные касательные части у вершин A,B,C,D обозначены x,y,z,w. Сам запиши четыре суммы сторон и выведи равенство сумм противоположных сторон. Это необходимость; отдельная серия доказывает критерий через общий внутренний центр и все четыре опорные прямые. '
    elif mode=='tangent_sufficient':
        context=f'Критерий для произвольного строго выпуклого ограниченного четырёхугольника: одна и та же точка O=({p}x;{q}y) строго внутри и один r>0 имеют внутреннее расстояние r до КАЖДОЙ из4 опорных прямых. Рассмотри произвольную сторону i; её внешняя единичная нормаль (a,b), прямая aX+bY=c, a²+b²=1, c−{p}ax−{q}by=r. Все6 букв формальны. Выведи её контакт H, тождество принадлежности прямой и OH²=r² через исходные два равенства, перпендикулярность. Затем обоснуй Коши, что весь диск лежит в каждом полуплане и H принадлежат сторонам, не их продолжениям. Общий локальный вывод должен быть применён к4сторонам с одним центром и радиусом. Докажи также необходимость ЭТОГО критерия из определения вписанной окружности. '
    else:
        center,R,lines,vertices,feet=contact_geometry(p,q)
        context='На новом чертеже строго выпуклый ABCD имеет вершины '+', '.join(name+'('+str(point[0])+';'+str(point[1])+')' for name,point in zip('ABCD',vertices))+'. Сам найди центр, радиус и ВСЕ4 контакта вписанной окружности. Проверяются внутреннее положение одного центра, одинаковое положительное расстояние до четырёх прямых, перпендикулярность каждого радиуса и принадлежность каждого контакта СТРОГО своей стороне. Касание лишь трёх сторон или продолжений не принимается. '
        diagram={'type':'polygon','vertices':[[str(v) for v in point] for point in vertices]}
    response={'kind':'circle_theorem','given':{'mode':mode,'p':p,'q':q},'fields':fields(mode)}
    if diagram:response['diagram']=diagram
    prompt=context+'В полях равенств вводи только левую часть, справа0. Умножение через*, степень через^, числовые дроби точны. Переменные знаменатели и их неположительные степени запрещены. Буквы каждого поля перечислены рядом с ним. Схематический числовой рисунок не является доказательством общего утверждения; проверяется этот ограниченный универсальный сертификат, а не свободный текст.'
    answer=formulas(mode,p,q)
    return {'ru':prompt,'en':prompt,'response':response,'answer':json.dumps(answer,separators=(',',':')),'hints':['Не используй доказываемую теорему как посылку. Геометрические строгие предпосылки и выбранная дуга сохраняются на каждом шаге.','Для вписанного угла проведи диаметр из вершины; при внешнем центре вычитаются две доказанные центральные части, при внутреннем складываются.','Параметры внутренних хорд имеют разные знаки. У внешней секущей дальний параметр — полная длина от P, а не только хорда.','Описанный четырёхугольник требует одного круга и всех4 сторон; проверки продолжений или трёх сторон недостаточно.'],
            'solution':['Вписанный угол: равные радиусы дают2α+w=180°, смежность w+x=180°; вычитание даёт x=2α. Для второго конца аналогично. Диаметр внутри угла даёт сумму частей, снаружи — нужную положительную разность; перехватывается дуга без вершины.','На единично направленной прямой уравнение окружности имеет вид k²+2(P−O)·u·k+|P−O|²−R²=0. По двум действительным корням свободный коэффициент равен их знаковому произведению. Он один и тот же для обеих секущих; переход к длинам сохраняет нужные знаки и полные отрезки.','Для вписанного четырёхугольника противоположные углы опираются на дополнительные дуги. Для обратного критерия dot/|cross| и cot(π−β)=−cotβ дают точно тот же полиномиальный остаток, что подстановка четвёртой точки в окружность первых трёх; радиус положителен.','У касательных из одной вершины квадраты длин равны OV²−R², а положительность позволяет сократить t+u. Суммы четырёх сторон из касательных частей дают равенство противоположных сумм. Для критерия общего центра радиусы к всем4 опорам дают необходимые расстояния; обратно, единичные нормали и Коши помещают один диск во все4 полуплана, контакты лежат на их граничных отрезках.','Полный ограниченный сертификат: '+json.dumps(answer,ensure_ascii=False)+'. Числовые пробы общего доказательства не заменяют.']}


def angle_diameter(i,j):return task(i,j,'angle_diameter')
def angle_inside(i,j):return task(i,j,'angle_inside')
def angle_outside_a(i,j):return task(i,j,'angle_outside_a')
def angle_outside_c(i,j):return task(i,j,'angle_outside_c')
def chords(i,j):return task(i,j,'chords')
def secants(i,j):return task(i,j,'secants')
def cyclic_necessary(i,j):return task(i,j,'cyclic_necessary')
def cyclic_sufficient(i,j):return task(i,j,'cyclic_sufficient')
def tangent_necessary(i,j):return task(i,j,'tangent_necessary')
def tangent_sufficient(i,j):return task(i,j,'tangent_sufficient')
def contacts(i,j):return task(i,j,'contacts')


BODY=material('Докажи свойства окружности общими выражениями, сохраняя дуги, порядок пересечений и все четыре касания.',
 ('Вписанный угол перехватывает дугу между концами его сторон, НЕ содержащую вершину. Она может быть рефлексной. Диаметр из вершины делит доказательство на центр на стороне, внутри угла или снаружи; во внешнем случае нужны обе возможные положительные разности.',
  'Для диаметра BD и α=∠ABD равные OA,OB дают сумму2α+∠AOB=180°. Смежный центральный угол дуги AD равен180°−∠AOB=2α. Два таких вывода складываются или вычитаются по строгому круговому порядку — сама теорема о вписанном угле не используется как посылка.',
  'Произвольная секущая P+k·u с|u|=1 пересекает окружность в корнях монического квадрата k²+2(P−O)·u·k+|P−O|²−R². Теорема о двух корнях и сравнение коэффициентов дают произведение знаковых параметров. Внутри круга корни разных знаков, поэтому произведение положительных частей равноR²−OP². Снаружи оба корня положительны при направлении к кругу; дальний параметр — ПОЛНАЯ секущая.',
  'У вписанного выпуклого четырёхугольника противоположные углы дают180°, поскольку дуги вместе составляют360°. Обратно, сумма противоположных внутренних углов180° даёт cotβ=−cotδ. После движения осей dot/|cross| превращает это в уравнение окружности через остальные три точки. Выпуклость и сторона диагонали исключают подмену внутренних углов.',
  'Описанный четырёхугольник имеет один внутренний круг, касающийся всех4 сторон. Радиусы к контактам перпендикулярны сторонам. Из вершины квадраты двух касательных длин равныd²−R²; положительность даёт равенство длин. Поэтому AB+CD=BC+DA.',
  'Полный критерий общего центра: точка строго внутри выпуклого ограниченного четырёхугольника равноудалена от всех4 опорных прямых на одноr>0. При внешней единичной нормалиn и уравненииn·X=c контактH=O+rn, аc−n·O=r. Из Коши n·(X−O)≤r весь диск лежит в каждом внутреннем полуплане. Поэтому все4 контакта находятся на действительных сторонах.',
  'Обратная импликация критерия центра следует из определения и перпендикулярных радиусов вписанного круга. Числовая серия требует всех4 собственных точек касания и одного центра; нельзя заменить это продолжениями сторон. Равенство противоположных сумм показано как необходимое свойство; отдельное общее доказательство одного лишь обратного критерия Пито здесь не заявляется.',
  'Каждый символический сертификат работает для всех формальных величин при строгих предпосылках. Геометрические переходы ограничены указанными теоремами и областями; система не распознаёт произвольный свободный текст. Схемы помогают выбрать дугу, но не доказывают теоремы несколькими числами.'),
 (('Центр вне угла: α>β.','Сначала докажем x=2α,y=2β через два равнобедренных треугольника.','Вписанный уголα−β, нужная дугаx−y.','x−y=2(α−β); дуга через вершину даёт другой результат.'),
  ('Внешние секущие: PA=a, PB=b, PC=e, PD=f.','Все четыре параметра положительны, a<b,e<f.','Оба произведения равныOP²−R².','ab=ef; заменитьb наb−a нельзя.'),
  ('Найдены расстояния до трёх сторон.','Три равных расстояния не удостоверяют четвёртое касание.','Нужны общий внутренний центр,r>0 и контакт на каждом из4 отрезков.','Все четыре радиуса и проекции проверяются отдельно.')),
 (('Всегда беру меньшую дугу.','Нужна дуга без вершины, которая может быть больше180°.'),('Внутри круга пишу ab>0 для направленных параметров.','Корниa<0<b, поэтому произведение длин−ab.'),('Секущая равна только хордеAB.','PB — расстояние отP до дальнего пересечения, включая внешнийPA.'),('Касания продолжений достаточно.','Вписанный круг касается всех4 действительных сторон и лежит внутри.')),
 (('Почему доказательство вписанного угла не циклично?','Оно использует только радиусы, сумму треугольника и смежность, а не саму целевую теорему.'),('Можно поменять направление секущей?','Да, но знаки параметров и переход к положительным длинам надо изменить согласованно.'),('Одного совпадения числа площадей/отрезков достаточно для окружности?','Нет: положение, порядок и все необходимые контакты проверяются отдельно.')))
TOPICS=[{'id':TOPIC_ID,'grade':9,'section':'Общие теоремы окружности','title':'Дуги, секущие и четыре касания: свой вывод','description':BODY['intro'],'formula':'','lesson':BODY,'order':415,'sat':'','satReady':False,'prerequisites':['g9-course-cyclic-quadrilaterals']}]
FAMILIES={TOPIC_ID:(angle_diameter,angle_inside,angle_outside_a,angle_outside_c,chords,secants,cyclic_necessary,cyclic_sufficient,tangent_necessary,tangent_sufficient,contacts)}
LEVELS_BY_TOPIC={TOPIC_ID:('hard',)*11}
GOAL_EVIDENCE=[{'subject':'geometry','code':code,'topic':TOPIC_ID,'status':status,'evidence':text} for code,status,text in (
 ('9.1.1.3','F','Общие авторские сертификаты выводят вписанный угол из равных радиусов/суммы треугольника/смежности во всех3положениях центра и обеих внешних разностях. Ученик задаёт углы, дугу без вершины, исключающие множители и общий вывод, включая рефлексную дугу; сама цель не предпосылка.'),
 ('9.1.1.4','F','Авторские общие коэффициенты параметрической прямой и окружности, свидетель единичной нормировки и факторизация по двум корням выводят произведения для двух независимых секущих. Внутренние противоположные знаки, внешние положительные корни, порядок точек и полные дальние отрезки проверяются явно.'),
 ('9.1.2.1','P','Доказаны необходимость и достаточность суммы противоположных углов для вписанного выпуклого четырёхугольника; необходимое свойство Пито, обе импликации критерия одного внутреннего центра/всех4опор и реальные4контакта описанного. Общее обратное утверждение Пито по одним суммам длин отдельно выведено в g9-pitot-converse-proof через кратчайшую сторону и все4реальных контакта. Полный произвольный свободный язык доказательств не заявляется.'))]
