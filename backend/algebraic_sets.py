"""Exact bounded sets with multiquadratic endpoints and separate infinities."""
from enum import Enum
from functools import cmp_to_key
from fractions import Fraction
import re

from . import exact_radicals as exact
from .grading import AnswerError


class Infinity(Enum):
    NEGATIVE = -1
    POSITIVE = 1


NEGATIVE_INFINITY = Infinity.NEGATIVE
POSITIVE_INFINITY = Infinity.POSITIVE
MAX_LENGTH = 512
MAX_ENDPOINT_LENGTH = 160
MAX_COMPONENTS = 16
EMPTY_NAMES = {"∅", "{}", "empty", "нет", "нет решений", "пусто"}
REAL_NAMES = {"r", "ℝ", "все действительные", "все числа"}


def finite(value):
    if isinstance(value, exact.ExactRadical):
        return value
    if isinstance(value, str):
        return exact.parse(value)
    if type(value) is int or isinstance(value, Fraction):
        return exact.rational(value)
    raise AnswerError("Конечная граница должна быть точным числом или выражением с корнями.")


def compare_endpoints(first, second):
    if isinstance(first, Infinity):
        if isinstance(second, Infinity):
            return (first.value > second.value) - (first.value < second.value)
        finite(second)
        return first.value
    if isinstance(second, Infinity):
        finite(first)
        return -second.value
    return exact.compare(finite(first), finite(second))


def _text(raw):
    if not isinstance(raw, str) or not raw.strip() or len(raw) > MAX_LENGTH:
        raise AnswerError("Введи всё множество решений длиной до 512 знаков.")
    return raw.strip().replace("−", "-").replace("–", "-")


def _number(raw):
    if not raw.strip() or len(raw) > MAX_ENDPOINT_LENGTH:
        raise AnswerError("Запиши каждый корень или границу длиной до 160 знаков.")
    return exact.parse(raw)


def parse_roots(raw):
    text = _text(raw)
    if text.casefold() in EMPTY_NAMES:
        return ()
    if text.startswith("{") and text.endswith("}"):
        text = text[1:-1]
    parts = text.split(";")
    if len(parts) > MAX_COMPONENTS:
        raise AnswerError("В ответе допускается до 16 отдельных корней.")
    values = [_number(part.strip()) for part in parts]
    if len(set(values)) != len(values):
        raise AnswerError("Каждый различный корень укажи один раз; равносильные записи не повторяй.")
    return tuple(sorted(values, key=cmp_to_key(exact.compare)))


def endpoint(raw):
    text = raw.strip().casefold().replace("∞", "inf")
    if text == "-inf":
        return NEGATIVE_INFINITY
    if text in ("inf", "+inf"):
        return POSITIVE_INFINITY
    return _number(raw.strip())


def _interval_order(first, second):
    comparison = compare_endpoints(first[0], second[0])
    if comparison:
        return comparison
    if first[2] != second[2]:
        return -1 if first[2] else 1
    return compare_endpoints(first[1], second[1])


def normalize(intervals):
    intervals = list(intervals)
    if len(intervals) > MAX_COMPONENTS * 4:
        raise AnswerError("Слишком много промежуточных частей множества.")
    parts = []
    for item in intervals:
        if not isinstance(item, (tuple, list)) or len(item) != 4:
            raise AnswerError("Не удалось прочитать промежуток.")
        left, right, closed_left, closed_right = item
        if type(closed_left) is not bool or type(closed_right) is not bool:
            raise AnswerError("Для границ нужно явно указать включение или исключение.")
        left = left if isinstance(left, Infinity) else finite(left)
        right = right if isinstance(right, Infinity) else finite(right)
        if left == POSITIVE_INFINITY or right == NEGATIVE_INFINITY:
            raise AnswerError("Проверь порядок бесконечных границ.")
        if left == NEGATIVE_INFINITY and closed_left or right == POSITIVE_INFINITY and closed_right:
            raise AnswerError("Бесконечность не является включённой точкой. Используй круглую скобку.")
        order = compare_endpoints(left, right)
        if order > 0:
            raise AnswerError("Левая граница промежутка должна быть не больше правой.")
        if order == 0 and not (closed_left and closed_right):
            continue
        parts.append((left, right, closed_left, closed_right))
    result = []
    for left, right, closed_left, closed_right in sorted(parts, key=cmp_to_key(_interval_order)):
        if not result:
            result.append((left, right, closed_left, closed_right))
            continue
        old_left, old_right, old_closed_left, old_closed_right = result[-1]
        order = compare_endpoints(left, old_right)
        if order > 0 or order == 0 and not (closed_left or old_closed_right):
            result.append((left, right, closed_left, closed_right))
            continue
        end_order = compare_endpoints(right, old_right)
        end = right if end_order > 0 else old_right
        included = closed_right if end_order > 0 else old_closed_right
        if end_order == 0:
            included = closed_right or old_closed_right
        result[-1] = (old_left, end, old_closed_left, included)
    if len(result) > MAX_COMPONENTS:
        raise AnswerError("В ответе допускается до 16 частей множества.")
    return tuple(result)


def parse_intervals(raw):
    text = _text(raw)
    components = re.split(r"\s*(?:∪|\bunion\b|\bU\b)\s*", text, flags=re.IGNORECASE)
    if len(components) > MAX_COMPONENTS:
        raise AnswerError("В ответе слишком много промежутков.")
    result = []
    for component in components:
        component = component.strip()
        if component.casefold() in EMPTY_NAMES:
            continue
        if component.casefold() in REAL_NAMES:
            result.append((NEGATIVE_INFINITY, POSITIVE_INFINITY, False, False))
            continue
        if component.startswith("{") and component.endswith("}"):
            result.extend((value, value, True, True) for value in parse_roots(component))
            continue
        match = re.fullmatch(r"([\[(])\s*([^;]+)\s*;\s*([^;]+)\s*([\])])", component)
        if not match:
            raise AnswerError("Запиши промежутки через U, например (-inf;-sqrt(2)] U [sqrt(2);+inf).")
        result.append((endpoint(match[2]), endpoint(match[3]), match[1] == "[", match[4] == "]"))
    return normalize(result)


def contains(intervals, value):
    value = finite(value)
    return any((compare_endpoints(value, left) > 0 or closed_left and compare_endpoints(value, left) == 0)
               and (compare_endpoints(value, right) < 0 or closed_right and compare_endpoints(value, right) == 0)
               for left, right, closed_left, closed_right in intervals)


def intersect(first, second):
    result = []
    for left_a, right_a, cl_a, cr_a in first:
        for left_b, right_b, cl_b, cr_b in second:
            left = left_a if compare_endpoints(left_a, left_b) >= 0 else left_b
            right = right_a if compare_endpoints(right_a, right_b) <= 0 else right_b
            order = compare_endpoints(left, right)
            if order > 0:
                continue
            cl = (left != left_a or cl_a) and (left != left_b or cl_b)
            cr = (right != right_a or cr_a) and (right != right_b or cr_b)
            if order < 0 or cl and cr:
                result.append((left, right, cl, cr))
    return normalize(result)


def union(first, second):
    return normalize(tuple(first) + tuple(second))


def subtract_points(intervals, points):
    result = normalize(intervals)
    for value in sorted({finite(point) for point in points}, key=cmp_to_key(exact.compare)):
        parts = []
        for left, right, cl, cr in result:
            if not contains(((left, right, cl, cr),), value):
                parts.append((left, right, cl, cr))
            else:
                parts.extend(((left, value, cl, False), (value, right, False, cr)))
        result = normalize(parts)
    return result


def format_roots(values):
    values = sorted({finite(value) for value in values}, key=cmp_to_key(exact.compare))
    return ";".join(exact.format(value) for value in values) or "∅"


def value_text(value):
    if value == NEGATIVE_INFINITY:
        return "-inf"
    if value == POSITIVE_INFINITY:
        return "+inf"
    return exact.format(finite(value))


def format_intervals(components):
    parts = []
    for left, right, cl, cr in normalize(components):
        if left == right:
            parts.append("{" + value_text(left) + "}")
        else:
            parts.append(("[" if cl else "(") + value_text(left) + ";" + value_text(right) + ("]" if cr else ")"))
    return " U ".join(parts) or "∅"


def match(raw, response, target):
    if raw is None:
        return False
    parser = {"algebraic_roots":parse_roots, "algebraic_intervals":parse_intervals}.get(response.get("kind"))
    if parser is None:
        raise AnswerError("Неизвестный формат множества с алгебраическими границами.")
    return parser(raw) == parser(str(target))
