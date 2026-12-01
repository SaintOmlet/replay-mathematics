"""Exact rational identities with separately preserved, bounded original domains."""

import json
from fractions import Fraction as Q
from math import gcd,isqrt,lcm

from .expressions import Expression,matches as expression_matches
from .grading import AnswerError
from .solution_sets import parse_roots,format_roots

LIMIT_MESSAGE="Проверка ОДЗ поддерживает многочлены от x степени до 4 с рациональными действительными корнями; запиши знаменатели проще или в линейных множителях."


def dense(polynomial):
    result={}
    for power,value in polynomial.items():
        if len(power)!=1:raise AnswerError("Для проверки ОДЗ допустима только переменная x.")
        if value:result[power[0]]=Q(value)
    return result


def trim(values):
    result=list(values)
    while result and not result[-1]:result.pop()
    return result


def remainder(a,b):
    a,b=trim(a),trim(b)
    if not b:raise AnswerError("Деление на нулевой многочлен запрещено.")
    while len(a)>=len(b):
        coefficient=a[-1]/b[-1];offset=len(a)-len(b)
        for index,value in enumerate(b):a[index+offset]-=coefficient*value
        a=trim(a)
    return a


def polynomial_gcd(a,b):
    a,b=trim(a),trim(b)
    while b:a,b=b,remainder(a,b)
    return [value/a[-1] for value in a] if a else []


def divisors(value):
    value=abs(value)
    if value>1000000:raise AnswerError(LIMIT_MESSAGE)
    result=set()
    for candidate in range(1,isqrt(value)+1):
        if value%candidate==0:result.update((candidate,value//candidate))
    return result


def rational_zeros(polynomial):
    """Find all real zeros exactly or explicitly reject unsupported factors."""
    coefficients=dense(polynomial)
    if not coefficients:raise AnswerError("В знаменателе или основании запрещённой степени получилось тождественно нулевое выражение.")
    degree=max(coefficients)
    if degree>4:raise AnswerError(LIMIT_MESSAGE)
    values=trim([coefficients.get(index,Q(0)) for index in range(degree+1)])
    result=set()
    while len(values)>1:
        if not values[0]:result.add(Q(0));values=values[1:];continue
        degree=len(values)-1
        if degree==1:result.add(-values[0]/values[1]);break
        if degree==2:
            c,b,a=values;discriminant=b*b-4*a*c
            if discriminant<0:break
            numerator,denominator=isqrt(discriminant.numerator),isqrt(discriminant.denominator)
            if numerator*numerator!=discriminant.numerator or denominator*denominator!=discriminant.denominator:
                raise AnswerError(LIMIT_MESSAGE)
            root=Q(numerator,denominator)
            result.update(((-b-root)/(2*a),(-b+root)/(2*a)));break
        scale=lcm(*(value.denominator for value in values))
        integers=[int(value*scale) for value in values]
        common=gcd(*integers);integers=[value//common for value in integers]
        numerators,denominators=divisors(integers[0]),divisors(integers[-1])
        if len(numerators)*len(denominators)>4096:raise AnswerError(LIMIT_MESSAGE)
        candidates=sorted({Q(sign*a,b) for a in numerators for b in denominators for sign in (-1,1)})
        root=None
        for candidate in candidates:
            value=Q(0)
            for coefficient in reversed(values):value=value*candidate+coefficient
            if not value:root=candidate;break
        if root is None:raise AnswerError(LIMIT_MESSAGE)
        result.add(root)
        quotient=[values[-1]]
        for coefficient in reversed(values[1:-1]):quotient.append(coefficient+root*quotient[-1])
        values=trim(list(reversed(quotient)))
    return result


def restrictions(raw):
    expression=Expression(raw,["x"])
    excluded=set()
    def visit(node):
        operation=node[0]
        if operation in ("number","variable"):return
        for child in node[1:]:visit(child)
        if operation=="/":
            numerator,_=expression.evaluate(node[2]);excluded.update(rational_zeros(numerator))
        elif operation=="^":
            numerator,denominator=expression.evaluate(node[2])
            if set(numerator)-{expression.zero} or set(denominator)-{expression.zero}:
                raise AnswerError("Показатель степени должен быть постоянным целым числом.")
            exponent=numerator.get(expression.zero,Q(0))/denominator[expression.zero]
            if exponent<=0:
                numerator,_=expression.evaluate(node[1]);excluded.update(rational_zeros(numerator))
    visit(expression.tree)
    return expression,excluded


def _unique(pairs):
    result=dict(pairs)
    if len(result)!=len(pairs):raise AnswerError("Поля ответа не должны повторяться.")
    return result


def decode(raw,response):
    if not isinstance(raw,str) or not raw.strip() or len(raw)>512:raise AnswerError("Заполни все поля: выражения и полный набор запрещённых x; общий размер до 512 знаков.")
    fields=response.get("fields") if isinstance(response,dict) else None
    if not isinstance(fields,list) or not 2<=len(fields)<=8:raise AnswerError("Неизвестный состав алгебраического ответа.")
    names=set()
    for field in fields:
        if (not isinstance(field,dict) or not isinstance(field.get("key"),str) or not 1<=len(field["key"])<=32
            or field["key"] in names or field.get("kind") not in ("expression","roots") or not isinstance(field.get("label"),str)):
            raise AnswerError("Неизвестный формат алгебраического поля.")
        names.add(field["key"])
        if field["kind"]=="expression" and field.get("variables",["x"])!=["x"]:
            raise AnswerError("В этой алгебраической задаче допустима только переменная x.")
        if field["kind"]=="expression" and field.get("form","any") not in ("any","reduced","expanded","monomial","factored"):
            raise AnswerError("Неизвестная требуемая форма выражения.")
    if "excluded" not in names or next(field for field in fields if field["key"]=="excluded")["kind"]!="roots":
        raise AnswerError("Нужно поле полного набора запрещённых x.")
    try:values=json.loads(raw,object_pairs_hook=_unique)
    except (ValueError,RecursionError):raise AnswerError("Не удалось прочитать поля ответа.") from None
    if not isinstance(values,dict) or set(values)!=names or any(not isinstance(v,str) or not v.strip() or len(v)>384 for v in values.values()):
        raise AnswerError("Заполни все заданные поля без пропусков и лишних значений.")
    expressions={};root_sets={}
    for field in fields:
        name=field["key"]
        if field["kind"]=="roots":root_sets[name]=set(parse_roots(values[name]))
        else:expressions[name]=restrictions(values[name])
    return fields,values,expressions,root_sets


def reduced(expression):
    numerator,denominator=expression.value
    a,b=dense(numerator),dense(denominator)
    aa=[a.get(index,Q(0)) for index in range(max(a,default=0)+1)]
    bb=[b.get(index,Q(0)) for index in range(max(b,default=0)+1)]
    return len(polynomial_gcd(aa,bb))<=1


def matches(raw,response,target):
    if raw is None:return False
    fields,actual,expressions,roots=decode(raw,response)
    _,expected,expected_expressions,expected_roots=decode(target,response)
    allowed=expected_roots["excluded"]
    if roots!=expected_roots:return False
    for field in fields:
        name=field["key"]
        if field["kind"]!="expression":continue
        expression,excluded=expressions[name]
        if not excluded<=allowed:return False
        if not expected_expressions[name][1]<=allowed:raise AnswerError("Несогласованы исходные ограничения задания.")
        form=field.get("form","any")
        if not expression_matches(actual[name],{**field,"form":"any" if form=="reduced" else form},expected[name]):return False
        if form=="reduced" and not reduced(expression):return False
    return True


def describe(raw,response):
    if raw is None:return "—"
    try:
        fields,values,_,roots=decode(raw,response)
        return "; ".join(field["label"]+": "+(format_roots(roots[field["key"]]) if field["kind"]=="roots" else values[field["key"]]) for field in fields)
    except (AnswerError,KeyError,TypeError,ValueError):return "—"
