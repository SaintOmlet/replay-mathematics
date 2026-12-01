"""Bounded real multiquadratic arithmetic, without floats or code evaluation.

Supported values are rational linear combinations of products of positive
square roots of distinct primes. ``sqrt`` accepts a rational argument only;
general nested algebraic radicals and arbitrary algebraic numbers are outside
this format. A limit failure raises AnswerError, never an approximate verdict.
"""
from dataclasses import dataclass
from fractions import Fraction
from functools import lru_cache, total_ordering
from math import isqrt, prod
import re

from .grading import AnswerError


MAX_LENGTH = 512
MAX_TOKENS = 200
MAX_DIGITS = 32
MAX_DEPTH = 24
MAX_PRIMES = 6
MAX_TERMS = 64
MAX_COEFFICIENT_BITS = 512
MAX_RADICAND = 1_000_000
MAX_EXPONENT = 12
MAX_WORK = 200_000
MAX_SIGN_BITS = 4096
TOKEN = re.compile(r"sqrt|√|\d+(?:[.,]\d+)?|[.,]\d+|[()+*/^+\-]", re.IGNORECASE)


class _Budget:
    def __init__(self):
        self.remaining = MAX_WORK

    def spend(self, count=1):
        self.remaining -= count
        if self.remaining < 0:
            raise AnswerError("Вычисление слишком сложное. Разбей преобразование на несколько шагов.")


@total_ordering
@dataclass(frozen=True, init=False, eq=False)
class ExactRadical:
    """Immutable canonical terms: ((tuple_of_distinct_primes, Fraction), ...).

    The empty prime tuple denotes a rational coefficient; an empty term tuple
    denotes zero. Construct values with parse(), rational(), or sqrt().
    """
    terms: tuple

    def __new__(cls, *args, **kwargs):
        raise TypeError("Use parse(), rational(), or sqrt() to construct an ExactRadical")

    @property
    def is_zero(self):
        return not self.terms

    @property
    def is_rational(self):
        return not self.terms or len(self.terms) == 1 and self.terms[0][0] == ()

    def as_fraction(self):
        if not self.is_rational:
            raise AnswerError("Для этого действия требуется рациональное число, а не сумма корней.")
        return self.terms[0][1] if self.terms else Fraction(0)

    def __bool__(self):
        return bool(self.terms)

    def __hash__(self):
        return hash(self.as_fraction()) if self.is_rational else hash((ExactRadical, self.terms))

    def __eq__(self, other):
        other = _coerce(other)
        return NotImplemented if other is NotImplemented else self.terms == other.terms

    def __lt__(self, other):
        other = _coerce(other)
        return NotImplemented if other is NotImplemented else compare(self, other) < 0

    def __neg__(self):
        return _make({basis: -coefficient for basis, coefficient in self.terms})

    def __add__(self, other):
        other = _coerce(other)
        return NotImplemented if other is NotImplemented else _add(self, other, _Budget())

    __radd__ = __add__

    def __sub__(self, other):
        other = _coerce(other)
        return NotImplemented if other is NotImplemented else _add(self, -other, _Budget())

    def __rsub__(self, other):
        other = _coerce(other)
        return NotImplemented if other is NotImplemented else _add(other, -self, _Budget())

    def __mul__(self, other):
        other = _coerce(other)
        return NotImplemented if other is NotImplemented else _multiply(self, other, _Budget())

    __rmul__ = __mul__

    def __truediv__(self, other):
        other = _coerce(other)
        if other is NotImplemented:
            return NotImplemented
        budget = _Budget()
        return _multiply(self, _inverse(other, budget), budget)

    def __rtruediv__(self, other):
        other = _coerce(other)
        if other is NotImplemented:
            return NotImplemented
        budget = _Budget()
        return _multiply(other, _inverse(self, budget), budget)

    def __pow__(self, exponent):
        if type(exponent) is not int:
            raise AnswerError("Допустим только целый показатель степени.")
        return _power(self, exponent, _Budget())

    def __str__(self):
        return format(self)


def _make(values):
    values = {basis: Fraction(coefficient) for basis, coefficient in values.items() if coefficient}
    primes = {prime for basis in values for prime in basis}
    if len(primes) > MAX_PRIMES or len(values) > MAX_TERMS:
        raise AnswerError("Слишком много разных корней. Допускается до 6 независимых простых под корнями и 64 слагаемых.")
    if any(max(abs(c.numerator).bit_length(), c.denominator.bit_length()) > MAX_COEFFICIENT_BITS for c in values.values()):
        raise AnswerError("Коэффициенты слишком велики. Сократи запись или вычисляй по шагам.")
    value = object.__new__(ExactRadical)
    object.__setattr__(value, "terms", tuple(sorted(values.items())))
    return value


def rational(value):
    """Create a value from an int or Fraction. Binary floats are not accepted."""
    if type(value) is not int and not isinstance(value, Fraction):
        raise AnswerError("Используй целое число или точную дробь вместо приближённого числа.")
    value = Fraction(value)
    return _make({(): value})


def _coerce(value):
    if isinstance(value, ExactRadical):
        return value
    if type(value) is int or isinstance(value, Fraction):
        return rational(value)
    return NotImplemented


def _value(value):
    if isinstance(value, str):
        return parse(value)
    result = _coerce(value)
    if result is NotImplemented:
        raise AnswerError("Введи точное число или выражение с квадратными корнями.")
    return result


def _add(left, right, budget):
    budget.spend(len(left.terms) + len(right.terms))
    values = dict(left.terms)
    for basis, coefficient in right.terms:
        values[basis] = values.get(basis, Fraction(0)) + coefficient
    return _make(values)


def _multiply(left, right, budget):
    if not left or not right:
        return rational(0)
    primes = {p for value in (left, right) for basis, _ in value.terms for p in basis}
    if len(primes) > MAX_PRIMES:
        raise AnswerError("В произведении слишком много независимых корней.")
    budget.spend(len(left.terms) * len(right.terms))
    result = {}
    for first, a in left.terms:
        for second, b in right.terms:
            common = set(first) & set(second)
            basis = tuple(sorted(set(first) ^ set(second)))
            coefficient = a * b * prod(common)
            result[basis] = result.get(basis, Fraction(0)) + coefficient
    return _make(result)


def _inverse(value, budget):
    if not value:
        raise AnswerError("Деление на ноль запрещено.")
    if value.is_rational:
        return rational(1 / value.as_fraction())
    prime = max(p for basis, _ in value.terms for p in basis)
    conjugate = _make({basis: -c if prime in basis else c for basis, c in value.terms})
    norm = _multiply(value, conjugate, budget)
    # Distinct prime square roots form an independent multiquadratic basis.
    # Conjugating one generator eliminates it from the nonzero norm.
    if not norm or any(prime in basis for basis, _ in norm.terms):
        raise AnswerError("Не удалось точно обратить выражение в поддерживаемом классе корней.")
    return _multiply(conjugate, _inverse(norm, budget), budget)


def inverse(value):
    return _inverse(_value(value), _Budget())


def _power(value, exponent, budget):
    if abs(exponent) > MAX_EXPONENT:
        raise AnswerError("Допустимы целые показатели степени от −12 до 12.")
    if not value and exponent <= 0:
        raise AnswerError("Ноль в нулевой или отрицательной степени не определён.")
    if exponent < 0:
        value, exponent = _inverse(value, budget), -exponent
    result = rational(1)
    while exponent:
        if exponent & 1:
            result = _multiply(result, value, budget)
        exponent //= 2
        if exponent:
            value = _multiply(value, value, budget)
    return result


@lru_cache(maxsize=512)
def _square_part(number):
    """Factor a bounded positive integer into square * squarefree part."""
    square, primes, divisor = 1, [], 2
    while divisor * divisor <= number:
        exponent = 0
        while number % divisor == 0:
            number //= divisor
            exponent += 1
        square *= divisor ** (exponent // 2)
        if exponent % 2:
            primes.append(divisor)
        divisor = 3 if divisor == 2 else divisor + 2
    if number > 1:
        primes.append(number)
    return square, tuple(primes)


def _sqrt(value):
    fraction = value.as_fraction()
    if fraction < 0:
        raise AnswerError("Квадратный корень отрицательного числа не является действительным.")
    if not fraction:
        return rational(0)
    if max(fraction.numerator, fraction.denominator) > MAX_RADICAND:
        raise AnswerError("Числитель и знаменатель под корнем должны быть не больше 1000000.")
    a, numerator_basis = _square_part(fraction.numerator)
    b, denominator_basis = _square_part(fraction.denominator)
    # Fraction is reduced, so the two prime sets are disjoint.
    basis = tuple(sorted(numerator_basis + denominator_basis))
    return _make({basis: Fraction(a, b * prod(denominator_basis))})


def sqrt(value):
    """Positive square root of a nonnegative rational value only."""
    return _sqrt(_value(value))


@dataclass(frozen=True)
class RadicalSyntax:
    """Immutable syntax plus its exact value, for checking a requested form."""
    kind: str
    value: ExactRadical
    children: tuple = ()


class _Parser:
    def __init__(self, raw):
        if not isinstance(raw, str) or not raw.strip() or len(raw) > MAX_LENGTH:
            raise AnswerError("Введи выражение с корнями длиной до 512 знаков.")
        source = raw.replace("−", "-").replace("·", "*").replace("×", "*").replace("²", "^2").replace("³", "^3")
        self.tokens, position = [], 0
        while position < len(source):
            if source[position].isspace():
                position += 1
                continue
            match = TOKEN.match(source, position)
            if match is None:
                raise AnswerError("Используй числа, скобки, + − * / ^ и sqrt(число) или √число.")
            token = match[0].lower()
            if token[0].isdigit() or token[0] in ".,":
                if sum(char.isdigit() for char in token) > MAX_DIGITS:
                    raise AnswerError("В одном числе допускается до 32 цифр.")
            self.tokens.append("sqrt" if token == "√" else token)
            if len(self.tokens) > MAX_TOKENS:
                raise AnswerError("В выражении слишком много операций.")
            position = match.end()
        self.position, self.depth, self.budget = 0, 0, _Budget()
        self.node = None

    def peek(self):
        return self.tokens[self.position] if self.position < len(self.tokens) else None

    def take(self):
        token = self.peek()
        self.position += 1
        return token

    def expression(self):
        value = self.product()
        node = self.node
        while self.peek() in ("+", "-"):
            operation = self.take()
            second = self.product()
            second_node = self.node
            value = _add(value, second if operation == "+" else -second, self.budget)
            node = RadicalSyntax(operation, value, (node, second_node))
        self.node = node
        return value

    def product(self):
        value = self.unary()
        node = self.node
        while self.peek() in ("*", "/", "(", "sqrt"):
            operation = self.take() if self.peek() in ("*", "/") else "*"
            second = self.unary()
            second_node = self.node
            value = _multiply(value, _inverse(second, self.budget) if operation == "/" else second, self.budget)
            node = RadicalSyntax(operation, value, (node, second_node))
        self.node = node
        return value

    def unary(self):
        self.depth += 1
        if self.depth > MAX_DEPTH:
            raise AnswerError("Слишком много вложенных скобок, корней или знаков.")
        try:
            if self.peek() in ("+", "-"):
                operation = self.take()
                value = self.unary()
                value = -value if operation == "-" else value
                self.node = RadicalSyntax("neg" if operation == "-" else "pos", value, (self.node,))
                return value
            value = self.atom()
            node = self.node
            if self.peek() == "^":
                self.take()
                exponent = self.unary().as_fraction()
                exponent_node = self.node
                if exponent.denominator != 1:
                    raise AnswerError("Показатель степени должен быть целым.")
                value = _power(value, int(exponent), self.budget)
                node = RadicalSyntax("^", value, (node, exponent_node))
            self.node = node
            return value
        finally:
            self.depth -= 1

    def atom(self):
        token = self.take()
        if token == "(":
            value = self.expression()
            if self.take() != ")":
                raise AnswerError("Закрой скобку в выражении.")
            return value
        if token == "sqrt":
            # Consume the argument before any power *outside* the root.
            # sqrt(-2)^2 must reject its negative argument, not become sqrt(4).
            self.depth += 1
            try:
                if self.depth > MAX_DEPTH:
                    raise AnswerError("Слишком много вложенных корней.")
                value = _sqrt(self.atom())
                self.node = RadicalSyntax("sqrt", value, (self.node,))
                return value
            finally:
                self.depth -= 1
        if token is None or not (token[0].isdigit() or token[0] in ".,"):
            raise AnswerError("После знака операции нужно число или корень.")
        value = rational(Fraction(token.replace(",", ".")))
        self.node = RadicalSyntax("number", value)
        return value


def parse_with_structure(raw):
    """Return (exact value, immutable syntax) without evaluating input code."""
    try:
        parser = _Parser(raw)
        value = parser.expression()
        if parser.peek() is not None:
            raise AnswerError("Проверь скобки и знаки между числами.")
        return value, parser.node
    except RecursionError:
        raise AnswerError("Выражение слишком глубоко вложено.") from None


def parse(raw):
    """Parse a bounded real expression into an immutable exact value."""
    return parse_with_structure(raw)[0]


def equals(left, right):
    return _value(left) == _value(right)


def bounds(value, bits=32):
    """Certified rational lower/upper bounds, using integer square roots."""
    if type(bits) is not int or not 1 <= bits <= MAX_SIGN_BITS:
        raise AnswerError("Точность оценки должна быть от 1 до 4096 двоичных разрядов.")
    value = _value(value)
    low = high = Fraction(0)
    scale = 1 << bits
    for basis, coefficient in value.terms:
        if not basis:
            low += coefficient
            high += coefficient
            continue
        integer = isqrt(prod(basis) << (2 * bits))
        lower, upper = Fraction(integer, scale), Fraction(integer + 1, scale)
        if coefficient < 0:
            lower, upper = upper, lower
        low += coefficient * lower
        high += coefficient * upper
    return low, high


def sign(value, *, max_bits=MAX_SIGN_BITS):
    """Return -1, 0, or 1, or raise when a certified decision exceeds limits."""
    if type(max_bits) is not int or not 1 <= max_bits <= MAX_SIGN_BITS:
        raise AnswerError("Лимит точности должен быть от 1 до 4096 двоичных разрядов.")
    value = _value(value)
    if value.is_rational:
        fraction = value.as_fraction()
        return (fraction > 0) - (fraction < 0)
    bits = min(16, max_bits)
    while True:
        lower, upper = bounds(value, bits)
        if lower > 0:
            return 1
        if upper < 0:
            return -1
        if bits == max_bits:
            raise AnswerError("Не удалось надёжно определить знак в пределах точности. Упрости выражение точно.")
        bits = min(bits * 2, max_bits)


def compare(left, right, *, max_bits=MAX_SIGN_BITS):
    return sign(_value(left) - _value(right), max_bits=max_bits)


def format(value):
    """Return an exact arithmetic expression; it may exceed the input limit."""
    value = _value(value)
    if not value:
        return "0"
    parts = []
    for basis, coefficient in value.terms:
        negative = coefficient < 0
        magnitude = abs(coefficient)
        if basis:
            radicand = prod(basis)
            root = f"sqrt({radicand})" if radicand <= MAX_RADICAND else "*".join(f"sqrt({p})" for p in basis)
            term = root if magnitude == 1 else f"{magnitude}*{root}"
        else:
            term = str(magnitude)
        parts.append(("-" if negative else "") + term if not parts else (" - " if negative else " + ") + term)
    return "".join(parts)
