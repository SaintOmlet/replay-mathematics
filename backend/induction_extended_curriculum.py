"""Authored induction proofs with integer witnesses and inequality certificates."""
import json
from fractions import Fraction as Q

from .curriculum_extensions import material
from .induction_extended import polynomial
from .induction_answers import at,shift
from .expressions import add


TOPIC_ID='g9-induction-witnesses-inequalities'
LEGACY_LESSONS={}


def formula(poly):
    return '+'.join(f'({c})'+('' if degree==0 else '*x' if degree==1 else f'*x^{degree}') for (degree,),c in sorted(poly.items(),reverse=True)) or '0'


def field(key,kind,label,variables=None,options=None):
    result={'key':key,'kind':kind,'label':label}
    if variables is not None:result['variables']=variables
    if options is not None:result['options']=options
    return result


def choices(key,label,correct,wrong):
    return field(key,'choice',label,options=[{'value':correct[0],'label':correct[1]},{'value':wrong[0],'label':wrong[1]}])


def divisible(i,j,odd):
    a,b=(i+2,j+1) if odd else (i+j+2,j+1)
    modulus=a+b if odd else a-b;start=0 if odd else 1
    hypothesis=f'u+v={modulus}*k' if odd else f'u-v={modulus}*k'
    next_left=f'{a*a}*u+{b*b}*v' if odd else f'{a}*u-{b}*v'
    substitution=f'{modulus*a*a}*k+({modulus*(b-a)})*v' if odd else f'{modulus*a}*k+{modulus}*v'
    witness=f'{a*a}*k+({b-a})*v' if odd else f'{a}*k+v'
    claim=f'{a}^(2*n+1)+{b}^(2*n+1)' if odd else f'{a}^n-{b}^n'
    powers=f'u={a}^(2*n+1), v={b}^(2*n+1)' if odd else f'u={a}^n, v={b}^n'
    step=f'u становится {a*a}u, v становится {b*b}v' if odd else f'u становится {a}u, v становится {b}v'
    answer={'n0':str(start),'baseLeft':str(modulus),'baseQuotient':'1','hypothesis':hypothesis,
            'nextLeft':next_left,'substitution':substitution,'nextWitness':witness,'integerReason':'integer_polynomial','scope':'all'}
    variables=['u','v','k']
    fields=[field('n0','number','Начальный индекс n₀'),field('baseLeft','number','Значение доказываемого числителя в базе'),
            field('baseQuotient','number','Целый частный базы при делении на модуль'),
            field('hypothesis','equation','Гипотеза с целым свидетелем k: полное равенство',variables),
            field('nextLeft','expression','Числитель следующего шага через u,v',variables),
            field('substitution','expression','После подстановки гипотезы: только v,k',variables),
            field('nextWitness','expression','Новый целый свидетель: числитель/модуль',variables),
            choices('integerReason','Почему новый свидетель целый?',('integer_polynomial','Целые коэффициенты и целые k,v'),('samples','Совпали несколько численных примеров')),
            choices('scope','Для каких индексов доказан вывод?',('all',f'Для каждого целого n≥{start}'),('some','Только для нескольких проверенных индексов'))]
    prompt=(f'Докажи математической индукцией: при каждом целом n≥{start} число {claim} делится на {modulus}. '
            f'В переходе обозначим {powers}; k — целый свидетель делимости при произвольном n. '
            f'При n→n+1 {step}. Запиши свою гипотезу, полный следующий числитель, результат подстановки и новый свидетель; '
            'используй u,v,k и указанные числовые коэффициенты. Свидетель может быть отрицательным: требуется целочисленность, а не положительность.')
    return {'ru':prompt,'en':prompt,'answer':json.dumps(answer,ensure_ascii=False),'response':{'kind':'induction_extended',
            'given':{'mode':'divisibility','pattern':'odd_sum' if odd else 'difference','a':str(a),'b':str(b)},'fields':fields},
            'hints':['Делимость означает существование целого k, а не проверку остатков в нескольких примерах.',
                     'Вырази u через v,k из гипотезы, подставь в следующий числитель и вынеси заданный модуль.'],
            'solution':[f'База n={start}: числитель {modulus}, он равен {modulus}·1.',f'Пусть при произвольном n выполнено {hypothesis}, k∈Z.',
                        f'Следующий числитель {next_left}. После подстановки гипотезы получаем {substitution}.',
                        f'Это {modulus}·({witness}); свидетель целый, поскольку его коэффициенты и k,v целые.',
                        'База и переход доказывают делимость для всех указанных целых индексов.']}


def power_difference(i,j):return divisible(i,j,False)
def odd_power_sum(i,j):return divisible(i,j,True)


def first_start(a,claim,minimum=1):
    poly=polynomial(claim,['x']);gap=add({p:a*c for p,c in poly.items()},{p:-c for p,c in shift(poly).items()})
    for start in range(minimum,41):
        if a**start>=at(poly,start) and all(c>=0 for c in shift(gap,start).values()):return start
    raise ValueError('No certified induction start in the bounded class')


def inequality(a,start,claim,prompt):
    poly=polynomial(claim,['x']);lower={p:a*c for p,c in poly.items()};next_claim=shift(poly)
    gap=add(lower,{p:-c for p,c in next_claim.items()});shifted=shift(gap,start)
    answer={'n0':str(start),'baseLeft':str(a**start),'baseRight':str(at(poly,start)),
            'hypothesis':formula(poly),'multiplier':str(a),'lowerBound':formula(lower),'nextClaim':formula(next_claim),
            'gap':formula(gap),'shiftedGap':formula(shifted),'rule':'positive_multiply','scope':'all'}
    fields=[field('n0','number','Начальный индекс n₀'),field('baseLeft','number','База: значение a^n₀'),field('baseRight','number','База: значение F(n₀)'),
            field('hypothesis','expression','Гипотеза: нижняя граница F(n), x означает n'),field('multiplier','number','Положительный множитель при переходе'),
            field('lowerBound','expression','Раскрытая нижняя граница a·F(n)'),field('nextClaim','expression','Требуемая граница F(n+1)'),
            field('gap','expression','Разность a·F(n)−F(n+1)'),field('shiftedGap','expression',f'Разность после n={start}+t; здесь x означает t≥0'),
            choices('rule','Почему направление неравенства сохраняется?',('positive_multiply','Умножаем на положительное a'),('automatic','При любом множителе знак сохраняется')),
            choices('scope','Что доказывают база и общий переход?',('all',f'Утверждение для каждого целого n≥{start}'),('some','Только совпадение в проверенных примерах'))]
    text=(prompt+f' Докажи по индукции для всех целых n≥{start}. В обычных полях x обозначает n. '
          f'В поле shiftedGap отдельно замени n={start}+t и используй x для t≥0. '
          'У этого доказательства есть точный сертификат: после сдвига все коэффициенты разности неотрицательны. '
          'Числовые примеры не заменяют общего перехода; нижнюю границу a·F(n) введи раскрытым многочленом.')
    return {'ru':text,'en':text,'answer':json.dumps(answer,ensure_ascii=False),'response':{'kind':'induction_extended',
            'given':{'mode':'inequality','a':str(a),'start':str(start),'claim':formula(poly)},'fields':fields},
            'hints':['Проверь базу и предположи a^n≥F(n) для произвольного n в нужной области. Поскольку a>0, a^(n+1)≥a·F(n).',
                     'Вычти F(n+1). После n=n₀+t каждая степень t неотрицательна; неотрицательные коэффициенты доказывают неотрицательность всей разности.'],
            'solution':[f'База: {a**start}≥{at(poly,start)}.',f'Предполагаем {a}^n≥{formula(poly)}. Умножение на {a}>0 даёт нижнюю границу {formula(lower)}.',
                        f'Нужна граница F(n+1)={formula(next_claim)}. Разность равна {formula(gap)}.',
                        f'При n={start}+t, t≥0, разность равна {formula(shifted)}; все коэффициенты неотрицательны.',
                        'Поэтому общий переход корректен; вместе с базой он доказывает утверждение для всех указанных индексов.']}


def exponential_linear(i,j):
    a=i+2;start=j+1;claim=f'1+({a-1})*x'
    return inequality(a,start,claim,f'Докажи {a}^n≥1+{a-1}*n.')


def exponential_square(i,j):
    a=i+2;start=first_start(a,'x^2')+j
    return inequality(a,start,'x^2',f'Докажи {a}^n≥n².')


def exponential_cube(i,j):
    a=i+2;start=first_start(a,'x^3')+j
    return inequality(a,start,'x^3',f'Докажи {a}^n≥n³.')


def exponential_shifted_power(i,j):
    a=i+2;c=j-4;p=2 if (i+j)%2 else 3;claim=f'(x+({c}))^{p}'
    start=first_start(a,claim,max(1,1-c))
    return inequality(a,start,claim,f'Докажи {a}^n≥(n+({c}))^{p}.')


BODY=material('Построй собственный алгебраический переход: для делимости предъяви целый свидетель, для неравенства — точный сертификат неотрицательности.',
    ('Математическая индукция требует базы и перехода от произвольного допустимого n к n+1. Проверка ста индексов не доказывает общий переход.',
     'Делимость T_n на целое m≠0 означает T_n=m·k для некоторого целого k. В переходе нужно вывести T_(n+1)=m·K и обосновать целочисленность K. Свидетель может быть любым целым, включая отрицательный и нулевой.',
     'В классе a^n−b^n обозначения u=a^n,v=b^n превращают показательную часть шага в полином: T_(n+1)=a·u−b·v. Гипотеза u−v=(a−b)k даёт u=v+(a−b)k и следующий свидетель a·k+v.',
     'Для a^(2n+1)+b^(2n+1) модуль a+b, u=a^(2n+1),v=b^(2n+1). Следующий шаг равен a²u+b²v. Из u+v=(a+b)k получаем свидетель a²k+(b−a)v; все коэффициенты целые.',
     'Для a^n≥F(n), a>0, предположение даёт a^(n+1)≥a·F(n). Достаточно доказать a·F(n)−F(n+1)≥0 для всех n≥n₀. Неравенство не заменяется равенством: из предположения получаем нижнюю оценку.',
     'Ненулевая разность может быть неотрицательной. После n=n₀+t, t≥0, полином с неотрицательными рациональными коэффициентами неотрицателен во всей области. Это достаточный проверяемый сертификат, а не критерий всех возможных неотрицательных полиномов.',
     'В полях делимости разрешены u,v,k, в полиномиальных неравенствах x означает n. Только в последнем поле x означает неотрицательный сдвиг t=n−n₀. Переменные в знаменателях запрещены, чтобы не терять область доказательства.',
     'Границы инструмента: проверяются заявленные классы степенных последовательностей и полиномиальных нижних границ, а не произвольный текст доказательства и не самостоятельно выбранная теорема любой формы. Существующая практика полиномиальных сумм и рекурсий дополняет эти классы.'),
    (('Докажи: 3^n−1 делится на2 при n≥1.','База: 3−1=2·1. Предположим u−v=2k при u=3^n,v=1.','Следующий числитель 3u−v. Подстановка u=v+2k даёт 3(v+2k)−v=2(3k+v).','Новый свидетель 3k+v целый; база и общий переход завершают индукцию.'),
     ('Докажи: 2^(2n+1)+1 делится на3 при n≥0.','База n=0: 2+1=3. Гипотеза u+v=3k при u=2^(2n+1),v=1.','Следующий числитель 4u+v=4(3k−v)+v=3(4k−v).','Свидетель 4k−v целый, даже если его запись содержит отрицательный коэффициент.'),
     ('Докажи 2^n≥n² для n≥4.','База: 16≥16. При гипотезе 2^n≥n² имеем 2^(n+1)≥2n².','Разность 2n²−(n+1)²=n²−2n−1. При n=4+t это t²+6t+7.','Все коэффициенты неотрицательны при t≥0. Значит 2n²≥(n+1)² и общий переход доказан.'),
     ('Докажи 3^n≥1+2n при n≥1.','База: 3≥3. Умножаем предположение на положительное3.','Нижняя оценка 3+6n, требуемая 1+2(n+1)=3+2n; разность4n.','При n=1+t получаем4+4t≥0 для любого t≥0, поэтому переход корректен.')),
    (('Считаю любое частное целым.','Покажи целочисленный полином-свидетель и проверь равенство числителя модулю, умноженному на него.'),
     ('При доказательстве неравенства требую нулевую разность.','Достаточно неотрицательной разности во всей области, а не тождества нулю.'),
     ('Проверяю несколько n вместо доказательства.','Нужен символический переход для произвольного n.'),
     ('В сдвинутом поле забываю изменить смысл x.','В этом поле x=t=n−n₀≥0, а не исходный индекс.')),
    (('Почему a·k+v целое?','a,k,v целые; целые замкнуты относительно сложения и умножения.'),
     ('Почему при n=n₀+t сумма c_j t^j неотрицательна, если все c_j≥0?','При t≥0 каждая степень и каждое произведение c_j t^j неотрицательны.'),
     ('Доказывает ли отрицательный коэффициент полинома, что сам полином отрицателен?','Нет. Выбранный сертификат только достаточный; неподходящая форма не опровергает математическое утверждение.')))

TOPICS=[{'id':TOPIC_ID,'grade':9,'section':'Последовательности и доказательства','title':'Индукция: делимость и неравенства',
         'description':BODY['intro'],'formula':'','lesson':BODY,'order':460,'sat':'','satReady':False,
         'prerequisites':['g9-induction','g9-authored-polynomial-induction']}]
FAMILIES={TOPIC_ID:(power_difference,odd_power_sum,exponential_linear,exponential_square,exponential_cube,exponential_shifted_power)}
LEVELS_BY_TOPIC={TOPIC_ID:('hard','hard','hard','hard','hard','hard')}
GOAL_EVIDENCE=[{'subject':'algebra','code':'9.2.3.3','topic':TOPIC_ID,'status':'F',
    'evidence':'Самостоятельно вводятся база, предположение и общий переход для полиномиальных сумм/рекурсий, делимости с целым свидетелем и показательно-полиномиальных неравенств. Проверяются точные подстановки, связь P(n) с P(n+1), целочисленность свидетеля и достаточный сертификат неотрицательности во всей области. Независимые проверки и браузерная сдача делимости/неравенства пройдены. Конечные числовые пробы не заменяют доказательство; язык ограничен заявленными классами, произвольный естественный текст не распознаётся.'}]
