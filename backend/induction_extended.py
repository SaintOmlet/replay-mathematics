"""Student-authored induction certificates for divisibility and inequalities.

This is a bounded formal language. Integer witnesses are checked as exact
polynomial substitutions; inequality steps use an explicit nonnegative-basis
certificate on n=n0+t, t>=0. Finite numerical trials never prove the step.
"""
import json
from fractions import Fraction as Q

from .expressions import Expression, add, multiply, power, clean
from .grading import AnswerError, parse_number
from .induction_answers import at, shift


MAX_LENGTH=4096
MAX_FIELD=160


def fail(text='Некорректный сертификат математической индукции.'):
    raise AnswerError(text)


def _variable(node):
    if node[0]=='variable':return True
    if node[0]=='number':return False
    return any(_variable(child) for child in node[1:])


def polynomial(raw,variables):
    expression=Expression(raw,variables);zero=(0,)*len(variables)
    def check(node):
        if node[0] in ('number','variable'):return
        if node[0]=='/' and _variable(node[2]):fail('В доказательстве нельзя сокращать переменный знаменатель и терять область.')
        if node[0]=='^':
            if _variable(node[2]):fail('В полиномиальном шаге нужен постоянный показатель.')
            numerator,denominator=expression.evaluate(node[2]);exponent=numerator.get(zero,Q(0))/denominator[zero]
            if exponent<=0 and _variable(node[1]):fail('Неположительные степени переменного основания в сертификате не допускаются.')
        for child in node[1:]:check(child)
    check(expression.tree)
    numerator,denominator=expression.value
    if set(denominator)!={zero}:fail('Шаг должен быть многочленом, а не рациональной функцией.')
    return {degree:coefficient/denominator[zero] for degree,coefficient in numerator.items()}


def equation(raw,variables):
    if raw.count('=')!=1:fail('В гипотезе запиши одно полное равенство со знаком =.')
    left,right=raw.split('=');value=add(polynomial(left,variables),{p:-c for p,c in polynomial(right,variables).items()})
    if not value:return ()
    pivot=value[sorted(value)[0]]
    return tuple(sorted((p,c/pivot) for p,c in value.items()))


def _unique(pairs):
    result={}
    for key,value in pairs:
        if key in result:fail('Поля сертификата нельзя повторять.')
        result[key]=value
    return result


def parse(raw,response):
    if not isinstance(raw,str) or not raw.strip() or len(raw)>MAX_LENGTH:fail('Заполни сертификат длиной до 4096 знаков.')
    fields=response.get('fields')
    if not isinstance(fields,list) or not 1<=len(fields)<=12:fail('Не задан состав полей сертификата.')
    if any(not isinstance(f,dict) or not isinstance(f.get('key'),str) or not isinstance(f.get('label'),str) for f in fields):fail()
    keys=[f['key'] for f in fields]
    if len(set(keys))!=len(keys):fail('В шаблоне повторены поля.')
    try:text=json.loads(raw,object_pairs_hook=_unique)
    except (ValueError,RecursionError):fail('Не удалось прочитать поля сертификата.')
    if not isinstance(text,dict) or set(text)!=set(keys) or any(not isinstance(v,str) or not v.strip() or len(v)>MAX_FIELD for v in text.values()):fail('Нужны все текстовые поля без лишних; каждое до 160 знаков.')
    parsed={}
    for field in fields:
        value=text[field['key']];kind=field.get('kind');variables=field.get('variables',['x'])
        if variables not in (['x'],['u','v','k']):fail('Неизвестные переменные сертификата.')
        if kind=='number':
            result=parse_number(value)
            if result is None:fail('В числовом поле нужна точная величина.')
        elif kind=='expression':result=polynomial(value,variables)
        elif kind=='equation':result=equation(value,variables)
        elif kind=='choice':
            options=field.get('options',[])
            if not isinstance(options,list) or value not in {item['value'] for item in options}:fail('Выбери один из предусмотренных вариантов обоснования.')
            result=value
        else:fail('Неизвестный тип шага сертификата.')
        parsed[field['key']]=result
    return text,parsed


def _integer(value,name,lower,upper):
    value=parse_number(str(value))
    if value is None or value.denominator!=1 or not lower<=value<=upper:fail('Недопустимый параметр '+name+'.')
    return int(value)


def _substitute_u(poly,replacement):
    one={(0,0,0):Q(1)};result={}
    for (du,dv,dk),coefficient in poly.items():
        term=multiply(power(replacement,du,one),{(0,dv,dk):coefficient})
        result=add(result,term)
    return clean(result)


def _divisibility(values,given):
    a=_integer(given['a'],'a',1,200);b=_integer(given['b'],'b',1,200)
    mode=given.get('pattern')
    if mode=='difference':
        if a<=b:fail('Для разности нужен положительный модуль a−b.')
        start=1;modulus=a-b;hypothesis=f'u-v={modulus}*k'
        next_left={(1,0,0):Q(a),(0,1,0):Q(-b)}
        replacement={(0,1,0):Q(1),(0,0,1):Q(modulus)}
        witness={(0,0,1):Q(a),(0,1,0):Q(1)}
    elif mode=='odd_sum':
        start=0;modulus=a+b;hypothesis=f'u+v={modulus}*k'
        next_left={(1,0,0):Q(a*a),(0,1,0):Q(b*b)}
        replacement={(0,1,0):Q(-1),(0,0,1):Q(modulus)}
        witness={(0,0,1):Q(a*a),(0,1,0):Q(b-a)}
        witness={p:c for p,c in witness.items() if c}
    else:fail('Неизвестный класс доказательства делимости.')
    substituted=_substitute_u(next_left,replacement)
    expected_hypothesis=equation(hypothesis,['u','v','k'])
    return (values['n0']==start and values['baseLeft']==modulus and values['baseQuotient']==1
            and values['hypothesis']==expected_hypothesis and values['nextLeft']==next_left
            and values['substitution']==substituted and values['nextWitness']==witness
            and all(c.denominator==1 for c in values['nextWitness'].values())
            and values['integerReason']=='integer_polynomial' and values['scope']=='all')


def _inequality(text,values,given):
    a=_integer(given['a'],'a',2,200);start=_integer(given['start'],'n0',1,40)
    claim=polynomial(given['claim'],['x'])
    if not claim or not 1<=max(degree[0] for degree in claim)<=4:fail('В этом классе нужен непостоянный полином степени до 4.')
    lower={p:a*c for p,c in claim.items()};next_claim=shift(claim)
    gap=add(lower,{p:-c for p,c in next_claim.items()});shifted=shift(gap,start)
    base_left=Q(a**start);base_right=at(claim,start)
    if Expression(text['lowerBound'],['x']).expanded() is None:return False
    return (base_left>=base_right and all(c>=0 for c in shifted.values())
            and values['n0']==start and values['baseLeft']==base_left and values['baseRight']==base_right
            and values['hypothesis']==claim and values['multiplier']==a
            and values['lowerBound']==lower and values['nextClaim']==next_claim
            and values['gap']==gap and values['shiftedGap']==shifted
            and all(c>=0 for c in values['shiftedGap'].values())
            and values['rule']=='positive_multiply' and values['scope']=='all')


def matches(raw,response,target=None):
    if raw is None:return False
    text,values=parse(raw,response);given=response.get('given',{})
    if given.get('mode')=='divisibility':return _divisibility(values,given)
    if given.get('mode')=='inequality':return _inequality(text,values,given)
    fail('Неизвестный класс доказательства индукцией.')


def describe(raw,response):
    if raw is None:return '—'
    try:
        text,_=parse(raw,response)
        return '; '.join(field['label']+': '+(next(option['label'] for option in field['options'] if option['value']==text[field['key']]) if field['kind']=='choice' else text[field['key']]) for field in response['fields'])
    except (AnswerError,ValueError,TypeError,KeyError):return '—'
