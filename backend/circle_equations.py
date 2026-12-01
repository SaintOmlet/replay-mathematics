"""Exact, bounded checks for equations of real nondegenerate circles.

Only polynomial equations in x and y are accepted. The expression tree is
checked before normalization so cancellation cannot discard domain holes.
"""
from fractions import Fraction

from .expressions import Expression, add
from .grading import AnswerError


MAX_LENGTH = 512
ZERO = (0, 0)
X_SQUARED = (2, 0)
Y_SQUARED = (0, 2)
ALLOWED_POWERS = {ZERO, (1, 0), (0, 1), X_SQUARED, Y_SQUARED}


def _contains_variable(node):
    if node[0] == "variable":
        return True
    if node[0] == "number":
        return False
    return any(_contains_variable(child) for child in node[1:])


def _polynomial_syntax(expression, node):
    operation = node[0]
    if operation in ("number", "variable"):
        return True
    if operation == "neg":
        return _polynomial_syntax(expression, node[1])
    if operation == "/" and _contains_variable(node[2]):
        return False
    if operation == "^":
        # Variable exponents, even ones which cancel, are outside this input
        # format. A variable base to power zero would lose its school-domain
        # exclusion at zero, just like a cancelled variable denominator.
        if _contains_variable(node[2]):
            return False
        numerator, denominator = expression.evaluate(node[2])
        exponent = numerator.get(ZERO, Fraction(0)) / denominator[ZERO]
        if exponent <= 0 and _contains_variable(node[1]):
            return False
    return all(_polynomial_syntax(expression, child) for child in node[1:])


def _side(raw):
    expression = Expression(raw, variables=["x", "y"])
    if not _polynomial_syntax(expression, expression.tree):
        return None
    numerator, denominator = expression.value
    if set(denominator) != {ZERO} or not denominator[ZERO]:
        return None
    return {power: coefficient / denominator[ZERO]
            for power, coefficient in numerator.items()}


def _normalized(raw):
    if not isinstance(raw, str) or not raw.strip() or len(raw) > MAX_LENGTH:
        raise AnswerError("Введи полное уравнение окружности длиной до 512 знаков.")
    if raw.count("=") != 1:
        raise AnswerError("Запиши обе части уравнения с одним знаком =.")
    first, second = raw.split("=")
    left, right = _side(first), _side(second)
    if left is None or right is None:
        return None
    polynomial = add(left, {power: -coefficient for power, coefficient in right.items()})
    coefficient = polynomial.get(X_SQUARED, Fraction(0))
    if (not coefficient or polynomial.get(Y_SQUARED) != coefficient
            or set(polynomial) - ALLOWED_POWERS):
        return None
    normalized = {power: value / coefficient for power, value in polynomial.items()}
    linear_x = normalized.get((1, 0), Fraction(0))
    linear_y = normalized.get((0, 1), Fraction(0))
    radius_squared = (linear_x * linear_x + linear_y * linear_y) / 4 - normalized.get(ZERO, Fraction(0))
    return normalized if radius_squared > 0 else None


def matches(raw, response, target):
    """Accept precisely the target circle, allowing scaling and reversed sides.

    ``response`` shares the grader protocol; this format always uses x and y.
    Malformed/overlarge input raises AnswerError. Validly parsed equations
    which describe a different locus, or introduce domain holes, return False.
    """
    if raw is None:
        return False
    actual = _normalized(raw)
    if actual is None:
        return False
    expected = _normalized(target)
    return expected is not None and actual == expected


def describe(raw, response=None):
    """Return plain answer text; callers must render it as text, not markup."""
    return raw.strip() if isinstance(raw, str) else ""
