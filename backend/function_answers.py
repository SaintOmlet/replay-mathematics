"""Bounded exact composite answers for function concepts and representations.

All submitted fields are parsed before any comparison. Each expression is a
polynomial in x with its original syntax checked for hidden domain exclusions.
"""
import json
from fractions import Fraction

from .expressions import Expression
from .grading import AnswerError, parse_number
from .solution_sets import parse_roots, parse_intervals, format_roots, format_intervals


MAX_LENGTH = 512
MAX_FIELD_LENGTH = 160
KINDS = {"number", "expression", "roots", "interval_set", "choice"}
ZERO = (0,)


def _unique_object(pairs):
    result = {}
    for name, value in pairs:
        if name in result:
            raise AnswerError("В ответе не должно быть повторяющихся полей.")
        result[name] = value
    return result


def _fields(response):
    fields = response.get("fields") if isinstance(response, dict) else None
    if not isinstance(fields, list) or not 1 <= len(fields) <= 12:
        raise AnswerError("Неизвестный состав полей ответа о функции.")
    names = set()
    for field in fields:
        if (not isinstance(field, dict) or not isinstance(field.get("key"), str)
                or not 1 <= len(field["key"]) <= 32 or field["key"] in names
                or field.get("kind") not in KINDS
                or not isinstance(field.get("label"), str)):
            raise AnswerError("Неизвестный формат поля ответа о функции.")
        names.add(field["key"])
        if field["kind"] == "choice":
            options = field.get("options")
            if not isinstance(options, list) or not 1 <= len(options) <= 32:
                raise AnswerError("Не заданы варианты выбора.")
            values = set()
            for option in options:
                if (not isinstance(option, dict) or not isinstance(option.get("value"), str)
                        or not option["value"] or len(option["value"]) > MAX_FIELD_LENGTH
                        or option["value"] in values or not isinstance(option.get("label"), str)):
                    raise AnswerError("Некорректные варианты выбора.")
                values.add(option["value"])
    return fields


def _decode(raw, fields):
    if not isinstance(raw, str) or not raw.strip() or len(raw) > MAX_LENGTH:
        raise AnswerError("Заполни все поля ответа; общий размер — до 512 знаков.")
    try:
        value = json.loads(raw, object_pairs_hook=_unique_object)
    except (ValueError, RecursionError):
        raise AnswerError("Не удалось прочитать поля ответа. Проверь ввод и повтори отправку.") from None
    if not isinstance(value, dict) or set(value) != {field["key"] for field in fields}:
        raise AnswerError("Нужно заполнить все заданные поля без лишних полей.")
    for text in value.values():
        if not isinstance(text, str) or not text.strip() or len(text) > MAX_FIELD_LENGTH:
            raise AnswerError("Каждое поле должно содержать ответ длиной до 160 знаков.")
    return value


def _has_variable(node):
    if node[0] == "variable":
        return True
    if node[0] == "number":
        return False
    return any(_has_variable(child) for child in node[1:])


def _check_polynomial_tree(expression, node):
    operation = node[0]
    if operation in ("number", "variable"):
        return
    if operation == "/" and _has_variable(node[2]):
        raise AnswerError("В формуле этого задания переменная не должна стоять в знаменателе.")
    if operation == "^":
        if _has_variable(node[2]):
            raise AnswerError("В формуле нужен постоянный целый показатель степени.")
        numerator, denominator = expression.evaluate(node[2])
        exponent = numerator.get(ZERO, Fraction(0)) / denominator[ZERO]
        if exponent <= 0 and _has_variable(node[1]):
            raise AnswerError("Для переменного основания используй положительную степень.")
    for child in node[1:]:
        _check_polynomial_tree(expression, child)


def _polynomial(raw):
    expression = Expression(raw, variables=["x"])
    _check_polynomial_tree(expression, expression.tree)
    numerator, denominator = expression.value
    if set(denominator) != {ZERO} or not denominator[ZERO]:
        raise AnswerError("Введи многочлен от x без переменного знаменателя.")
    return {power: coefficient / denominator[ZERO] for power, coefficient in numerator.items()}


def _parse_all(raw, fields):
    values = _decode(raw, fields)
    parsed = {}
    for field in fields:
        name, kind = field["key"], field["kind"]
        text = values[name].strip()
        if kind == "number":
            value = parse_number(text)
            if value is None:
                raise AnswerError("Укажи число или точную дробь в поле «" + field["label"] + "».")
        elif kind == "expression":
            value = _polynomial(text)
        elif kind == "roots":
            value = parse_roots(text)
        elif kind == "interval_set":
            value = parse_intervals(text)
        else:
            if text not in {option["value"] for option in field["options"]}:
                raise AnswerError("Выбери один из заданных вариантов в поле «" + field["label"] + "».")
            value = text
        parsed[name] = value
    return values, parsed


def matches(raw, response, target):
    if raw is None:
        return False
    fields = _fields(response)
    _, actual = _parse_all(raw, fields)
    _, expected = _parse_all(target, fields)
    return actual == expected


def describe(raw, response):
    """Render valid answer values as plain text; damaged saved data stays safe."""
    if raw is None:
        return "—"
    try:
        fields = _fields(response)
        values, parsed = _parse_all(raw, fields)
        result = []
        for field in fields:
            name, kind = field["key"], field["kind"]
            value = parsed[name]
            if kind == "choice":
                text = next(option["label"] for option in field["options"] if option["value"] == value)
            elif kind == "interval_set":
                text = format_intervals(value)
            elif kind == "roots":
                text = format_roots(value)
            elif kind == "number":
                text = str(value)
            else:
                text = values[name].strip()
            result.append(field["label"] + ": " + text)
        return "; ".join(result)
    except (AnswerError, TypeError, ValueError, KeyError, OverflowError):
        return "—"
