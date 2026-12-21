"""Text and Markdown reports for plans, audits, catalogs, and timetables."""
from __future__ import annotations

from collections.abc import Iterable

from .analytics import catalog_summary, term_workloads
from .catalog import Catalog
from .degree import AuditResult
from .models import Course
from .planner import Plan
from .schedule import timetable_lines


def _credits(value: float) -> str:
    return f"{value:g}"


def course_line(course: Course) -> str:
    return (f"{course.code}  {course.title}  ({_credits(course.credits)} credits, "
            f"{course.department}, level {course.level}, {course.meeting_label})")


def catalog_report(catalog: Catalog, markdown: bool = True) -> str:
    summary = catalog_summary(catalog)
    lines: list[str] = []
    title = "Course Catalog"
    lines.append(f"# {title}" if markdown else title)
    lines.append("")
    lines.append(f"- Courses: {summary['course_count']}")
    lines.append(f"- Total credits represented: {_credits(summary['total_credits'])}")
    lines.append(f"- Departments: {', '.join(summary['departments']) or 'none'}")
    lines.append("")
    current_department = None
    for course in sorted(catalog.all(), key=lambda c: (c.department, c.code)):
        if course.department != current_department:
            current_department = course.department
            lines.append(f"## {current_department}" if markdown else current_department)
            lines.append("")
        prefix = "- " if markdown else "  "
        lines.append(prefix + course_line(course))
        if course.prerequisites:
            lines.append(f"  Prerequisites: {', '.join(course.prerequisites)}")
    return "\n".join(lines).rstrip() + "\n"


def plan_report(plan: Plan, catalog: Catalog, markdown: bool = True) -> str:
    lines: list[str] = []
    title = f"Degree Plan: {plan.program_name or 'Untitled program'}"
    lines.append(f"# {title}" if markdown else title)
    lines.append("")
    lines.append(f"Total planned credits: {_credits(plan.total_credits(catalog))}")
    lines.append("")
    workloads = {row["term"]: row for row in term_workloads(plan, catalog)}
    for term, entries in plan.by_term().items():
        row = workloads.get(term.name, {})
        heading = (f"{term.name} — {_credits(row.get('credits', 0))} credits "
                   f"({row.get('label', 'moderate')} workload)")
        lines.append(f"## {heading}" if markdown else heading)
        lines.append("")
        for entry in entries:
            course = catalog.find(entry.course_code)
            if course is None:
                lines.append(f"- {entry.course_code} (not in catalog)")
            else:
                lines.append(f"- {course_line(course)} [{entry.status}]")
        lines.append("")
    if not plan.entries:
        lines.append("No courses are planned yet.")
    return "\n".join(lines).rstrip() + "\n"


def audit_report(audit: AuditResult, markdown: bool = True) -> str:
    lines: list[str] = []
    title = f"Degree Audit: {audit.program_name}"
    lines.append(f"# {title}" if markdown else title)
    lines.append("")
    lines.append(f"- Progress: {_credits(audit.earned_credits)}/"
                 f"{_credits(audit.total_credits)} credits "
                 f"({audit.percent_complete:g}%)")
    lines.append(f"- Credits remaining: {_credits(audit.credits_remaining)}")
    lines.append(f"- GPA: {audit.gpa:.2f} (minimum {audit.min_gpa:.2f})")
    lines.append(f"- Ready to graduate: {'yes' if audit.can_graduate else 'no'}")
    lines.append("")
    lines.append("## Required courses" if markdown else "Required courses")
    lines.append("")
    lines.append(f"- Completed: {', '.join(audit.required_completed) or 'none'}")
    lines.append(f"- Remaining: {', '.join(audit.required_remaining) or 'none'}")
    for group in audit.groups:
        lines.append("")
        heading = f"Requirement group: {group.name}"
        lines.append(f"## {heading}" if markdown else heading)
        lines.append("")
        lines.append(f"- {_credits(group.earned_credits)}/"
                     f"{_credits(group.required_credits)} credits "
                     f"({group.percent_complete:g}%), "
                     f"{'satisfied' if group.satisfied else 'not yet satisfied'}")
        if group.remaining_codes:
            lines.append(f"- Options remaining: {', '.join(group.remaining_codes)}")
    if audit.unknown_completed:
        lines.append("")
        lines.append("Completed codes missing from the catalog: "
                     + ", ".join(audit.unknown_completed))
    return "\n".join(lines).rstrip() + "\n"


def timetable_report(courses: Iterable[Course], term_name: str = "") -> str:
    course_list = list(courses)
    title = f"Timetable{': ' + term_name if term_name else ''}"
    lines = [f"# {title}", ""]
    lines.extend(f"- {line}" for line in timetable_lines(course_list))
    if not course_list:
        lines.append("No courses scheduled.")
    return "\n".join(lines).rstrip() + "\n"
