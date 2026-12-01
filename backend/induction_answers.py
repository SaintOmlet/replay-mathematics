"""Exact certificates for polynomial identities proved by induction.

Each step is authored by the student. Checking is symbolic over Q[x], never
sampling finitely many indices as a substitute for the induction step.
"""
import math
from fractions import Fraction as Q
from .expressions import Expression, add, clean
from .function_answers import _fields, _parse_all, _polynomial, describe
from .grading import AnswerError, parse_number


def shift(poly, amount=1):
    result={}
    for (degree,),coefficient in poly.items():
        for k in range(degree+1):
            key=(k,)
            result[key]=result.get(key,Q(0))+coefficient*math.comb(degree,k)*amount**(degree-k)
    return clean(result)


def at(poly, value):
    return sum((coefficient*value**degree for (degree,),coefficient in poly.items()),Q(0))


def matches(raw, response, target=None):
    fields=_fields(response)
    text,value=_parse_all(raw,fields)
    given=response['given']
    start=parse_number(given['start'])
    term,closed=_polynomial(given['term']),_polynomial(given['closed'])
    left=at(term,start) if given['mode']=='sum' else parse_number(given['baseValue'])
    right=at(closed,start)
    next_term=shift(term) if given['mode']=='sum' else term
    unfolded=add(closed,next_term)
    next_claim=shift(closed)
    difference=add(unfolded,{key:-v for key,v in next_claim.items()})
    # An expanded line is required in addition to the independently entered
    # next claim, so copying the factored claim does not replace the work.
    if Expression(text['unfolded'],['x']).expanded() is None:
        return False
    return (left==right and not difference and value['n0']==start
            and value['baseLeft']==left and value['baseRight']==right
            and value['hypothesis']==closed and value['nextTerm']==next_term
            and value['unfolded']==unfolded and value['nextClaim']==next_claim
            and value['difference']==difference and value['scope']=='all'
            and value['principle']=='induction')
