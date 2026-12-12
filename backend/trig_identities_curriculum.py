"""Exact symbolic trig transformations with explicit inherited restrictions."""
import json
from fractions import Fraction as Q

from . import exact_radicals as radicals
from .curriculum_extensions import material


TOPIC_ID='g9-exact-trig-identities'
LEGACY_LESSONS={}


def task(prompt,source,target,restrictions='all',form='any',arguments=None,steps=(),assumptions=None):
    response={'kind':'trig_identity','source':source,'form':form}
    if arguments is not None:response['allowed_arguments']=arguments
    if assumptions is not None:
        response['assumptions']=assumptions
        prompt+=' Дополнительно дано: '+assumptions+'. Эти условия являются частью исходной области задания.'
    return {'ru':prompt+' Исходное выражение: '+source+'. Введи выражение и ВСЕ исходные ограничения sin(...)!=0;cos(...)!=0; если исключений нет — all.',
            'en':prompt+' Исходное выражение: '+source+'.',
            'answer':json.dumps({'expression':target,'restrictions':restrictions},ensure_ascii=False),
            'response':response,'hints':['Сначала запиши исходную область определения: у tan исключаются нули cos, у cot — нули sin; каждый исходный знаменатель должен быть ненулевым.',
                                      'Применяй формулы точно. Совпадение нескольких числовых значений не доказывает тождество; после сокращения исходные исключения сохраняются.'],
            'solution':list(steps)+['Преобразованное выражение: '+target+'.','Исходные ограничения, сохраняемые после преобразования: '+restrictions+'.']}


def reduction_all(i,j):
    function=('sin','cos','tan','cot')[i%4]
    quarter=j%4;k=4*(i+1)+quarter
    s=-1 if (i//4+j//4)%2 else 1
    c=Q(10*i+j+1,j%3+1)
    source=f'({c})*{function}(({k})*pi/2+({s})*x)'
    if function=='sin':target_name,mult=(('sin',s),('cos',1),('sin',-s),('cos',-1))[quarter]
    elif function=='cos':target_name,mult=(('cos',1),('sin',-s),('cos',-1),('sin',s))[quarter]
    elif function=='tan':target_name,mult=('tan',s) if quarter%2==0 else ('cot',-s)
    else:target_name,mult=('cot',s) if quarter%2==0 else ('tan',-s)
    target=f'({c*mult})*{target_name}(x)'
    restrictions='cos(x)!=0' if target_name=='tan' else 'sin(x)!=0' if target_name=='cot' else 'all'
    return task('Убери целые обороты и приведи все аргументы к положительному x без pi-сдвига; учти чётность и смену функции.',
                source,target,restrictions,'reduced',steps=(f'После удаления полных оборотов остаётся четверть {quarter}·pi/2 и знак аргумента {s}.',
                f'Формула приведения даёт множитель {mult} и функцию {target_name}; внешний коэффициент {c} сохраняется.'))


def sine_addition(i,j):
    p,q=i+1,j+1;s=-1 if (i+j)%2 else 1
    a,b=f'{p}*x',f'{q}*y'
    source=f'sin({a}+({s})*{b})'
    target=f'sin({a})*cos({b})+({s})*cos({a})*sin({b})'
    return task('Разложи синус суммы/разности; в ответе функции должны иметь только отдельные аргументы '+a+' и '+b+'.',source,target,
                form='arguments',arguments=[a,b],steps=('Используем sin(A+B)=sin(A)cos(B)+cos(A)sin(B); при разности знак второго слагаемого меняется.',))


def cosine_addition(i,j):
    p,q=i+1,j+1;s=-1 if (i+j)%2 else 1
    a,b=f'{p}*x',f'{q}*y'
    source=f'cos({a}+({s})*{b})'
    target=f'cos({a})*cos({b})-({s})*sin({a})*sin({b})'
    return task('Разложи косинус суммы/разности; оставь только отдельные аргументы '+a+' и '+b+'.',source,target,
                form='arguments',arguments=[a,b],steps=('Используем cos(A+B)=cos(A)cos(B)−sin(A)sin(B); при разности перед произведением синусов плюс.',))


def double_angle(i,j):
    p,c=i+1,j+2;function='sin' if (i+j)%2 else 'cos';arg=f'{p}*x'
    source=f'{c}*{function}({2*p}*x)'
    target=f'{2*c}*sin({arg})*cos({arg})' if function=='sin' else f'{c}*(cos({arg})^2-sin({arg})^2)'
    return task('Примени формулу двойного угла; в ответе разрешён только аргумент '+arg+'.',source,target,
                form='arguments',arguments=[arg],steps=('Подставляем A=B в формулу суммы: sin(2A)=2sin(A)cos(A), cos(2A)=cos²(A)−sin²(A).',))


def half_angle_squared(i,j):
    c=10*i+j+1;function='sin' if (i+j)%2 else 'cos'
    source=f'{c}*{function}(x/2)^2';op='-' if function=='sin' else '+'
    target=f'{c}*(1{op}cos(x))/2'
    return task('Вырази квадрат функции половинного угла через функции только от x. Квадрат не требует выбора знака корня.',source,target,
                form='arguments',arguments=['x'],steps=('Из cos(x)=1−2sin²(x/2)=2cos²(x/2)−1 получаем формулы квадратов половинного угла.',))


def half_angle_value(i,j,name):
    cosine=Q(2*(10*i+j)-99,101);quadrant=(i+2*j)%4
    square=(1-cosine)/2 if name=='sin' else (1+cosine)/2 if name=='cos' else (1-cosine)/(1+cosine) if name=='tan' else (1+cosine)/(1-cosine)
    sign=(1,1,-1,-1)[quadrant] if name=='sin' else (1,-1,-1,1)[quadrant] if name=='cos' else (1,-1,1,-1)[quadrant]
    target=radicals.format(sign*radicals.sqrt(square))
    prompt=(f'Известно cos(alpha)={cosine}, а alpha/2 принадлежит открытому интервалу '
            f'({quadrant}*pi/2;{quadrant+1}*pi/2). Найди точное значение {name}(alpha/2), включая правильный знак.')
    return {'ru':prompt,'en':prompt,'answer':target,'response':{'kind':'radical','form':'any'},
            'hints':['Сначала вычисли квадрат функции половинного угла: sin²=(1−cos(alpha))/2, cos²=(1+cos(alpha))/2; tan²=sin²/cos², cot²=cos²/sin².',
                     'Знак определяется четвертью именно alpha/2. Нельзя всегда брать положительный корень.'],
            'solution':[f'Квадрат искомой функции равен {square}.',f'Интервал задаёт четверть {quadrant+1}; знак функции {sign}.',
                        'Берём корень из неотрицательной дроби с выбранным знаком: '+target+'.']}


def half_sine_sign(i,j):return half_angle_value(i,j,'sin')
def half_cosine_sign(i,j):return half_angle_value(i,j,'cos')
def half_tangent_sign(i,j):return half_angle_value(i,j,'tan')
def half_cotangent_sign(i,j):return half_angle_value(i,j,'cot')


def sum_to_product_sine(i,j):
    p,q=i+2,j+13;s=-1 if (i+j)%2 else 1
    a,b=f'{p}*x',f'{q}*y';u=f'({a}+{b})/2';v=f'({a}-{b})/2'
    source=f'sin({a})+({s})*sin({b})'
    target=f'2*sin({u})*cos({v})' if s==1 else f'2*cos({u})*sin({v})'
    return task('Преобразуй сумму/разность синусов в произведение двух функций. Полусумму и полуразность аргументов запиши точно.',source,target,
                form='product',steps=('Обозначим U=(A+B)/2, V=(A−B)/2; тогда A=U+V, B=U−V. Складываем или вычитаем формулы синуса суммы.',))


def sum_to_product_cosine(i,j):
    p,q=i+2,j+13;s=-1 if (i+j)%2 else 1
    a,b=f'{p}*x',f'{q}*y';u=f'({a}+{b})/2';v=f'({a}-{b})/2'
    source=f'cos({a})+({s})*cos({b})'
    target=f'2*cos({u})*cos({v})' if s==1 else f'-2*sin({u})*sin({v})'
    return task('Преобразуй сумму/разность косинусов в произведение. Проверь минус в формуле разности.',source,target,
                form='product',steps=('Складываем cos(U+V) и cos(U−V), получая произведение косинусов; разность равна −2sin(U)sin(V).',))


def product_to_sum(i,j):
    p,q=i+2,j+13;mode=(i+j)%3;a,b=f'{p}*x',f'{q}*y'
    if mode==0:source=f'2*sin({a})*cos({b})';target=f'sin({a}+{b})+sin({a}-{b})'
    elif mode==1:source=f'2*cos({a})*cos({b})';target=f'cos({a}+{b})+cos({a}-{b})'
    else:source=f'2*sin({a})*sin({b})';target=f'cos({a}-{b})-cos({a}+{b})'
    return task('Преобразуй произведение в сумму/разность двух тригонометрических слагаемых, сохраняя полные аргументы.',source,target,
                form='sum',steps=('Комбинируем формулы суммы и разности для A+B и A−B; при произведении двух синусов порядок косинусов важен.',))


def rational_cancellation(i,j):
    p,c=i+1,j+2;arg=f'{p}*x';mode=(i+j)%3
    if mode==0:
        source=f'{c}*(1-cos({arg})^2)/sin({arg})';target=f'{c}*sin({arg})';restrictions=f'sin({arg})!=0'
    elif mode==1:
        source=f'{c}*(tan({arg})+cot({arg}))*sin({arg})*cos({arg})';target=str(c);restrictions=f'sin({arg})!=0;cos({arg})!=0'
    else:
        source=f'{c}*sin({2*p}*x)/(2*cos({arg}))';target=f'{c}*sin({arg})';restrictions=f'cos({arg})!=0'
    return task('Упрости до выражения без tan/cot и без тригонометрического знаменателя. ВСЕ исходные исключения сохраняются после сокращения.',
                source,target,restrictions,'polynomial',steps=('Используем sin²+cos²=1 и формулу двойного угла, либо заменяем tan/cot отношениями sin/cos.',
                'Сокращение выполняется только в исходной области; полученное выражение не возвращает исключённые значения.'))


def quotient_addition(i,j,function):
    p,q=i+1,j+1;s=-1 if j%2 else 1;c=Q(i+j,12)
    a,b=f'{p}*x+({c})*pi',f'{q}*y';combined=f'({a})+({s})*({b})'
    if function=='tan':
        expanded=f'(tan({a})+({s})*tan({b}))/(1-({s})*tan({a})*tan({b}))'
        base=f'cos({a})!=0;cos({b})!=0';pole=f'cos({combined})!=0'
    else:
        expanded=f'(cot({a})*cot({b})-({s}))/(cot({b})+({s})*cot({a}))'
        base=f'sin({a})!=0;sin({b})!=0';pole=f'sin({combined})!=0'
    compact=f'{function}({combined})';restrictions=base+';'+pole
    reverse=i%2==1;source,target=(compact,expanded) if reverse else (expanded,compact)
    return task('Разложи функцию суммы/разности в дробь с отдельными аргументами.' if reverse else 'Сверни дробь по формуле суммы/разности в одну функцию.',
                source,target,restrictions,'arguments' if reverse else 'single_function',arguments=[a,b] if reverse else None,
                assumptions=base if reverse else None,steps=(
                    'Записываем tan=sin/cos или cot=cos/sin и приводим дробь к общему знаменателю.',
                    'Для tan числитель знаменателя равен cos(A+sB), для cot — sin(A+sB), s=±1. Нельзя терять ни полюса отдельных функций, ни полюса суммы.',
                    'При обратном преобразовании отдельные функции могут иметь дополнительные полюса, поэтому их ненулевые знаменатели явно заданы в условии.'))


def tangent_addition(i,j):return quotient_addition(i,j,'tan')
def cotangent_addition(i,j):return quotient_addition(i,j,'cot')


def quotient_double(i,j,function):
    a=f'{i+1}*x+({Q(j,12)})*pi';twice=f'2*({a})'
    if function=='tan':
        expanded=f'2*tan({a})/(1-tan({a})^2)';base=f'cos({a})!=0';restrictions=base+f';cos({twice})!=0'
    else:
        expanded=f'(cot({a})^2-1)/(2*cot({a}))';base=f'sin({a})!=0;cos({a})!=0';restrictions=base+f';sin({twice})!=0'
    compact=f'{function}({twice})';reverse=i%2==1;source,target=(compact,expanded) if reverse else (expanded,compact)
    return task('Разложи функцию двойного угла через функцию отдельного аргумента.' if reverse else 'Сверни дробь в функцию двойного угла.',
                source,target,restrictions,'arguments' if reverse else 'single_function',arguments=[a] if reverse else None,
                assumptions=base if reverse else None,steps=(
                    'Подставляем B=A в формулу суммы; для tan получается 2tan(A)/(1−tan²(A)), для cot — (cot²(A)−1)/(2cot(A)).',
                    'Проверяем отдельно определённость tan/cot(A) и ненулевой знаменатель дроби. Область компактной формулы может быть шире исходной, исключения сохраняются.'))


def tangent_double(i,j):return quotient_double(i,j,'tan')
def cotangent_double(i,j):return quotient_double(i,j,'cot')


def quotient_half(i,j,function):
    # Half the phase stays on the exact pi/12 grid.
    a=f'{i+1}*x+({Q(i%6,6)})*pi';half=f'({a})/2';c=j+1
    if function=='tan':
        source=f'{c}*sin({a})/(1+cos({a}))' if j%2 else f'{c}*(1-cos({a}))/sin({a})'
        restrictions=f'cos({half})!=0' if j%2 else f'sin({a})!=0'
    else:
        source=f'{c}*sin({a})/(1-cos({a}))' if j%2 else f'{c}*(1+cos({a}))/sin({a})'
        restrictions=f'sin({half})!=0' if j%2 else f'sin({a})!=0'
    return task('Примени формулу половинного угла и сверни дробь в одну функцию. Сохрани точную исходную область, даже если компактная функция определена шире.',
                source,f'{c}*{function}({half})',restrictions,'single_function',steps=(
                    'Используем sin(A)=2sin(A/2)cos(A/2), 1+cos(A)=2cos²(A/2), 1−cos(A)=2sin²(A/2).',
                    'Сокращение разрешено только в исходной области. Нули квадрата совпадают с нулями его основания; исходные исключения остаются в ответе.'))


def tangent_half(i,j):return quotient_half(i,j,'tan')
def cotangent_half(i,j):return quotient_half(i,j,'cot')


def derivation_task(proof):
    from . import trig_identities_proofs as P
    source,assumptions,_,rows=P.plan(proof)
    pole='cos' if proof.get('function')=='tan' else 'sin'
    restrictions='all' if proof['mode'] not in ('quotient','reduction') or proof.get('function') in ('sin','cos') else pole+'('+source[source.index('(')+1:-1]+')!=0'
    if assumptions!='all':restrictions=assumptions+('' if restrictions=='all' else ';'+restrictions)
    answer={field['key']:wanted if wanted is not None else restrictions for field,wanted in rows}
    premises={
        'chord':'Пусть P(t)=(cos(t),sin(t)) на единичной окружности. Разрешены sin²t+cos²t=1 и формула квадрата расстояния. Общий поворот обеих точек на −B сохраняет расстояние: P(B) переходит в (1,0), P(A) — в P(A−B). Формула cos(A−B) ещё НЕ дана; выведи её сравнением двух выражений квадрата одной хорды.',
        'addition':'Уже доказано cos(U−V)=cos(U)cos(V)+sin(U)sin(V). Разрешены чётность cos, нечётность sin и геометрические софункции четвертьоборота: cos(π/2−U)=sin(U), sin(π/2−U)=cos(U). Самостоятельно подставь требуемые аргументы, затем примени соответствующее свойство.',
        'double':'Разрешены ранее доказанные формулы sin(U+V),cos(U+V) и sin²U+cos²U=1. Выведи двойной угол подстановкой V=U, затем самостоятельно упрости результат.',
        'half':'Уже доказано cos(2t)=1−2sin²t=2cos²t−1. Замени t на A/2, запиши полное полученное равенство и изолируй квадрат нужной функции. Это вывод квадрата; знак самой функции в отдельной задаче определяется четвертью A/2.',
        'quotient':'Разрешены уже доказанные sin/cos суммы/разности и определения tan=sin/cos,cot=cos/sin. Сначала раскрой числитель и знаменатель, затем раздели их на ненулевой cos(A)cos(B) или sin(A)sin(B). Нужны собственные промежуточные выражения и основания каждого перехода.',
        'reduction':'Разрешены ранее доказанные sin/cos суммы, чётность cos, нечётность sin и табличные значения на четвертьоборотах. Сначала запиши подстановку в ОБЕ формулы суммы, сохраняя sin и cos постоянного четвертьоборота явно. Затем вычисли постоянные функции, устрани знак A и собери исходную функцию из двух полученных выражений.',
    }[proof['mode']]
    if proof['mode']=='addition' and proof['function']=='sin' and proof.get('sign')==-1:
        premises+=' Формула sin(U+V)=sin(U)cos(V)+cos(U)sin(V) уже также выведена.'
    arguments=' A='+proof['a']+('; B='+proof['b'] if 'b' in proof else '')+'.'
    conditions='' if assumptions=='all' else ' Дополнительно дано: '+assumptions+'.'
    return {'ru':premises+arguments+conditions+' Выводимая левая часть: '+source+'. Заполни все шаги и основания; одна конечная формула не является сданным выводом. Поля равенств требуют обе части со знаком =; поле ограничений — всю исходную ОДЗ или all.',
            'en':'Author every intermediate identity and its school-lemma ground.',
            'response':{'kind':'trig_derivation','proof':proof,'source':source,'assumptions':assumptions,'fields':[field for field,_ in rows]},
            'answer':json.dumps(answer,ensure_ascii=False),
            'hints':['Используй только названные уже установленные леммы; формулу, которую сейчас выводишь, нельзя подставлять вместо промежуточного шага.',
                     'Каждое выражение вводится для произвольных аргументов. Не заменяй доказательство численной проверкой; исходные ограничения сохраняются после всех сокращений.'],
            'solution':[field['label']+': '+(P.RULES[answer[field['key']]] if field['kind']=='choice' else answer[field['key']]) for field,_ in rows]}


def derive_cos_difference(i,j):return derivation_task({'mode':'chord','a':f'{i+1}*x','b':f'{j+1}*y','function':'cos'})
def derive_addition(i,j):return derivation_task({'mode':'addition','a':f'{i+1}*x','b':f'{j+1}*y','function':'cos' if (i+j)%3==0 else 'sin','sign':-1 if (i+j)%3==2 else 1})
def derive_double(i,j):return derivation_task({'mode':'double','a':f'{i+1}*x+({Q(j,12)})*pi','function':'sin' if (i+j)%2 else 'cos'})
def derive_half(i,j):return derivation_task({'mode':'half','a':f'{i+1}*x+({Q(j,6)})*pi','function':'sin' if (i+j)%2 else 'cos'})
def derive_quotient(i,j):
    a=f'{i+1}*x';b=a if i%3==0 else f'{j+1}*y'
    # Vary the phase in the equal-argument cases to keep all public prompts
    # distinct while deriving both tangent/cotangent double-angle formulas.
    if i%3==0:a=b=f'{i+1}*x+({Q(j,12)})*pi'
    return derivation_task({'mode':'quotient','a':a,'b':b,'function':'tan' if (i+j)%2 else 'cot','sign':1 if i%3==0 or j%2==0 else -1})
def derive_reduction(i,j):return derivation_task({'mode':'reduction','a':f'{i+1}*x','function':('sin','cos','tan','cot')[(i+j)%4],'quarter':j,'sign':-1 if i%2 else 1})


BODY=material(
    'Записывай точное преобразованное выражение и отдельно сохраняй исходные исключения. Тождество проверяется символьно, а не совпадением нескольких значений графика.',
    ('Вводи sin(x),cos(x),tan(x),cot(x),pi и переменные x,y. Аргументы — линейные рациональные комбинации x,y плюс фаза, кратная pi/12; sin(x)^2 означает квадрат синуса. Это ограниченный точный язык, не произвольная система компьютерной алгебры.',
     'В заданиях на вывод заполни все промежуточные выражения, полное равенство и основания переходов. Например квадрат хорды между P(A) и P(B) по координатам равен 2−2cos(A)cos(B)−2sin(A)sin(B). После общего поворота на −B та же величина равна 2−2cos(A−B). Приравняй их, сократи 2 и получи cos(A−B)=cos(A)cos(B)+sin(A)sin(B). Подстановка уже готового ответа вместо этих шагов не считается выводом.',
     'Для sin(A+B) подставь U=pi/2−A,V=B в выведенную формулу cos(U−V), затем используй cos(pi/2−A)=sin(A),sin(pi/2−A)=cos(A). Для sin(A−B) замени B на −B и используй нечётность sin; для cos(A+B) сделай ту же замену в cos разности. Двойной угол выводится при B=A, половинный — заменой A на A/2 в формуле cos двойного угла с последующим переносом слагаемых.',
     'Формулы приведения выводятся из sin(A±B), cos(A±B), чётности и нечётности. Вначале явно запиши разложение с sin/cos четвертьоборота, затем подставь их табличные значения и только после этого окончательную формулу. При pi/2+n*pi функция меняется на сопряжённую; знак проверь по четверти. tan и cot дополнительно имеют исходные полюса.',
     'sin(A+B)=sin(A)cos(B)+cos(A)sin(B), sin(A−B)=sin(A)cos(B)−cos(A)sin(B). cos(A+B)=cos(A)cos(B)−sin(A)sin(B), cos(A−B)=cos(A)cos(B)+sin(A)sin(B). Подстановка B=A даёт формулы двойного угла.',
     'sin²(A/2)=(1−cos(A))/2, cos²(A/2)=(1+cos(A))/2. Для самих sin(A/2),cos(A/2) нужен знак по четверти A/2: положительный корень подходит не всегда. В заданиях на значение четверть указана явно.',
     'tan(A+sB)=(tan(A)+s*tan(B))/(1−s*tan(A)*tan(B)); cot(A+sB)=(cot(A)*cot(B)−s)/(cot(B)+s*cot(A)), где s=1 или −1. Формулы действуют на общей области обеих частей. У первой дроби нужны cos(A)≠0,cos(B)≠0,cos(A+sB)≠0; у второй sin(A)≠0,sin(B)≠0,sin(A+sB)≠0.',
     'tan(2A)=2tan(A)/(1−tan²(A)), cot(2A)=(cot²(A)−1)/(2cot(A)). У tan-дроби нужны cos(A)≠0,cos(2A)≠0; у cot-дроби sin(A)≠0,cos(A)≠0. Например tan(2A) может существовать при cos(A)=0, но дробь с tan(A) тогда запрещена.',
     'tan(A/2)=sin(A)/(1+cos(A))=(1−cos(A))/sin(A), cot(A/2)=sin(A)/(1−cos(A))=(1+cos(A))/sin(A), с исходными ненулевыми знаменателями каждого представления. При знаменателе sin(A) исключаются и те точки, где компактная функция существует. Для значений tan/cot половинного угла знак одинаков: плюс в I,III и минус во II,IV четвертях; tan²=(1−cos(A))/(1+cos(A)), cot² — обратная дробь.',
     'При U=(A+B)/2,V=(A−B)/2: sin(A)+sin(B)=2sin(U)cos(V), sin(A)−sin(B)=2cos(U)sin(V), cos(A)+cos(B)=2cos(U)cos(V), cos(A)−cos(B)=−2sin(U)sin(V). Обратные формулы преобразуют произведение в сумму.',
     'tan(A)=sin(A)/cos(A) требует cos(A)≠0; cot(A)=cos(A)/sin(A) требует sin(A)≠0. Любой исходный знаменатель остаётся ненулевым и после сокращения. Упрощение (1−cos²x)/sin(x)=sin(x) не возвращает x=k*pi.',
     'Во втором поле перечисляй условия sin(...)!=0;cos(...)!=0. Если исключений нет, пиши all. Равносильные периодические условия сопоставляются точно: sin(2*x)!=0 равносильно совместным sin(x)!=0 и cos(x)!=0. Новые запреты, отсутствовавшие в источнике, добавлять нельзя.',
     'Для обратных формул tan/cot дополнительные условия напечатаны в задании и отдельно показаны редактором: они входят в исходную область вместе с полюсами исходного выражения. Их нельзя придумывать при отправке ответа ради сокращения области.',
     'Знаменатели ограничены произведениями известных sin/cos-факторов, их степенями, ненулевыми константами и точными суммами, пропорциональными одной гармонике cos(a*x+b*y+c*pi) или её квадрату с фазой pi/12. Так распознаются знаменатели формул tan/cot и 1±cos. Сумма sin(x)+cos(y) и общие неразложенные знаменатели остаются вне класса; неизвестное множество нулей отклоняется, а не считается пустым. Свободные доказательства произвольных тождеств не заявлены.'),
    (('Приведи tan(5*pi/2−x).','Удаляем 2*pi и получаем tan(pi/2−x).','Отношение cos(x)/sin(x)=cot(x), исходный знаменатель требует sin(x)≠0.','Ответ expression=cot(x), restrictions=sin(x)!=0.'),
     ('Разложи sin(x+y).','Формула синуса суммы выражает поворот через обе независимые переменные.','Получаем sin(x)cos(y)+cos(x)sin(y).','Все sin/cos определены при любых действительных x,y; restrictions=all.'),
     ('Известно cos(alpha)=3/5, alpha/2 во II четверти. Найди cos(alpha/2).','cos²(alpha/2)=(1+3/5)/2=4/5.','Во II четверти косинус отрицателен.','cos(alpha/2)=−sqrt(4/5)=−2sqrt(5)/5.'),
     ('Преобразуй cos(x)−cos(y) в произведение.','Полусумма U=(x+y)/2, полуразность V=(x−y)/2.','Вычитание формул cos(U+V),cos(U−V) даёт −2sin(U)sin(V).','Ответ −2sin((x+y)/2)sin((x−y)/2), ограничения all.'),
     ('Преобразуй 2sin(x)sin(y) в сумму.','cos(x−y)=cos(x)cos(y)+sin(x)sin(y).','Вычитаем cos(x+y)=cos(x)cos(y)−sin(x)sin(y).','Ответ cos(x−y)−cos(x+y); исходных исключений нет.'),
     ('Упрости (1−cos²x)/sin(x).','Исходная дробь требует sin(x)≠0. По основному тождеству числитель sin²x.','В разрешённой области сокращаем один sin(x) и получаем sin(x).','Условия ответа: expression=sin(x), restrictions=sin(x)!=0. Ответ all неверно расширил бы исходную область.'),
     ('Сверни (tan(x)−tan(y))/(1+tan(x)tan(y)).','Отдельные tan требуют cos(x)≠0,cos(y)≠0. Общий знаменатель выражения 1+tan(x)tan(y) имеет числитель cos(x−y).',
      'Он тоже должен быть ненулевым. Получаем tan(x−y), сохраняя cos(x)!=0;cos(y)!=0;cos(x−y)!=0.','Полюса отдельных функций не исчезают после свёртки. Знак плюс в исходном знаменателе соответствует разности аргументов.'),
     ('Разложи cot(x+y) при sin(x)≠0,sin(y)≠0.','В общей области cot(x+y)=(cot(x)cot(y)−1)/(cot(y)+cot(x)).','Числитель знаменателя дроби равен sin(x+y), поэтому исходная функция дополнительно требует sin(x+y)≠0.',
      'Итоговая ОДЗ: sin(x)!=0;sin(y)!=0;sin(x+y)!=0. Без явно данных первых двух условий дробь могла бы сузить исходную область и не была бы допустимым ответом на всей области источника.'),
     ('Упрости sin(x)/(1+cos(x)).','1+cos(x)=2cos²(x/2), поэтому cos(x/2)≠0.','sin(x)=2sin(x/2)cos(x/2), сокращаем и получаем tan(x/2).',
      'Сохраняется только cos(x/2)!=0; исключать sin(x/2)=0 здесь нельзя. Для (1−cos(x))/sin(x) исходная область была бы уже: sin(x)!=0.')),
    (('При сокращении забываю исходные полюса.','Сохрани исключения отдельно; упрощённая формула не меняет область исходной задачи.'),
     ('Для половинного угла всегда выбираю плюс.','Знак задаётся четвертью именно половинного угла.'),
     ('Превращаю сумму в произведение, оставляя исходную сумму.','Проверяется требуемая форма: произведение или сумма, а не только значение.'),
     ('Доказываю тождество несколькими значениями.','Конечная выборка может пропустить различие; здесь используется точное символьное равенство коэффициентов.')),
    (('Что остаётся от исходной ОДЗ после sin(x)/sin(x)→1?','Условие sin(x)!=0 сохраняется.'),
     ('Чему равен cos(pi−x)?','−cos(x).'),('Чему равен cot(pi/2+x)?','−tan(x), с cos(x)!=0.'),
     ('Какой знак sin(alpha/2), если alpha/2 в III четверти?','Отрицательный.')))

TOPICS=[{'id':TOPIC_ID,'grade':9,'section':'Тригонометрия','title':'Точные тождества и сохранение области определения',
         'description':BODY['intro'],'formula':r'$\sin(x+y)=\sin x\cos y+\cos x\sin y$','lesson':BODY,'order':430,
         'sat':'','satReady':False,'prerequisites':['g9-course-trig-reduction','g9-course-sum-product']}]
FAMILIES={TOPIC_ID:(reduction_all,sine_addition,cosine_addition,double_angle,half_angle_squared,half_sine_sign,half_cosine_sign,
                    sum_to_product_sine,sum_to_product_cosine,product_to_sum,rational_cancellation,
                    tangent_addition,cotangent_addition,tangent_double,cotangent_double,tangent_half,cotangent_half,half_tangent_sign,half_cotangent_sign,
                    derive_cos_difference,derive_addition,derive_double,derive_half,derive_quotient,derive_reduction)}
LEVELS_BY_TOPIC={TOPIC_ID:('medium','medium','medium','medium','medium')+('hard',)*20}
GOAL_EVIDENCE=[
    {'subject':'algebra','code':'9.2.4.3','topic':TOPIC_ID,'status':'F','evidence':'Ученик самостоятельно выводит cos разности сравнением двух квадратов хорды, sin/cos суммы и разности — подстановками и чётностью, двойной/половинный угол — заменой аргумента, tan/cot — делением раскрытых sin/cos. Вводятся обязательные промежуточные выражения, полное равенство, основания и исходная ОДЗ; один готовый итог не принимается. Дополнительно применяются формулы, сохраняются полюса и правильные знаки половинного угла. Проверка точная, в ограниченном языке школьных лемм; произвольный текст доказательства не распознаётся.'},
    {'subject':'algebra','code':'9.2.4.4','topic':TOPIC_ID,'status':'F','evidence':'Вводятся разложения обоих sin/cos четвертьоборота, самостоятельные табличные упрощения, основания переходов и полная итоговая формула приведения sin/cos/tan/cot с исходной ОДЗ. Готовый итог без промежуточных шагов отклоняется. Применение охватывает все четвертьобороты и оба знака переменной; точная проверка выполняется в ограниченном языке школьных лемм.'},
    {'subject':'algebra','code':'9.2.4.7','topic':TOPIC_ID,'status':'F','evidence':'Самостоятельно вводятся все четыре суммы/разности→произведение и три произведения→суммы по двум независимым аргументам; точное Fourier-равенство и требуемая форма проверяются одновременно.'},
    {'subject':'algebra','code':'9.2.4.8','topic':TOPIC_ID,'status':'F','evidence':'Ученик самостоятельно преобразует рациональные выражения sin/cos/tan/cot и сдаёт эквивалентную требуемую форму со всеми исходными ограничениями. Тождества и периодические исключения проверяются точно, без числовых проб; учитываются условия задания и знаки половинного угла. Независимые проверки и браузерное сокращение с сохранением обеих исходных границ пройдены. Поддерживаются рациональные аффинные аргументы и заявленные классы знаменателей; неизвестные множества нулей отклоняются, свободный текст доказательства не распознаётся.'},
]
