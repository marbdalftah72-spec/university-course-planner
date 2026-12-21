import unittest

from course_planner.catalog import Catalog
from course_planner.errors import CycleError, DuplicateError, NotFoundError
from course_planner.grades import (compute_gpa, earned_credits, grade_distribution,
                                   grade_points, is_passing, letter_for_points,
                                   projected_gpa, required_average)
from course_planner.models import Course
from course_planner.prerequisites import PrerequisiteGraph
from course_planner.sample_data import build_sample_catalog
from course_planner.search import parse_query, search_courses


def course(code, **kwargs):
    kwargs.setdefault("title", code + " title")
    return Course(code=code, **kwargs)


class TestCatalog(unittest.TestCase):
    def setUp(self):
        self.catalog = build_sample_catalog()

    def test_sample_catalog_size(self):
        self.assertGreaterEqual(len(self.catalog), 25)
        self.assertEqual(self.catalog.problems(), [])

    def test_duplicate_rejected(self):
        with self.assertRaises(DuplicateError):
            self.catalog.add(course("CS101"))

    def test_replace_allowed(self):
        self.catalog.add(course("CS101", title="New"), replace=True)
        self.assertEqual(self.catalog.get("CS101").title, "New")

    def test_get_missing_raises(self):
        with self.assertRaises(NotFoundError):
            self.catalog.get("ZZZ999")

    def test_remove(self):
        removed = self.catalog.remove("ART101")
        self.assertEqual(removed.code, "ART101")
        self.assertNotIn("ART101", self.catalog)

    def test_by_department_and_tag(self):
        self.assertTrue(all(c.department == "Computing"
                            for c in self.catalog.by_department("computing")))
        self.assertIn("CS301", [c.code for c in self.catalog.by_tag("algorithms")])

    def test_offered_in_fall_only(self):
        fall = [c.code for c in self.catalog.offered_in("Fall")]
        self.assertIn("CS401", fall)
        self.assertNotIn("CS303", fall)


class TestGraph(unittest.TestCase):
    def setUp(self):
        self.graph = PrerequisiteGraph(build_sample_catalog())

    def test_transitive_prerequisites_ordered(self):
        prereqs = self.graph.transitive_prerequisites("CS301")
        self.assertLess(prereqs.index("CS101"), prereqs.index("CS102"))
        self.assertLess(prereqs.index("CS102"), prereqs.index("CS201"))
        self.assertIn("CS202", prereqs)

    def test_missing(self):
        missing = self.graph.missing("CS201", ["CS101"])
        self.assertEqual(missing, ["CS102"])

    def test_eligible(self):
        eligible = [c.code for c in self.graph.eligible_courses(["CS101", "MATH101"])]
        self.assertIn("CS102", eligible)
        self.assertIn("MATH151", eligible)
        self.assertNotIn("CS101", eligible)

    def test_unlock_count(self):
        self.assertGreater(self.graph.unlock_count("CS102"),
                           self.graph.unlock_count("CS490"))

    def test_depth_and_longest_chain(self):
        self.assertEqual(self.graph.depth("CS101"), 0)
        self.assertGreaterEqual(len(self.graph.longest_chain()), 5)

    def test_topological_order_respects_prereqs(self):
        order = self.graph.topological_order(["CS301", "CS201", "CS102", "CS101", "CS202", "MATH101"])
        self.assertLess(order.index("CS101"), order.index("CS301"))
        self.assertLess(order.index("CS201"), order.index("CS301"))

    def test_cycle_detection(self):
        catalog = Catalog([course("AAA101", prerequisites=("BBB101",)),
                           course("BBB101", prerequisites=("AAA101",))])
        graph = PrerequisiteGraph(catalog)
        self.assertIsNotNone(graph.find_cycle())
        with self.assertRaises(CycleError):
            graph.assert_acyclic()


class TestGrades(unittest.TestCase):
    def test_grade_points(self):
        self.assertEqual(grade_points("A-"), 3.7)
        self.assertEqual(grade_points("f"), 0.0)

    def test_is_passing(self):
        self.assertTrue(is_passing("D"))
        self.assertTrue(is_passing("P"))
        self.assertFalse(is_passing("F"))
        self.assertFalse(is_passing("W"))

    def test_compute_gpa_weighted(self):
        self.assertEqual(compute_gpa([(3, "A"), (3, "B")]), 3.5)
        self.assertEqual(compute_gpa([(4, "A"), (2, "C")]), round(20 / 6, 4))

    def test_gpa_ignores_non_gpa_grades(self):
        self.assertEqual(compute_gpa([(3, "A"), (3, "P"), (3, "W")]), 4.0)

    def test_earned_credits(self):
        self.assertEqual(earned_credits([(3, "A"), (3, "F"), (4, "P")]), 7.0)

    def test_projected_and_required(self):
        self.assertEqual(projected_gpa(3.0, 30, [(30, "A")]), 3.5)
        self.assertEqual(required_average(3.0, 30, 3.5, 30), 4.0)
        self.assertIsNone(required_average(2.0, 90, 3.9, 30))

    def test_letter_and_distribution(self):
        self.assertEqual(letter_for_points(3.7), "A-")
        self.assertEqual(letter_for_points(0.2), "F")
        self.assertEqual(grade_distribution(["A", "B", "A"]), {"A": 2, "B": 1})


class TestSearch(unittest.TestCase):
    def setUp(self):
        self.catalog = build_sample_catalog()

    def test_query_matches_title(self):
        results = search_courses(self.catalog, query="algorithms")
        self.assertEqual(results[0].code, "CS301")

    def test_filters(self):
        results = search_courses(self.catalog, department="Computing",
                                 min_level=400, season="Spring")
        codes = [c.code for c in results]
        self.assertIn("CS490", codes)
        self.assertNotIn("CS401", codes)

    def test_parse_query(self):
        filters = parse_query("dept:Mathematics level:200+ tag:proof")
        self.assertEqual(filters.department, "Mathematics")
        self.assertEqual(filters.min_level, 200)
        results = search_courses(self.catalog, filters)
        self.assertIn("MATH251", [c.code for c in results])

    def test_limit(self):
        self.assertEqual(len(search_courses(self.catalog, limit=3)), 3)


if __name__ == "__main__":
    unittest.main()
