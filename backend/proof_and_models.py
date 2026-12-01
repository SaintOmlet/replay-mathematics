"""Student-authored polynomial induction certificates, with explicit scope."""
import json
from fractions import Fraction as Q
from .curriculum_extensions import material
from .function_answers import _polynomial
from .induction_answers import at, shift
from .expressions import add

TOPICS=[];FAMILIES={};LEVELS_BY_TOPIC={};GOAL_EVIDENCE=[];LEGACY_LESSONS={}


def formula(poly):
    return '+'.join(f'({coefficient})'+('' if degree==0 else '*x' if degree==1 else f'*x^{degree}')
                    for (degree,),coefficient in sorted(poly.items(),reverse=True)) or '0'


def number(key,label):return {'key':key,'kind':'number','label':label}
def expression(key,label):return {'key':key,'kind':'expression','label':label}


def certificate(mode,start,term,closed,prompt,base=None):
    t,c=_polynomial(term),_polynomial(closed)
    left=at(t,start) if mode=='sum' else base
    nt=shift(t) if mode=='sum' else t
    unfolding=add(c,nt)
    answer={'n0':str(start),'baseLeft':str(left),'baseRight':str(at(c,start)),
            'hypothesis':closed,'nextTerm':formula(nt),'unfolded':formula(unfolding),
            'nextClaim':formula(shift(c)),'difference':'0','scope':'all','principle':'induction'}
    given={'mode':mode,'start':str(start),'term':term,'closed':closed}
    if base is not None:given['baseValue']=str(base)
    fields=[number('n0','Начальный индекс n₀'),number('baseLeft','База: левая часть'),number('baseRight','База: правая часть'),
            expression('hypothesis','Предположение: правая часть P(n)'),expression('nextTerm','Добавляемое выражение при переходе к n+1'),
            expression('unfolded','Переход: раскрой и приведи многочлен'),expression('nextClaim','Правая часть P(n+1)'),
            expression('difference','Разность перехода и P(n+1)'),
            {'key':'scope','kind':'choice','label':'Для каких индексов получен вывод?', 'options':[
                {'value':'all','label':'Для всех целых n ≥ n₀'}, {'value':'sample','label':'Только для проверенных примеров'}, {'value':'real','label':'Для всех вещественных n'}]},
            {'key':'principle','kind':'choice','label':'Что обосновывает общий вывод?', 'options':[
                {'value':'induction','label':'База и переход от произвольного n ≥ n₀ к n+1'}, {'value':'examples','label':'Несколько совпавших значений'}, {'value':'assume','label':'Само предположение без перехода'}]}]
    return {'ru':prompt+' Докажи утверждение индукцией. В полях вместо n используй x; на каждом шаге самостоятельно запиши выражение. '
                  'В предположении вводится правая часть утверждения для n, затем добавляемый член, раскрытый переход, правая часть для n+1 и их разность. '
                  'В строке раскрытого перехода нужны приведённые одночлены; точные дроби допустимы.',
            'en':prompt,'answer':json.dumps(answer,ensure_ascii=False),'response':{'kind':'induction','fields':fields,'given':given},
            'hints':['Начни с самого малого разрешённого индекса; обе стороны базы должны совпасть.',
                     'Предположи утверждение для произвольного целого n ≥ n₀. К сумме добавляется член с индексом n+1; в рекурсии используется приращение с индексом n.',
                     'Проверь разность многочленов символически. Нулевые значения при нескольких n не заменяют тождественного нуля.'],
            'solution':[f'База n={start}: левая часть {left}, правая часть {at(c,start)}.',
                        'Предположим P(n) для произвольного n ≥ '+str(start)+': правая часть '+closed+'.',
                        'Следующий член/приращение '+formula(nt)+'; подстановка предположения и раскрытие дают '+formula(unfolding)+'.',
                        'Требуемая правая часть для n+1 равна '+formula(shift(c))+'. Разность многочленов тождественно нулевая.',
                        'По принципу математической индукции утверждение верно для каждого целого n ≥ '+str(start)+'.']}


def sum_power(i,j,power):
    a=(-1 if i%2 else 1)*(i%4+1);b=i-5;q=j-4;start=1+(i+j)%5
    term=f'{a}*(x+({q}))^{power}+({b})'
    def primitive(text):
        return {1:f'({text})*(({text})+1)/2',2:f'({text})*(({text})+1)*(2*({text})+1)/6',
                3:f'({text})^2*(({text})+1)^2/4'}[power]
    raw=f'{a}*({primitive(f"x+({q})")}-({primitive(str(start-1+q))}))+({b})*(x-({start})+1)'
    closed=formula(_polynomial(raw))
    return certificate('sum',start,term,closed,
                       f'Для каждого целого n≥{start} докажи Σ от k={start} до n выражения {term.replace("x","k")} = {closed.replace("x","n")}.')


def linear_sum(i,j):return sum_power(i,j,1)
def square_sum(i,j):return sum_power(i,j,2)
def cube_sum(i,j):return sum_power(i,j,3)


def recurrence(i,j):
    start=1+j%4;base=i-5;a=(-1 if j%2 else 1)*(i+1);b=j-4
    term=f'{a}*x+({b})'
    closed=formula(_polynomial(f'({base})+{a}*(x*(x-1)-{(start-1)*start})/2+({b})*(x-({start}))'))
    return certificate('recurrence',start,term,closed,
                       f'Последовательность задана a_{start}={base}, a_(n+1)=a_n+({term.replace("x","n")}) при целых n≥{start}. '
                       f'Докажи a_n={closed.replace("x","n")}.',Q(base))


BODY=material('Самостоятельно запиши базу, предположение и символический переход. Проверяются все выражения доказательства, а не порядок готовых фраз.',
    ('Принцип математической индукции: если P(n₀) истинно и для каждого целого n≥n₀ из P(n) следует P(n+1), то P(n) истинно для всех целых n≥n₀.',
     'Индекс n в переходе произволен. Предположение P(n) разрешается использовать только как условие этого перехода; нельзя заранее считать доказанным P(n+1).',
     'Для суммы S_n=Σ от k=p до n f(k) база равна f(p). Переход: S_(n+1)=S_n+f(n+1)=F(n)+f(n+1). Нужно доказать тождество F(n)+f(n+1)=F(n+1).',
     'Для рекурсии a_(n+1)=a_n+g(n) добавляется g(n), а не g(n+1). База берётся из заданного начального члена; замена индекса применяется только к предлагаемой формуле F.',
     'В форме x обозначает произвольный индекс n. Числа и многочлены вводятся самим учеником, равенства проверяются точно над рациональными коэффициентами. Строка раскрытия требует сумму приведённых одночленов.',
     'Проверка первых ста значений не доказывает тождество для всех n. Здесь разность многочленов проверяется по всем коэффициентам; это и есть обоснование общего перехода.',
     'Границы инструмента: проверяются полиномиальные суммы и рекурсии с рациональными коэффициентами. Доказательства неравенств, делимости и свободно сформулированных утверждений этот редактор пока не принимает.'),
    (('Докажи 1+…+n=n(n+1)/2 для n≥1.', 'База n=1: 1=1.', 'Предположим S_n=n(n+1)/2. Тогда S_(n+1)=n(n+1)/2+n+1=n²/2+3n/2+1.',
      'Правая часть (n+1)(n+2)/2 даёт тот же многочлен, разность 0. По индукции утверждение верно для всех целых n≥1.'),
     ('a₂=3, a_(n+1)=a_n+2n; докажи a_n=n(n−1)+1 для n≥2.', 'База: 3=2·1+1.',
      'Предположение a_n=n²−n+1. Переход a_(n+1)=n²−n+1+2n=n²+n+1.',
      'F(n+1)=(n+1)n+1=n²+n+1. Разность 0; база и переход дают формулу для всех целых n≥2.')),
    (('Проверяю только первые значения.', 'Нужен переход для произвольного n.'),('В рекурсии прибавляю g(n+1).','Проверь индекс в самой рекурсии.'),
     ('Просто пишу P(n+1), не связывая с P(n).','Покажи подстановку предположения и раскрытие, затем сравни с требуемой формулой.')),
    (('Что считается базой у суммы от k=3?','Равенство при n=3, где слева один член f(3).'),('Почему разность 0 доказывает переход?', 'Все коэффициенты разности равны нулю, поэтому равенство верно при любом допустимом n.')))
ID='g9-authored-polynomial-induction'
TOPICS.append({'id':ID,'grade':9,'section':'Последовательности и доказательства','title':'Индукция: собственный символический переход','description':BODY['intro'],
               'formula':'','lesson':BODY,'order':450,'sat':'','satReady':False,'prerequisites':['g9-induction']})
FAMILIES[ID]=(linear_sum,square_sum,cube_sum,recurrence)
LEVELS_BY_TOPIC[ID]=('medium','hard','hard','hard')
GOAL_EVIDENCE.append({'subject':'algebra','code':'9.2.3.3','topic':ID,'status':'P',
    'evidence':'Ученик самостоятельно вводит базу, предположение, добавляемый член, раскрытый переход, P(n+1) и тождественную разность; точный сертификат проверяется для сумм степеней и рекурсий. Доказательства делимости/неравенств и свободный выбор утверждения пока не проверяются.'})
