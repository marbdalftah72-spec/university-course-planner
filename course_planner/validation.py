"""Cross-object validation for catalogs, programs, and plans."""
from __future__ import annotations

from collections.abc import Iterable

from .errors import ValidationError
from .models import Course, DegreeProgram, PlanEntry
from .utils import normalize_code


def validate_grade(grade: str) -> str:
    from .grades import GRADE_POINTS
    value = str(grade).strip().upper()
    if value not in GRADE_POINTS:
        raise ValidationError(f"Unknown grade: {grade!r}")
    return value


def validate_course_references(courses: Iterable[Course]) -> list[str]:
    """Return human-readable problems with prerequisite/corequisite links."""
    course_list = list(courses)
    codes = {c.code for c in course_list}
    problems: list[str] = []
    for course in course_list:
        for ref in course.prerequisites:
            if ref not in codes:
                problems.append(f"{course.code} prerequisite {ref} is not in the catalog")
        for ref in course.corequisites:
            if ref not in codes:
                problems.append(f"{course.code} corequisite {ref} is not in the catalog")
            if ref == course.code:
                problems.append(f"{course.code} cannot be its own corequisite")
        if not course.terms_offered:
            problems.append(f"{course.code} is never offered")
    return problems


def validate_program(program: DegreeProgram, known_codes: Iterable[str]) -> list[str]:
    known = {normalize_code(c) for c in known_codes}
    problems = []
    for code in sorted(program.all_referenced_codes() - known):
        problems.append(f"Program references unknown course {code}")
    required_credits_note = program.total_credits
    if required_credits_note <= 0:
        problems.append("Program total credits must be positive")
    for group in program.groups:
        if group.min_credits > 0 and not group.course_codes:
            problems.append(f"Group {group.name!r} requires credits but lists no courses")
    return problems


def validate_plan_entries(entries: Iterable[PlanEntry],
                          known_codes: Iterable[str]) -> list[str]:
    known = {normalize_code(c) for c in known_codes}
    problems: list[str] = []
    seen: dict[str, int] = {}
    for entry in entries:
        if entry.course_code not in known:
            problems.append(f"Plan references unknown course {entry.course_code}")
        seen[entry.course_code] = seen.get(entry.course_code, 0) + 1
        if entry.status == "completed" and entry.grade:
            try:
                validate_grade(entry.grade)
            except ValidationError as exc:
                problems.append(str(exc))
    for code, count in sorted(seen.items()):
        if count > 1:
            problems.append(f"Course {code} appears {count} times in the plan")
    return problems


def ensure_no_problems(problems: Iterable[str], context: str = "validation") -> None:
    problems = list(problems)
    if problems:
        raise ValidationError(f"{context} failed: " + "; ".join(problems))
