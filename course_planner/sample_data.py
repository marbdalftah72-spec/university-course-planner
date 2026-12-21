"""A realistic built-in catalog and degree program for demos and tests."""
from __future__ import annotations

from .catalog import Catalog
from .config import PlannerConfig
from .models import Course, DegreeProgram, LearnerProfile, RequirementGroup
from .utils import parse_time


def _course(code, title, department, level, credits=3.0, prereqs=(), coreqs=(),
            terms=("Fall", "Spring"), days=(), start=None, end=None,
            difficulty=3, tags=(), description=""):
    return Course(code=code, title=title, credits=credits, department=department,
                  level=level, prerequisites=tuple(prereqs), corequisites=tuple(coreqs),
                  terms_offered=tuple(terms), meeting_days=tuple(days),
                  start_minute=parse_time(start) if start else None,
                  end_minute=parse_time(end) if end else None,
                  difficulty=difficulty, tags=tuple(tags), description=description)


def build_sample_catalog() -> Catalog:
    courses = [
        _course("MATH101", "College Algebra", "Mathematics", 100, days=("Mon", "Wed"),
                start="09:00", end="10:15", difficulty=2, tags=("quantitative",)),
        _course("MATH151", "Calculus I", "Mathematics", 150, prereqs=("MATH101",),
                days=("Mon", "Wed", "Fri"), start="10:30", end="11:20", difficulty=4,
                tags=("quantitative", "calculus")),
        _course("MATH152", "Calculus II", "Mathematics", 150, prereqs=("MATH151",),
                days=("Mon", "Wed", "Fri"), start="10:30", end="11:20", difficulty=4,
                tags=("quantitative", "calculus")),
        _course("MATH251", "Linear Algebra", "Mathematics", 250, prereqs=("MATH152",),
                days=("Tue", "Thu"), start="09:00", end="10:15", difficulty=4,
                tags=("quantitative", "proof")),
        _course("MATH301", "Probability", "Mathematics", 300, prereqs=("MATH152",),
                terms=("Fall",), days=("Tue", "Thu"), start="11:00", end="12:15",
                difficulty=4, tags=("quantitative", "statistics")),
        _course("STAT201", "Introductory Statistics", "Statistics", 200,
                prereqs=("MATH101",), days=("Tue", "Thu"), start="13:00", end="14:15",
                difficulty=3, tags=("quantitative", "statistics")),
        _course("CS101", "Introduction to Computing", "Computing", 100,
                days=("Mon", "Wed"), start="13:00", end="14:15", difficulty=2,
                tags=("programming", "foundations")),
        _course("CS102", "Programming Fundamentals", "Computing", 100,
                prereqs=("CS101",), days=("Mon", "Wed"), start="14:30", end="15:45",
                difficulty=3, tags=("programming",)),
        _course("CS201", "Data Structures", "Computing", 200, prereqs=("CS102",),
                days=("Tue", "Thu"), start="09:00", end="10:15", difficulty=4,
                tags=("programming", "algorithms")),
        _course("CS202", "Discrete Structures", "Computing", 200,
                prereqs=("CS102", "MATH101"), days=("Tue", "Thu"), start="10:30",
                end="11:45", difficulty=4, tags=("proof", "algorithms")),
        _course("CS301", "Algorithms", "Computing", 300, prereqs=("CS201", "CS202"),
                terms=("Fall", "Spring"), days=("Mon", "Wed"), start="11:00",
                end="12:15", difficulty=5, tags=("algorithms", "theory")),
        _course("CS302", "Databases", "Computing", 300, prereqs=("CS201",),
                days=("Tue", "Thu"), start="13:00", end="14:15", difficulty=3,
                tags=("data", "systems")),
        _course("CS303", "Operating Systems", "Computing", 300, prereqs=("CS201",),
                terms=("Spring",), days=("Mon", "Wed"), start="15:00", end="16:15",
                difficulty=5, tags=("systems",)),
        _course("CS401", "Machine Learning", "Computing", 400,
                prereqs=("CS301", "MATH251", "STAT201"), terms=("Fall",),
                days=("Tue", "Thu"), start="15:00", end="16:15", difficulty=5,
                tags=("data", "ai")),
        _course("CS402", "Software Engineering", "Computing", 400, prereqs=("CS302",),
                days=("Wed",), start="17:00", end="19:30", difficulty=3,
                tags=("systems", "teamwork")),
        _course("CS490", "Capstone Project", "Computing", 400,
                prereqs=("CS301", "CS402"), terms=("Spring",), days=("Fri",),
                start="13:00", end="15:30", difficulty=4, tags=("teamwork", "project")),
        _course("ENG101", "College Writing", "English", 100, days=("Tue", "Thu"),
                start="08:00", end="09:15", difficulty=2, tags=("writing",)),
        _course("ENG201", "Technical Writing", "English", 200, prereqs=("ENG101",),
                days=("Tue", "Thu"), start="08:00", end="09:15", difficulty=2,
                tags=("writing",)),
        _course("HIST101", "World History Survey", "History", 100,
                days=("Mon", "Wed"), start="08:00", end="09:15", difficulty=2,
                tags=("humanities",)),
        _course("PHIL101", "Introduction to Ethics", "Philosophy", 100,
                days=("Fri",), start="10:00", end="12:30", difficulty=2,
                tags=("humanities", "ethics")),
        _course("ECON101", "Principles of Microeconomics", "Economics", 100,
                days=("Mon", "Wed"), start="16:30", end="17:45", difficulty=3,
                tags=("social-science",)),
        _course("PSYC101", "General Psychology", "Psychology", 100,
                days=("Tue", "Thu"), start="16:30", end="17:45", difficulty=2,
                tags=("social-science",)),
        _course("BIO101", "General Biology", "Biology", 100, credits=4.0,
                days=("Mon", "Wed", "Fri"), start="08:00", end="08:50", difficulty=3,
                tags=("science", "lab")),
        _course("CHEM101", "General Chemistry", "Chemistry", 100, credits=4.0,
                prereqs=("MATH101",), days=("Tue", "Thu"), start="08:00", end="09:15",
                difficulty=4, tags=("science", "lab")),
        _course("PHYS201", "University Physics I", "Physics", 200, credits=4.0,
                prereqs=("MATH151",), days=("Mon", "Wed", "Fri"), start="12:30",
                end="13:20", difficulty=5, tags=("science", "quantitative")),
        _course("ART101", "Drawing Foundations", "Art", 100, days=("Fri",),
                start="13:00", end="15:30", difficulty=1, tags=("arts",)),
        _course("MUS101", "Music Appreciation", "Music", 100, terms=("Fall", "Spring", "Summer"),
                difficulty=1, tags=("arts", "humanities")),
        _course("LANG101", "Elementary Spanish I", "Languages", 100,
                days=("Mon", "Tue", "Wed", "Thu"), start="12:00", end="12:50",
                difficulty=2, tags=("language",)),
    ]
    return Catalog(courses)


def build_sample_program() -> DegreeProgram:
    return DegreeProgram(
        name="BSc Computing",
        total_credits=72,
        department="Computing",
        required_codes=("MATH101", "MATH151", "MATH152", "MATH251", "STAT201",
                        "CS101", "CS102", "CS201", "CS202", "CS301", "CS302",
                        "CS402", "CS490", "ENG101", "ENG201"),
        groups=(
            RequirementGroup("Advanced computing", 6,
                             ("CS303", "CS401", "MATH301")),
            RequirementGroup("Humanities", 6,
                             ("HIST101", "PHIL101", "MUS101", "ART101")),
            RequirementGroup("Social science", 3, ("ECON101", "PSYC101")),
            RequirementGroup("Natural science", 4, ("BIO101", "CHEM101", "PHYS201")),
        ),
        min_gpa=2.0,
    )


def build_sample_profile() -> LearnerProfile:
    return LearnerProfile(
        name="Alex Example",
        program_name="BSc Computing",
        completed={"MATH101": "A", "CS101": "A-", "ENG101": "B+", "HIST101": "B"},
        target_graduation="Spring 2029",
    )


def build_sample_workspace() -> dict:
    return {"catalog": build_sample_catalog(), "program": build_sample_program(),
            "profile": build_sample_profile(), "plan": None,
            "config": PlannerConfig()}
