"""Curated learning units, independent of topic IDs and stored progress.

These are product navigation groups for studying and preparing for a unit
assessment (БЖБ), not a claim about official term dates or assessment papers.
Advanced proofs and construction certificates remain optional unit workshops.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class Unit:
    grade: int
    subject: str
    id: str
    title: str
    order: int
    core: tuple[str, ...]
    workshop: tuple[str, ...] = ()


def _unit(grade, subject, key, title, order, core, workshop=""):
    return Unit(grade, subject, f"g{grade}-{key}", title, order,
                tuple(core.split()), tuple(workshop.split()))


UNITS = (
    _unit(7, "algebra", "numbers-powers", "Числа, степени и измерения", 1, """
        percent g7-integer-powers g7-scientific-notation g7-measurement-errors
        g7-course-powers g7-course-scientific g7-integer-powers-complete
        g7-scientific-complete g7-calculator-calculation-and-display
    """),
    _unit(7, "algebra", "polynomials", "Одночлены, многочлены и формулы", 2, """
        g7-monomials g7-polynomials g7-identities g7-factorization
        g7-course-monomials g7-course-polynomials g7-course-factorization
        g7-polynomial-operations-complete g7-algebraic-identities-complete
    """),
    _unit(7, "algebra", "rational-expressions", "Алгебраические дроби", 3, """
        g7-algebraic-fractions g7-course-rational-operations g7-rational-domains-complete
    """),
    _unit(7, "algebra", "equations-models", "Уравнения, системы и текстовые задачи", 4, """
        linear g7-linear-inequalities g7-systems-full-pair g7-authored-text-models
    """),
    _unit(7, "algebra", "functions-graphs", "Функции и графики", 5, """
        lines g7-basic-curves g7-line-graphs g7-course-functions
        g7-function-representations g7-lines-and-graphical-systems
        g7-curve-power2 g7-curve-power3 g7-curve-reciprocal
    """),
    _unit(7, "algebra", "statistics", "Данные, частоты и статистические графики", 6, """
        g7-frequencies g7-statistical-plots g7-course-statistics
        g7-statistical-reasoning g7-own-observations
    """),
    _unit(7, "geometry", "lines-angles", "Основные фигуры, прямые и углы", 1, """
        g7-adjacent-vertical g7-parallel-transversal g7-course-axioms
        g7-geometry-concepts-transversals
    """, """
        g7-proof-methods g7-authored-logical-statements g7-authored-angle-proofs
        g7-authored-parallel-foundations g7-authored-points-lines-order
    """),
    _unit(7, "geometry", "triangles", "Треугольники: равенство и свойства", 2, """
        g7-triangle-angles g7-congruence g7-isosceles g7-triangle-inequality
        g7-course-triangle-types g7-course-right-triangles g7-geometry-concepts-triangles
    """, """
        g7-authored-right-triangle-properties g7-authored-triangle-congruence
        g7-universal-congruence-foundations g7-authored-special-triangle-properties
        g7-authored-side-angle-order
    """),
    _unit(7, "geometry", "circles-loci", "Окружности и геометрические места точек", 3, """
        g7-circle-tangency g7-course-circle-loci g7-course-triangle-circles
        g7-geometry-concepts-circles
    """, """
        g7-submitted-triangle-circles g7-universal-locus-chord-certificates
    """),
    _unit(7, "geometry", "constructions", "Перпендикуляры и геометрические построения", 4, """
        g7-compass-methods g7-triangle-constructions g7-course-perpendiculars
    """, """
        g7-triangle-special-line-constructions g7-authored-perpendicular-projections
        g7-universal-perpendicular-certificates g7-compass-authored-basic-constructions
        g7-compass-authored-angle-constructions g7-compass-authored-triangle-constructions
        g7-authored-layoff-and-isometries
    """),
    _unit(8, "algebra", "real-numbers-roots", "Действительные числа и квадратные корни", 1, """
        powers g8-real-roots g8-radicals g8-course-real-numbers
        g8-course-radical-operations g8-exact-radical-transformations
    """),
    _unit(8, "algebra", "quadratic-equations", "Квадратные уравнения и текстовые задачи", 2, """
        g8-discriminant g8-vieta g8-substitution g8-rational-equations
        g8-quadratic-models g8-modulus-quadratics g8-modulus-solutions
        g8-course-quadratic-forms g8-course-substituted-equations
        g8-course-quadratic-models g8-authored-text-models
    """),
    _unit(8, "algebra", "inequalities-systems", "Неравенства, системы и множества решений", 3, """
        systems g8-inequalities g8-full-intervals g8-quadratic-solution-sets
        g8-rational-systems-sets g8-irrational-solution-sets
    """),
    _unit(8, "algebra", "functions-graphs", "Квадратичная функция и график корня", 4, """
        g8-root-graph g8-complete-square g8-parabola-graphs g8-graph-reading
        g8-curve-root g8-curve-quadratic
    """),
    _unit(8, "algebra", "statistics", "Гистограммы и характеристики данных", 5, """
        g8-frequency-variance g8-interval-frequencies g8-course-statistics
        g8-histogram-construction g8-statistical-reading
    """),
    _unit(8, "geometry", "quadrilaterals", "Многоугольники и четырёхугольники", 1, """
        g8-quadrilaterals g8-course-quadrilaterals g8-geometry-concepts-quadrilaterals
    """, """
        g8-authored-polygon-and-quadrilateral-proofs g8-authored-polygon-contours
        g8-authored-general-polygon-angle-sums
    """),
    _unit(8, "geometry", "proportions-midlines", "Теорема Фалеса, пропорции и средние линии", 2, """
        g8-midlines-trapezoid g8-thales g8-course-proportional-constructions
    """, """
        g8-universal-thales-proportions g8-universal-midline-certificates
        g8-compass-authored-proportions-and-angles g8-universal-compass-division-program
    """),
    _unit(8, "geometry", "right-triangles", "Прямоугольный треугольник и тригонометрия", 3, """
        triangles g8-right-trig g8-right-metric g8-course-right-triangle
        g8-geometry-concepts-trig g8-complete-right-triangle-solutions
    """, """
        g8-authored-right-triangle-metric-proofs
    """),
    _unit(8, "geometry", "areas-centres", "Площади фигур и центры треугольника", 4, """
        g8-areas g8-course-areas g8-course-triangle-centres
    """, """
        g8-authored-area-dissections g8-universal-triangle-center-concurrency
    """),
    _unit(8, "geometry", "coordinates", "Координаты, расстояния и окружность", 5, """
        g8-coordinate-geometry g8-course-coordinates g8-circle-equations-construction
    """),
    _unit(9, "algebra", "nonlinear-models", "Нелинейные функции, системы и области", 1, """
        quadratics g9-nonlinear-systems g9-plane-inequalities g9-course-models
        g9-course-regions g9-authored-text-models g9-complete-nonlinear-systems
        g9-authored-plane-regions
    """),
    _unit(9, "algebra", "sequences", "Последовательности и прогрессии", 2, """
        exponential g9-arithmetic-progression g9-geometric-progression g9-infinite-series
        g9-periodic-fractions g9-course-sequence-laws g9-sequence-representations
    """, """
        g9-induction g9-authored-polynomial-induction g9-induction-witnesses-inequalities
    """),
    _unit(9, "algebra", "counting", "Комбинаторика и бином Ньютона", 3, """
        g9-counting g9-binomial g9-course-count-sequences g9-binomial-complete
    """),
    _unit(9, "algebra", "statistics-probability", "Статистика и вероятность", 4, """
        statistics probability g9-course-probability g9-geometric-probability-measures
    """),
    _unit(9, "algebra", "trig-circle", "Радианы, единичная окружность и свойства функций", 5, """
        g9-unit-circle g9-course-trig-circle g9-course-trig-properties
        g9-authored-unit-circle g9-exact-periodic-trig-properties
    """),
    _unit(9, "algebra", "trig-identities", "Тригонометрические тождества и преобразования", 6, """
        g9-trig-identities g9-angle-formulas g9-course-trig-reduction
        g9-course-sum-product g9-exact-trig-identities
    """),
    _unit(9, "geometry", "vectors", "Векторы и скалярное произведение", 1, """
        g9-coordinates-vectors g9-dot-product g9-course-vectors g9-geometric-vectors-and-angles
    """, """
        g9-symbolic-vector-certificates g9-authored-affine-vector-dags
    """),
    _unit(9, "geometry", "transformations", "Движения, подобие и гомотетия", 2, """
        g9-plane-isometries g9-similarity-homothety g9-course-similarity
        g9-whole-figure-transformations
    """, """
        g9-certified-whole-figure-motions g9-authored-similarity-foundations
        g9-triangle-similarity-certificates
    """),
    _unit(9, "geometry", "triangle-solving", "Решение треугольников и радиусы окружностей", 3, """
        g9-triangle-laws g9-course-centers g9-authored-triangle-text-models
        g9-arbitrary-triangle-circle-metrics g9-complete-arbitrary-triangle-solutions
    """),
    _unit(9, "geometry", "circle-regions", "Окружность, дуги, секторы и вписанные фигуры", 4, """
        g9-arcs-sectors g9-inscribed-chords g9-course-cyclic-quadrilaterals
        g9-authored-sector-segment-regions
    """, """
        g9-authored-circle-area-derivations g9-universal-circle-theorems g9-pitot-converse-proof
    """),
    _unit(9, "geometry", "regular-polygons", "Правильные многоугольники и симметрии", 5, """
        g9-course-regular-polygons g9-regular-polygon-symmetries
        g9-complete-regular-polygon-metrics
    """, """
        g9-course-constructions-transformations g9-universal-regular-polygon-proof
        g9-compass-authored-regular-polygons
    """),
    _unit(7, "sat", "sat", "SAT: линейные модели, выражения и отношения", 1,
          "sat-linear sat-expressions sat-ratios"),
    _unit(8, "sat", "sat", "SAT: данные и геометрия", 1,
          "sat-data sat-geometry sat-circles sat-right-triangles"),
    _unit(9, "sat", "sat", "SAT: нелинейные функции и вероятность", 1,
          "sat-nonlinear sat-probability"),
)


def _build_index():
    index = {}
    unit_ids = set()
    for unit in UNITS:
        if unit.id in unit_ids:
            raise ValueError(f"Duplicate navigation unit: {unit.id}")
        unit_ids.add(unit.id)
        for level, topic_ids in (("core", unit.core), ("workshop", unit.workshop)):
            for topic_id in topic_ids:
                if topic_id in index:
                    raise ValueError(f"Duplicate navigation topic: {topic_id}")
                index[topic_id] = (unit, level)
    return index


_INDEX = _build_index()


def navigation_for(topic):
    """Return fresh public metadata; unknown or misgraded topics fail loudly."""
    unit, level = _INDEX[topic["id"]]
    if topic["grade"] != unit.grade:
        raise ValueError(f"Navigation grade mismatch: {topic['id']}")
    if bool(topic.get("satOnly")) != (unit.subject == "sat"):
        raise ValueError(f"Navigation SAT mismatch: {topic['id']}")
    return {"subject": unit.subject, "unitId": unit.id, "unitTitle": unit.title,
            "unitOrder": unit.order, "level": level}


def validate_topics(topics):
    """Check the complete registry after any curriculum change, without fallback."""
    seen = set()
    for topic in topics:
        topic_id = topic["id"]
        if topic_id in seen:
            raise ValueError(f"Duplicate curriculum topic: {topic_id}")
        seen.add(topic_id)
        navigation_for(topic)
    missing = set(_INDEX) - seen
    if missing:
        raise ValueError(f"Navigation topics absent from curriculum: {sorted(missing)}")
