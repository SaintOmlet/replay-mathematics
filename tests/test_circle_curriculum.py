"""Prompt-derived geometric oracles for complete circle answers and drawings."""

from fractions import Fraction as Q
import json
import re
import tempfile
import unittest

from backend import circle_curriculum as bank
from backend.circle_equations import matches as equation_matches
from backend.graph_answers import matches as graph_matches, parameters


def grid(family):
    for i in range(10):
        for j in range(10):
            yield i, j, family(i, j)


def canonical_parameters(equation):
    """Read only the bank's literal canonical syntax, without the real validator."""
    match = re.fullmatch(r"\(x-\(([^)]+)\)\)\^2\+\(y-\(([^)]+)\)\)\^2=(.+)", equation)
    if not match:
        raise AssertionError(equation)
    return tuple(Q(item) for item in match.groups())


def point_from_prompt(prompt, label):
    match = re.search(label + r"\(([^;]+);([^)]+)\)", prompt)
    if not match:
        raise AssertionError(prompt)
    return tuple(Q(item) for item in match.groups())


def expected_from_prompt(family, task):
    prompt = task["ru"]
    if family is bank.circle_equation_center_radius:
        h, k = point_from_prompt(prompt, "O")
        radius = Q(re.search(r"радиусом r=([\d/]+)", prompt)[1])
        return h, k, radius*radius
    if family is bank.circle_equation_diameter:
        ax, ay = point_from_prompt(prompt, "A")
        bx, by = point_from_prompt(prompt, "B")
        return (ax+bx)/2, (ay+by)/2, ((ax-bx)**2+(ay-by)**2)/4
    if family is bank.circle_equation_through_point:
        h, k = point_from_prompt(prompt, "O")
        x, y = point_from_prompt(prompt, "P")
        return h, k, (x-h)**2+(y-k)**2
    if family is bank.graph_from_canonical:
        equation = prompt.split("по уравнению ", 1)[1].split(". ", 1)[0]
        return canonical_parameters(equation)
    if family is bank.graph_from_expanded:
        d, e, f = map(Q, re.search(r"x\^2\+y\^2\+\(([^)]+)\)\*x\+\(([^)]+)\)\*y\+\(([^)]+)\)=0", prompt).groups())
        # Recover by completing squares, independently of the bank's center().
        return -d/2, -e/2, d*d/4+e*e/4-f
    raise AssertionError(family)


class CircleCurriculumTests(unittest.TestCase):
    def test_all_500_tasks_are_distinct_deterministic_and_have_complete_material(self):
        topic = bank.TOPICS[0]
        self.assertEqual(topic["id"], "g8-circle-equations-construction")
        self.assertEqual(topic["grade"], 8)
        self.assertFalse(topic["satReady"])
        self.assertEqual(len(bank.FAMILIES[topic["id"]]), 5)
        self.assertEqual(len(bank.LEVELS_BY_TOPIC[topic["id"]]), 5)
        body = topic["lesson"]
        self.assertGreaterEqual(len(body["theory"]), 5)
        self.assertGreaterEqual(len(body["examples"]), 2)
        self.assertTrue(all(len(example["steps"]) >= 3 for example in body["examples"]))
        self.assertGreaterEqual(len(body["checks"]), 3)
        self.assertGreaterEqual(len(body["mistakes"]), 3)
        prompts = set()
        for family in bank.FAMILIES[topic["id"]]:
            for i, j, task in grid(family):
                self.assertEqual(task, family(i, j))
                self.assertNotIn(task["ru"], prompts, (family.__name__, i, j))
                prompts.add(task["ru"])
                json.dumps(task, allow_nan=False)
                self.assertEqual(len(task["hints"]), 2)
                self.assertNotEqual(*task["hints"])
                self.assertGreaterEqual(len(task["solution"]), 3)
                self.assertNotIn(task["hints"][1], task["solution"])
                self.assertNotIn("answer", task["response"])
                self.assertNotIn("target", task["response"])
        self.assertEqual(len(prompts), 500)

    def test_each_key_satisfies_independent_prompt_geometry_exactly(self):
        for family in bank.FAMILIES[bank.TOPIC_ID]:
            for i, j, task in grid(family):
                with self.subTest(family=family.__name__, i=i, j=j):
                    expected = expected_from_prompt(family, task)
                    self.assertGreater(expected[2], 0)
                    if task["response"]["kind"] == "circle_equation":
                        actual = canonical_parameters(task["answer"])
                        self.assertTrue(equation_matches(task["answer"], task["response"], task["answer"]))
                    else:
                        values = parameters(task["answer"], task["response"])
                        actual = values["h"], values["k"], values["r2"]
                        self.assertTrue(graph_matches(task["answer"], task["response"], task["answer"]))
                    self.assertEqual(actual, expected)
                    h, k, r2 = actual
                    if family is bank.circle_equation_diameter:
                        for label in ("A", "B"):
                            x, y = point_from_prompt(task["ru"], label)
                            self.assertEqual((x-h)**2+(y-k)**2, r2)
                    elif family is bank.circle_equation_through_point:
                        x, y = point_from_prompt(task["ru"], "P")
                        self.assertEqual((x-h)**2+(y-k)**2, r2)

    def test_equation_responses_reject_wrong_center_radius_and_incomplete_answer(self):
        for family in bank.FAMILIES[bank.TOPIC_ID][:3]:
            for _, _, task in grid(family):
                h, k, r2 = expected_from_prompt(family, task)
                wrong_center = f"(x-({h+Q(1,2)}))^2+(y-({k}))^2={r2}"
                wrong_square = f"(x-({h}))^2+(y-({k}))^2={r2+Q(1,4)}"
                self.assertFalse(equation_matches(wrong_center, task["response"], task["answer"]))
                self.assertFalse(equation_matches(wrong_square, task["response"], task["answer"]))
                for incomplete in ("x=0", "x^2=1", "x^2+y^2=0", "x^2+y^2=-1", "0=0"):
                    self.assertFalse(equation_matches(incomplete, task["response"], task["answer"]))
                scaled = f"2*((x-({h}))^2+(y-({k}))^2)=2*({r2})"
                self.assertTrue(equation_matches(scaled, task["response"], task["answer"]))

    def test_graph_bounds_initials_and_no_answer_reference(self):
        nonsquare = False
        zero_h = zero_k = False
        for family in (bank.graph_from_canonical, bank.graph_from_expanded):
            for _, _, task in grid(family):
                response = task["response"]
                self.assertEqual(response["model"], "circle")
                self.assertEqual(response["view"], {"xmin": -12, "xmax": 12, "ymin": -12, "ymax": 12})
                spec = {item["key"]: item for item in response["parameters"]}
                self.assertEqual(set(spec), {"h", "k", "r2"})
                for name in ("h", "k"):
                    self.assertEqual((spec[name]["min"], spec[name]["max"], spec[name]["step"], spec[name]["initial"]), (-10, 10, .5, 0))
                self.assertEqual((spec["r2"]["min"], spec["r2"]["max"], spec["r2"]["step"], spec["r2"]["initial"]), (.25, 100, .25, 1))
                self.assertNotIn("reference", response)
                self.assertNotIn("points", response)
                initial = json.dumps({name: value["initial"] for name, value in spec.items()})
                self.assertFalse(graph_matches(initial, response, task["answer"]))
                values = json.loads(task["answer"])
                wrong = dict(values, h=values["h"] + .5)
                self.assertFalse(graph_matches(json.dumps(wrong), response, task["answer"]))
                wrong = dict(values, r2=values["r2"] + .25)
                self.assertFalse(graph_matches(json.dumps(wrong), response, task["answer"]))
                r2 = Q(str(values["r2"]))
                from math import isqrt
                nonsquare |= isqrt(r2.numerator)**2 != r2.numerator or isqrt(r2.denominator)**2 != r2.denominator
                zero_h |= values["h"] == 0
                zero_k |= values["k"] == 0
        self.assertTrue(nonsquare, "Irrational radii must be covered with exact r²")
        self.assertTrue(zero_h and zero_k)

    def test_registry_prerequisites_and_public_session_support_new_answers(self):
        from backend.curriculum import TOPIC_BY_ID, generate
        from backend.storage import StudyStore
        topic = TOPIC_BY_ID[bank.TOPIC_ID]
        self.assertEqual(topic["families"], 5)
        self.assertEqual(topic["variants"], 500)
        for prerequisite in topic["prerequisites"]:
            self.assertIn(prerequisite, TOPIC_BY_ID)
            self.assertLessEqual(TOPIC_BY_ID[prerequisite]["grade"], 8)
        with tempfile.TemporaryDirectory() as folder:
            store = StudyStore(folder)
            for family_index in range(5):
                for variant in (0, 56, 99):
                    seed = family_index*100+variant
                    generated = generate(bank.TOPIC_ID, seed)
                    state = store.start({"mode": "practice", "count": 1, "problemId": f"{bank.TOPIC_ID}:{seed}"})
                    self.assertNotIn("answer", state["question"])
                    self.assertNotIn("solution", state["question"])
                    self.assertNotIn("diagnostics", state["question"])
                    self.assertEqual(state["question"]["response"]["kind"], generated["response"]["kind"])
                    result = store.access(state["id"], "answer", {"index": 0, "answer": generated["answer"]})
                    self.assertTrue(result["feedback"]["correct"], (family_index, seed))
                    self.assertTrue(result["feedback"]["solution"])


if __name__ == "__main__":
    unittest.main()
