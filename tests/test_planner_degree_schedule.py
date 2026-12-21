import unittest

from course_planner.analytics import (bottleneck_courses, catalog_summary,
                                      credits_per_term, department_distribution,
                                      workload_label)
from course_planner.catalog import Catalog
from course_planner.config import PlannerConfig
from course_planner.degree import audit_degree
from course_planner.models import Course, DegreeProgram, PlanEntry, Term
from course_planner.planner import Plan, PlanGenerator, check_plan
from course_planner.recommendations import explain_blockers, recommend_next
from course_planner.sample_data import (build_sample_catalog, build_sample_profile,
                                        build_sample_program)
from course_planner.schedule import (busy_by_day, find_conflicts, free_gaps,
                                     timetable_lines, weekly_minutes)


class TestSchedule(unittest.TestCase):
    def setUp(self):
        self.a = Course(code="AAA101", title="A", meeting_days=("Mon",),
                        start_minute=540, end_minute=630)
        self.b = Course(code="BBB101", title="B", meeting_days=("Mon", "Wed"),
                        start_minute=600, end_minute=660)
        self.c = Course(code="CCC101", title="C", meeting_days=("Tue",),
                        start_minute=540, end_minute=630)

    def test_conflict_overlap(self):
        conflicts = find_conflicts([self.a, self.b, self.c])
        self.assertEqual(len(conflicts), 1)
        self.assertEqual(conflicts[0].overlap_minutes, 30)

    def test_no_conflict_different_days(self):
        self.assertEqual(find_conflicts([self.a, self.c]), [])

    def test_weekly_minutes_and_busy(self):
        self.assertEqual(weekly_minutes([self.a, self.b]), 90 + 120)
        self.assertIn("Wed", busy_by_day([self.b]))

    def test_free_gaps(self):
        gaps = free_gaps([self.a], "Mon", day_start=480, day_end=720)
        self.assertEqual(gaps, [(480, 540), (630, 720)])

    def test_timetable_lines(self):
        lines = timetable_lines([self.a, Course(code="DDD101", title="D")])
        self.assertTrue(any("AAA101" in line for line in lines))
        self.assertTrue(any(line.startswith("Async") for line in lines))


class TestPlanner(unittest.TestCase):
    def setUp(self):
        self.catalog = build_sample_catalog()
        self.program = build_sample_program()
        self.profile = build_sample_profile()

    def test_generate_complete_plan(self):
        generator = PlanGenerator(self.catalog, PlannerConfig())
        result = generator.generate(self.program, self.profile.completed,
                                    Term.parse("Fall 2027"))
        self.assertTrue(result.is_complete, result.warnings)
        self.assertEqual(check_plan(result.plan, self.catalog,
                                    self.profile.completed), [])

    def test_plan_respects_credit_cap(self):
        config = PlannerConfig(max_credits_per_term=12)
        result = PlanGenerator(self.catalog, config).generate(
            self.program, self.profile.completed, Term.parse("Fall 2027"))
        for term in result.plan.terms():
            self.assertLessEqual(result.plan.credits_in_term(term, self.catalog), 12)

    def test_plan_excludes_completed(self):
        result = PlanGenerator(self.catalog).generate(
            self.program, self.profile.completed, Term.parse("Fall 2027"))
        for code in self.profile.completed:
            self.assertNotIn(code, result.plan.codes())

    def test_check_plan_flags_order_violation(self):
        plan = Plan(entries=[
            PlanEntry("CS201", Term.parse("Fall 2027")),
            PlanEntry("CS102", Term.parse("Spring 2028")),
        ])
        problems = check_plan(plan, self.catalog, ["CS101"])
        self.assertTrue(any("earlier term" in p for p in problems))

    def test_check_plan_flags_wrong_season(self):
        plan = Plan(entries=[PlanEntry("CS303", Term.parse("Fall 2027"))])
        problems = check_plan(plan, self.catalog, ["CS101", "CS102", "CS201"])
        self.assertTrue(any("not offered" in p for p in problems))

    def test_plan_add_remove_duplicate(self):
        plan = Plan()
        plan.add(PlanEntry("CS101", Term.parse("Fall 2027")))
        with self.assertRaises(Exception):
            plan.add(PlanEntry("CS101", Term.parse("Spring 2028")))
        plan.remove("CS101")
        self.assertEqual(plan.codes(), [])

    def test_plan_round_trip(self):
        result = PlanGenerator(self.catalog).generate(
            self.program, self.profile.completed, Term.parse("Fall 2027"))
        restored = Plan.from_dict(result.plan.to_dict())
        self.assertEqual(restored.codes(), result.plan.codes())


class TestDegree(unittest.TestCase):
    def setUp(self):
        self.catalog = build_sample_catalog()
        self.program = build_sample_program()

    def test_audit_partial(self):
        audit = audit_degree(self.program, self.catalog,
                             build_sample_profile().completed)
        self.assertEqual(audit.earned_credits, 12)
        self.assertFalse(audit.can_graduate)
        self.assertIn("CS102", audit.required_remaining)
        humanities = [g for g in audit.groups if g.name == "Humanities"][0]
        self.assertEqual(humanities.earned_credits, 3)

    def test_audit_graduation_ready(self):
        completed = {code: "A" for code in self.catalog.codes()}
        audit = audit_degree(self.program, self.catalog, completed)
        self.assertTrue(audit.can_graduate)
        self.assertEqual(audit.percent_complete, 100.0)

    def test_audit_failed_course_not_counted(self):
        audit = audit_degree(self.program, self.catalog, {"CS101": "F"})
        self.assertIn("CS101", audit.required_remaining)
        self.assertEqual(audit.earned_credits, 0)

    def test_audit_unknown_completed(self):
        audit = audit_degree(self.program, self.catalog, {"ZZZ999": "A"})
        self.assertEqual(audit.unknown_completed, ["ZZZ999"])


class TestAnalyticsRecommendations(unittest.TestCase):
    def setUp(self):
        self.catalog = build_sample_catalog()
        self.program = build_sample_program()
        self.profile = build_sample_profile()

    def test_bottlenecks_sorted(self):
        ranked = bottleneck_courses(self.catalog, limit=5)
        counts = [count for _, count in ranked]
        self.assertEqual(counts, sorted(counts, reverse=True))

    def test_catalog_summary(self):
        summary = catalog_summary(self.catalog)
        self.assertEqual(summary["course_count"], len(self.catalog))
        self.assertIn("Computing", summary["departments"])

    def test_department_distribution(self):
        dist = department_distribution(["CS101", "CS102", "MATH101"], self.catalog)
        self.assertEqual(dist["Computing"], 6)
        self.assertEqual(dist["Mathematics"], 3)

    def test_workload_label(self):
        self.assertEqual(workload_label(3, 2), "light")
        self.assertEqual(workload_label(18, 20), "very heavy")

    def test_credits_per_term(self):
        result = PlanGenerator(self.catalog).generate(
            self.program, self.profile.completed, Term.parse("Fall 2027"))
        per_term = credits_per_term(result.plan, self.catalog)
        self.assertAlmostEqual(sum(per_term.values()),
                               result.plan.total_credits(self.catalog))

    def test_recommendations_rank_required_first(self):
        recs = recommend_next(self.catalog, self.profile.completed, self.program)
        self.assertTrue(recs)
        self.assertIn(recs[0].course.code, self.program.required_codes)
        self.assertTrue(recs[0].reasons)

    def test_recommendations_season_filter(self):
        recs = recommend_next(self.catalog, ["CS101", "CS102", "CS201"],
                              self.program, season="Fall")
        self.assertNotIn("CS303", [r.course.code for r in recs])

    def test_explain_blockers(self):
        blockers = explain_blockers(self.catalog, "CS301", ["CS101"])
        self.assertTrue(any("CS201" in b for b in blockers))


if __name__ == "__main__":
    unittest.main()
