import unittest

from course_planner.config import PlannerConfig
from course_planner.errors import ValidationError
from course_planner.models import Course, DegreeProgram, LearnerProfile, RequirementGroup, Term
from course_planner.utils import (format_time, next_term, normalize_code, parse_time,
                                  percent, slugify, term_sequence, unique_preserving_order)


class TestUtils(unittest.TestCase):
    def test_normalize_code_compact(self):
        self.assertEqual(normalize_code(" cs 101 "), "CS101")

    def test_normalize_code_rejects_bad(self):
        with self.assertRaises(ValidationError):
            normalize_code("!!!")

    def test_parse_and_format_time(self):
        self.assertEqual(parse_time("09:30"), 570)
        self.assertEqual(format_time(570), "09:30")

    def test_parse_time_rejects_out_of_range(self):
        with self.assertRaises(ValidationError):
            parse_time("25:00")

    def test_next_term_wraps_year(self):
        self.assertEqual(next_term(2027, "Winter"), (2028, "Spring"))

    def test_term_sequence_skips_summer(self):
        seq = term_sequence(2027, "Fall", 3, include_summer=False)
        self.assertEqual(seq, [(2027, "Fall"), (2028, "Spring"), (2028, "Fall")])

    def test_term_sequence_includes_summer(self):
        seq = term_sequence(2028, "Spring", 3)
        self.assertEqual(seq, [(2028, "Spring"), (2028, "Summer"), (2028, "Fall")])

    def test_slugify_and_percent(self):
        self.assertEqual(slugify("BSc Computing!"), "bsc-computing")
        self.assertEqual(percent(30, 120), 25.0)
        self.assertEqual(percent(5, 0), 100.0)

    def test_unique_preserving_order(self):
        self.assertEqual(unique_preserving_order([3, 1, 3, 2, 1]), [3, 1, 2])


class TestModels(unittest.TestCase):
    def test_course_normalizes_fields(self):
        course = Course(code="cs 201", title=" Data Structures ", prerequisites=("cs102",),
                        meeting_days=("tuesday",), start_minute=540, end_minute=615,
                        tags=("Algorithms",))
        self.assertEqual(course.code, "CS201")
        self.assertEqual(course.title, "Data Structures")
        self.assertEqual(course.prerequisites, ("CS102",))
        self.assertEqual(course.meeting_days, ("Tue",))
        self.assertEqual(course.tags, ("algorithms",))
        self.assertEqual(course.weekly_minutes, 75)

    def test_course_rejects_self_prerequisite(self):
        with self.assertRaises(ValidationError):
            Course(code="CS101", title="X", prerequisites=("CS101",))

    def test_course_rejects_bad_credits(self):
        with self.assertRaises(ValidationError):
            Course(code="CS101", title="X", credits=0)

    def test_course_rejects_inverted_meeting(self):
        with self.assertRaises(ValidationError):
            Course(code="CS101", title="X", meeting_days=("Mon",),
                   start_minute=600, end_minute=540)

    def test_course_round_trip(self):
        course = Course(code="MATH151", title="Calculus I", prerequisites=("MATH101",),
                        tags=("calculus",))
        self.assertEqual(Course.from_dict(course.to_dict()), course)

    def test_course_from_dict_rejects_unknown_field(self):
        with self.assertRaises(ValidationError):
            Course.from_dict({"code": "CS101", "title": "X", "bogus": 1})

    def test_course_seats(self):
        course = Course(code="CS101", title="X", capacity=30, enrolled=30)
        self.assertTrue(course.is_full)
        self.assertEqual(course.seats_left, 0)

    def test_term_parse_and_order(self):
        self.assertLess(Term.parse("Spring 2028"), Term.parse("Fall 2028"))
        self.assertEqual(Term.parse("Fall 2027").name, "Fall 2027")

    def test_term_parse_rejects_garbage(self):
        with self.assertRaises(ValidationError):
            Term.parse("2027 Fall")

    def test_program_referenced_codes(self):
        program = DegreeProgram(name="P", total_credits=60, required_codes=("CS101",),
                                groups=(RequirementGroup("G", 3, ("ART101",)),))
        self.assertEqual(program.all_referenced_codes(), {"CS101", "ART101"})
        self.assertEqual(DegreeProgram.from_dict(program.to_dict()), program)

    def test_profile_records_completion(self):
        profile = LearnerProfile(name="Alex", completed={"cs101": "a"})
        self.assertTrue(profile.has_completed("CS101"))
        profile.record_completion("MATH101", "b+")
        self.assertEqual(profile.completed["MATH101"], "B+")


class TestConfig(unittest.TestCase):
    def test_defaults_valid(self):
        self.assertEqual(PlannerConfig().max_credits_per_term, 18.0)

    def test_overrides(self):
        config = PlannerConfig().with_overrides(max_terms=8)
        self.assertEqual(config.max_terms, 8)

    def test_unknown_override_rejected(self):
        with self.assertRaises(ValidationError):
            PlannerConfig().with_overrides(nope=1)

    def test_invalid_credit_bounds(self):
        with self.assertRaises(ValidationError):
            PlannerConfig(min_credits_per_term=20, max_credits_per_term=18)


if __name__ == "__main__":
    unittest.main()
