"""CSV and JSON import/export for course catalogs and plans."""
from __future__ import annotations

import csv
import io
import json

from .catalog import Catalog
from .errors import ValidationError
from .models import Course
from .planner import Plan
from .utils import format_time, parse_time

CSV_FIELDS = ["code", "title", "credits", "department", "level", "prerequisites",
              "corequisites", "terms_offered", "meeting_days", "start", "end",
              "difficulty", "tags", "description"]


def _split(value: str) -> tuple[str, ...]:
    return tuple(part.strip() for part in str(value or "").split(";") if part.strip())


def courses_to_csv(catalog: Catalog) -> str:
    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=CSV_FIELDS)
    writer.writeheader()
    for course in catalog.all():
        writer.writerow({
            "code": course.code, "title": course.title, "credits": course.credits,
            "department": course.department, "level": course.level,
            "prerequisites": ";".join(course.prerequisites),
            "corequisites": ";".join(course.corequisites),
            "terms_offered": ";".join(course.terms_offered),
            "meeting_days": ";".join(course.meeting_days),
            "start": format_time(course.start_minute) if course.start_minute is not None else "",
            "end": format_time(course.end_minute) if course.end_minute is not None else "",
            "difficulty": course.difficulty, "tags": ";".join(course.tags),
            "description": course.description,
        })
    return buffer.getvalue()


def courses_from_csv(text: str) -> Catalog:
    reader = csv.DictReader(io.StringIO(text))
    if reader.fieldnames is None or "code" not in reader.fieldnames:
        raise ValidationError("CSV must have a header row including a code column")
    catalog = Catalog()
    for line_number, row in enumerate(reader, start=2):
        if not row.get("code"):
            continue
        try:
            start = parse_time(row["start"]) if row.get("start") else None
            end = parse_time(row["end"]) if row.get("end") else None
            course = Course(
                code=row["code"], title=row.get("title") or row["code"],
                credits=float(row.get("credits") or 3),
                department=row.get("department") or "General",
                level=int(row.get("level") or 100),
                prerequisites=_split(row.get("prerequisites", "")),
                corequisites=_split(row.get("corequisites", "")),
                terms_offered=_split(row.get("terms_offered", "")) or ("Fall", "Spring"),
                meeting_days=_split(row.get("meeting_days", "")),
                start_minute=start, end_minute=end,
                difficulty=int(row.get("difficulty") or 3),
                tags=_split(row.get("tags", "")),
                description=row.get("description") or "")
        except (ValueError, ValidationError) as exc:
            raise ValidationError(f"CSV line {line_number}: {exc}") from exc
        catalog.add(course)
    return catalog


def catalog_to_json(catalog: Catalog) -> str:
    return json.dumps(catalog.to_dict(), indent=2, sort_keys=True) + "\n"


def catalog_from_json(text: str) -> Catalog:
    try:
        data = json.loads(text)
    except json.JSONDecodeError as exc:
        raise ValidationError(f"Invalid catalog JSON: {exc}") from exc
    if isinstance(data, list):
        data = {"courses": data}
    return Catalog.from_dict(data)


def plan_to_csv(plan: Plan, catalog: Catalog) -> str:
    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(["term", "code", "title", "credits", "status", "grade"])
    for term, entries in plan.by_term().items():
        for entry in entries:
            course = catalog.find(entry.course_code)
            writer.writerow([term.name, entry.course_code,
                             course.title if course else "",
                             course.credits if course else "",
                             entry.status, entry.grade or ""])
    return buffer.getvalue()
