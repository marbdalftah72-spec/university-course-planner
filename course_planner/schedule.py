"""Weekly timetable construction and conflict detection."""
from __future__ import annotations

from dataclasses import dataclass
from collections.abc import Iterable

from .errors import ScheduleConflictError
from .models import Course
from .utils import DAY_ORDER, format_time


@dataclass(frozen=True)
class Conflict:
    first: str
    second: str
    day: str
    overlap_minutes: int

    def describe(self) -> str:
        return (f"{self.first} overlaps {self.second} on {self.day} "
                f"by {self.overlap_minutes} minutes")


def courses_conflict(a: Course, b: Course) -> list[Conflict]:
    if a.start_minute is None or b.start_minute is None:
        return []
    shared_days = sorted(set(a.meeting_days) & set(b.meeting_days),
                         key=lambda d: DAY_ORDER[d])
    overlap = min(a.end_minute, b.end_minute) - max(a.start_minute, b.start_minute)
    if overlap <= 0:
        return []
    return [Conflict(a.code, b.code, day, overlap) for day in shared_days]


def find_conflicts(courses: Iterable[Course]) -> list[Conflict]:
    course_list = list(courses)
    conflicts: list[Conflict] = []
    for i, first in enumerate(course_list):
        for second in course_list[i + 1:]:
            conflicts.extend(courses_conflict(first, second))
    return conflicts


def has_conflict(courses: Iterable[Course]) -> bool:
    return bool(find_conflicts(courses))


def assert_no_conflicts(courses: Iterable[Course]) -> None:
    conflicts = find_conflicts(courses)
    if conflicts:
        raise ScheduleConflictError("; ".join(c.describe() for c in conflicts))


def weekly_minutes(courses: Iterable[Course]) -> int:
    return sum(c.weekly_minutes for c in courses)


def busy_by_day(courses: Iterable[Course]) -> dict[str, list[tuple[int, int, str]]]:
    busy: dict[str, list[tuple[int, int, str]]] = {day: [] for day in DAY_ORDER}
    for course in courses:
        if course.start_minute is None:
            continue
        for day in course.meeting_days:
            busy[day].append((course.start_minute, course.end_minute, course.code))
    for day in busy:
        busy[day].sort()
    return {day: slots for day, slots in busy.items() if slots}


def free_gaps(courses: Iterable[Course], day: str,
              day_start: int = 8 * 60, day_end: int = 20 * 60) -> list[tuple[int, int]]:
    """Free intervals on one day between ``day_start`` and ``day_end``."""
    slots = sorted((s, e) for s, e, _ in busy_by_day(courses).get(day, []))
    gaps: list[tuple[int, int]] = []
    cursor = day_start
    for start, end in slots:
        if start > cursor:
            gaps.append((cursor, min(start, day_end)))
        cursor = max(cursor, end)
        if cursor >= day_end:
            break
    if cursor < day_end:
        gaps.append((cursor, day_end))
    return [(s, e) for s, e in gaps if e > s]


def earliest_start(courses: Iterable[Course]) -> str | None:
    starts = [c.start_minute for c in courses if c.start_minute is not None]
    return format_time(min(starts)) if starts else None


def latest_end(courses: Iterable[Course]) -> str | None:
    ends = [c.end_minute for c in courses if c.end_minute is not None]
    return format_time(max(ends)) if ends else None


def timetable_lines(courses: Iterable[Course]) -> list[str]:
    lines: list[str] = []
    busy = busy_by_day(courses)
    for day in sorted(busy, key=lambda d: DAY_ORDER[d]):
        for start, end, code in busy[day]:
            lines.append(f"{day} {format_time(start)}-{format_time(end)}  {code}")
    async_courses = [c.code for c in courses if c.start_minute is None]
    for code in sorted(async_courses):
        lines.append(f"Async  {code}")
    return lines
