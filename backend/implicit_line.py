"""Exact authored coefficients for a line through two distinct rational points."""
from fractions import Fraction as Q

from .function_answers import _decode, _fields
from .grading import AnswerError, parse_number


def decode(raw, response):
    fields = _fields(response)
    if {field['key'] for field in fields} != {'a', 'b', 'c'} or any(field['kind'] != 'number' for field in fields):
        raise AnswerError('Нужны три числовых коэффициента a, b, c.')
    text = _decode(raw, fields)
    values = {}
    for key in ('a', 'b', 'c'):
        value = parse_number(text[key])
        if value is None:
            raise AnswerError('Введи точное число или дробь для каждого коэффициента.')
        values[key] = value
    return values


def matches(raw, response, target=None):
    if raw is None:
        return False
    values = decode(raw, response)
    a, b, c = (values[key] for key in ('a', 'b', 'c'))
    if a == b == 0:
        return False
    source = response.get('source', {})
    try:
        first, second = (tuple(Q(value) for value in source[key]) for key in ('P', 'Q'))
    except (KeyError, TypeError, ValueError, ZeroDivisionError):
        raise AnswerError('Не удалось прочитать две исходные точки.') from None
    if len(first) != 2 or len(second) != 2 or first == second:
        raise AnswerError('Прямую должны задавать две различные точки.')
    return all(a*x+b*y+c == 0 for x, y in (first, second))


def describe(raw, response):
    try:
        values = decode(raw, response)
        return f"({values['a']})·x+({values['b']})·y+({values['c']})=0"
    except (AnswerError, ValueError, TypeError):
        return '—'
