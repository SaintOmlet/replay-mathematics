"""Navigation coverage and learning paths, without generating the exercise bank."""

import copy
import unittest
from collections import Counter

from backend.course_navigation import UNITS, navigation_for, validate_topics
from backend.curriculum import TOPICS, TOPIC_BY_ID


class CourseNavigationTests(unittest.TestCase):
    def test_complete_registry_is_assigned_exactly_once(self):
        validate_topics(TOPICS)
        assignments = [topic_id for unit in UNITS for topic_id in unit.core + unit.workshop]
        self.assertEqual(len(TOPICS), 214)
        self.assertEqual(len(assignments), 214)
        self.assertEqual(set(assignments), set(TOPIC_BY_ID))
        self.assertTrue(all(count == 1 for count in Counter(assignments).values()))

    def test_school_and_sat_remain_separate_with_original_grades(self):
        school, sat = [], []
        for topic in TOPICS:
            metadata = navigation_for(topic)
            (sat if metadata["subject"] == "sat" else school).append(topic)
            self.assertEqual(metadata["subject"] == "sat", bool(topic.get("satOnly")))
            self.assertTrue(metadata["unitId"].startswith(f"g{topic['grade']}-"))
        self.assertEqual(len(school), 205)
        self.assertEqual(len(sat), 9)
        self.assertEqual(Counter(topic["grade"] for topic in sat), {7: 3, 8: 4, 9: 2})

    def test_each_grade_has_manageable_ordered_subject_sections(self):
        for grade in (7, 8, 9):
            units = [unit for unit in UNITS if unit.grade == grade and unit.subject != "sat"]
            self.assertGreaterEqual(len(units), 8)
            self.assertLessEqual(len(units), 12)
            self.assertEqual({unit.subject for unit in units}, {"algebra", "geometry"})
            for subject in ("algebra", "geometry"):
                subject_units = [unit for unit in units if unit.subject == subject]
                self.assertEqual([unit.order for unit in subject_units],
                                 list(range(1, len(subject_units) + 1)))
            for unit in units:
                self.assertTrue(unit.core, f"Unit has no accessible core: {unit.id}")
                self.assertGreaterEqual(len(unit.core) + len(unit.workshop), 3)
                self.assertTrue(unit.title.strip())

    def test_basic_learning_goals_are_in_the_expected_sections(self):
        examples = {
            "linear": ("algebra", "g7-equations-models"),
            "g7-identities": ("algebra", "g7-polynomials"),
            "g7-triangle-angles": ("geometry", "g7-triangles"),
            "g7-circle-tangency": ("geometry", "g7-circles-loci"),
            "g8-discriminant": ("algebra", "g8-quadratic-equations"),
            "g8-root-graph": ("algebra", "g8-functions-graphs"),
            "g8-thales": ("geometry", "g8-proportions-midlines"),
            "g8-right-trig": ("geometry", "g8-right-triangles"),
            "g9-arithmetic-progression": ("algebra", "g9-sequences"),
            "g9-angle-formulas": ("algebra", "g9-trig-identities"),
            "g9-dot-product": ("geometry", "g9-vectors"),
            "g9-triangle-laws": ("geometry", "g9-triangle-solving"),
        }
        for topic_id, expected in examples.items():
            metadata = navigation_for(TOPIC_BY_ID[topic_id])
            self.assertEqual((metadata["subject"], metadata["unitId"]), expected)
            self.assertEqual(metadata["level"], "core")

    def test_formal_proofs_and_advanced_constructions_are_optional(self):
        for topic_id in (
            "g7-proof-methods", "g7-universal-congruence-foundations",
            "g7-universal-locus-chord-certificates", "g7-universal-perpendicular-certificates",
            "g7-compass-authored-triangle-constructions",
            "g8-universal-thales-proportions", "g8-universal-midline-certificates",
            "g8-universal-compass-division-program", "g8-universal-triangle-center-concurrency",
            "g9-authored-similarity-foundations", "g9-triangle-similarity-certificates",
            "g9-universal-circle-theorems", "g9-pitot-converse-proof",
            "g9-universal-regular-polygon-proof", "g9-compass-authored-regular-polygons",
            "g9-symbolic-vector-certificates", "g9-authored-affine-vector-dags",
            "g9-authored-polynomial-induction",
        ):
            with self.subTest(topic=topic_id):
                metadata = navigation_for(TOPIC_BY_ID[topic_id])
                self.assertEqual(metadata["level"], "workshop")
                unit = next(unit for unit in UNITS if unit.id == metadata["unitId"])
                self.assertTrue(unit.core)

    def test_metadata_does_not_change_topic_ids_or_progress_keys(self):
        original = copy.deepcopy(TOPIC_BY_ID["g7-triangle-angles"])
        topic = copy.deepcopy(original)
        metadata = navigation_for(topic)
        self.assertEqual(topic, original)
        self.assertEqual(set(metadata), {"subject", "unitId", "unitTitle", "unitOrder", "level"})
        metadata["unitTitle"] = "changed in client"
        self.assertNotEqual(navigation_for(topic)["unitTitle"], metadata["unitTitle"])

    def test_unknown_topic_is_not_silently_put_in_a_default_section(self):
        with self.assertRaises(KeyError):
            navigation_for({"id": "g7-new-topic", "grade": 7})

    def test_misgraded_or_sat_reclassified_topic_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "grade mismatch"):
            navigation_for({**TOPIC_BY_ID["linear"], "grade": 9})
        with self.assertRaisesRegex(ValueError, "SAT mismatch"):
            navigation_for({**TOPIC_BY_ID["linear"], "satOnly": True})
        with self.assertRaisesRegex(ValueError, "SAT mismatch"):
            navigation_for({**TOPIC_BY_ID["sat-linear"], "satOnly": False})

    def test_registry_additions_removals_and_duplicates_require_review(self):
        with self.assertRaises(KeyError):
            validate_topics(TOPICS + [{"id": "g7-new-topic", "grade": 7}])
        with self.assertRaisesRegex(ValueError, "absent from curriculum"):
            validate_topics(TOPICS[1:])
        with self.assertRaisesRegex(ValueError, "Duplicate curriculum topic"):
            validate_topics(TOPICS + [TOPICS[0]])


if __name__ == "__main__":
    unittest.main()
