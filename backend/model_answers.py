"""Exact text-model certificates: each source relation and its physical domain."""
from fractions import Fraction as Q
from itertools import permutations
from .expressions import Expression,polynomial_syntax
from .function_answers import _fields,_decode,_parse_all
from .grading import AnswerError


def polynomial(raw,variables):
    expression=Expression(raw,variables)
    if not polynomial_syntax(expression):
        raise AnswerError('В этой форме модель вводится многочленом: переменные знаменатели и исключённые точки не допускаются.')
    numerator,denominator=expression.value
    zero=(0,)*len(variables)
    if set(denominator)!={zero}:raise AnswerError('Перенеси все члены влево и освободи модель от переменных знаменателей; справа уже стоит 0.')
    return {power:c/denominator[zero] for power,c in numerator.items()}


def scale(actual,expected):
    if not actual or set(actual)!=set(expected):return None
    key=next(iter(expected));ratio=actual[key]/expected[key]
    return ratio if ratio and all(actual[k]==ratio*expected[k] for k in expected) else None


def parse(raw,response):
    fields=_fields(response);values=_decode(raw,fields)
    expressions=[f for f in fields if f['kind']=='expression']
    other=[f for f in fields if f['kind']!='expression']
    import json
    _,parsed=_parse_all(json.dumps({f['key']:values[f['key']] for f in other}),other)
    for field in expressions:parsed[field['key']]=polynomial(values[field['key']],response['variables'])
    return values,parsed


def matches(raw,response,target):
    if raw is None:return False
    _,actual=parse(raw,response);_,expected=parse(target,response)
    equations=response['equations']
    excluded=set(equations)|({'relation'} if response.get('inequality') else set())
    if any(actual[key]!=expected[key] for key in actual if key not in excluded):return False
    if response.get('inequality'):
        ratio=scale(actual[equations[0]],expected[equations[0]])
        if ratio is None:return False
        opposite={'le':'ge','ge':'le','lt':'gt','gt':'lt'}
        relation=expected['relation'] if ratio>0 else opposite[expected['relation']]
        return actual['relation']==relation
    return any(all(scale(actual[a],expected[b]) is not None for a,b in zip(equations,order))
               for order in permutations(equations))


def describe(raw,response):
    try:
        values,_=parse(raw,response)
        result=[]
        for field in response['fields']:
            text=values[field['key']]
            if field['kind']=='expression':text+=' = 0' if not response.get('inequality') else ' (левая часть)'
            if field['kind']=='choice':text=next(o['label'] for o in field['options'] if o['value']==text)
            result.append(field['label']+': '+text)
        return '; '.join(result)
    except (AnswerError,ValueError,TypeError,KeyError):return '—'
