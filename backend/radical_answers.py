"""Exact radical answers with independently required transformation forms."""
from . import exact_radicals as exact
from .grading import AnswerError


FORMS = {"any", "outside", "inside", "rationalized"}


def _has_root(node):
    return node.kind == "sqrt" or any(_has_root(child) for child in node.children)


def _literal_rational(node):
    if node.kind == "number":
        return True
    if node.kind in ("neg", "pos"):
        return _literal_rational(node.children[0])
    return node.kind == "/" and all(_literal_rational(child) for child in node.children)


def _canonical_root(node):
    if node.kind != "sqrt" or node.children[0].kind != "number":
        return False
    radicand = node.children[0].value.as_fraction()
    return (radicand.denominator == 1 and radicand > 1
            and len(node.value.terms) == 1 and bool(node.value.terms[0][0])
            and node.value.terms[0][1] == 1)


def _normal_term(node):
    """Return root count, or None for an uncollected/fractional radical term."""
    if not _has_root(node):
        return 0
    if node.kind == "sqrt":
        return 1 if _canonical_root(node) else None
    if node.kind in ("neg", "pos"):
        return _normal_term(node.children[0])
    if node.kind == "*":
        counts = [_normal_term(child) for child in node.children]
        return None if any(count is None for count in counts) or sum(counts) > 1 else sum(counts)
    if node.kind == "/" and not _has_root(node.children[1]):
        return _normal_term(node.children[0])
    return None


def _summands(node):
    if node.kind in ("neg", "pos"):
        return _summands(node.children[0])
    if node.kind in ("+", "-"):
        return _summands(node.children[0]) + _summands(node.children[1])
    return [node]


def _outside(node):
    seen = set()
    summands = _summands(node)
    for term in summands:
        count = _normal_term(term)
        if count is None or not term.value and (len(summands) != 1 or _has_root(term)):
            return False
        basis = term.value.terms[0][0] if term.value.terms else ()
        if basis in seen:
            return False
        seen.add(basis)
    return True


def _inside(node):
    while node.kind in ("neg", "pos"):
        node = node.children[0]
    return node.kind == "sqrt" and _literal_rational(node.children[0])


def _rationalized(node):
    if node.kind == "/" and _has_root(node.children[1]):
        return False
    if node.kind == "^" and _has_root(node.children[0]) and node.children[1].value.as_fraction() < 0:
        return False
    return all(_rationalized(child) for child in node.children)


def _form(response):
    form = response.get("form", "any") if isinstance(response, dict) else None
    if not isinstance(form, str) or form not in FORMS:
        raise AnswerError("Неизвестный требуемый вид выражения с корнями.")
    return form


def form_matches(raw, form):
    """Check an actual written form, not just an equivalent numeric value."""
    form = _form({"form": form})
    _, node = exact.parse_with_structure(raw)
    return {"any": lambda tree: True, "outside": _outside,
            "inside": _inside, "rationalized": _rationalized}[form](node)


def matches(raw, response, target):
    if raw is None:
        return False
    form = _form(response)
    value, node = exact.parse_with_structure(raw)
    expected = exact.parse(str(target))
    required = {"any": lambda tree: True, "outside": _outside,
                "inside": _inside, "rationalized": _rationalized}[form]
    return value == expected and required(node)


def describe(raw, response=None):
    if raw is None:
        return "—"
    try:
        exact.parse(raw)
        # Preserve the submitted form: normalizing sqrt(8) to 2sqrt(2) here
        # would conceal why a requested extraction was not completed.
        return raw.strip()
    except (AnswerError, TypeError, ValueError):
        return "—"
