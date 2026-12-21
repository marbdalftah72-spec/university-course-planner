"""In-memory course catalog with indexing and mutation operations."""
from __future__ import annotations

from collections.abc import Iterable, Iterator

from .errors import DuplicateError, NotFoundError
from .models import Course
from .utils import normalize_code
from .validation import validate_course_references


class Catalog:
    def __init__(self, courses: Iterable[Course] = ()):
        self._courses: dict[str, Course] = {}
        for course in courses:
            self.add(course)

    def __len__(self) -> int:
        return len(self._courses)

    def __contains__(self, code: object) -> bool:
        try:
            return normalize_code(code) in self._courses  # type: ignore[arg-type]
        except Exception:
            return False

    def __iter__(self) -> Iterator[Course]:
        return iter(self.all())

    def add(self, course: Course, replace: bool = False) -> Course:
        if course.code in self._courses and not replace:
            raise DuplicateError(f"Course {course.code} already exists")
        self._courses[course.code] = course
        return course

    def add_many(self, courses: Iterable[Course], replace: bool = False) -> int:
        count = 0
        for course in courses:
            self.add(course, replace=replace)
            count += 1
        return count

    def get(self, code: str) -> Course:
        key = normalize_code(code)
        try:
            return self._courses[key]
        except KeyError as exc:
            raise NotFoundError(f"Course {key} not found") from exc

    def find(self, code: str) -> Course | None:
        try:
            return self._courses.get(normalize_code(code))
        except Exception:
            return None

    def remove(self, code: str) -> Course:
        key = normalize_code(code)
        try:
            return self._courses.pop(key)
        except KeyError as exc:
            raise NotFoundError(f"Course {key} not found") from exc

    def all(self) -> list[Course]:
        return [self._courses[k] for k in sorted(self._courses)]

    def codes(self) -> list[str]:
        return sorted(self._courses)

    def by_department(self, department: str) -> list[Course]:
        wanted = department.strip().lower()
        return [c for c in self.all() if c.department.lower() == wanted]

    def departments(self) -> list[str]:
        return sorted({c.department for c in self._courses.values()})

    def by_level(self, minimum: int = 100, maximum: int = 999) -> list[Course]:
        return [c for c in self.all() if minimum <= c.level <= maximum]

    def by_tag(self, tag: str) -> list[Course]:
        wanted = tag.strip().lower()
        return [c for c in self.all() if wanted in c.tags]

    def offered_in(self, season: str) -> list[Course]:
        return [c for c in self.all() if c.offered_in(season)]

    def dependents(self, code: str) -> list[Course]:
        key = normalize_code(code)
        return [c for c in self.all() if key in c.prerequisites]

    def total_credits(self) -> float:
        return round(sum(c.credits for c in self._courses.values()), 2)

    def problems(self) -> list[str]:
        return validate_course_references(self.all())

    def to_dict(self) -> dict:
        return {"courses": [c.to_dict() for c in self.all()]}

    @classmethod
    def from_dict(cls, data: dict) -> "Catalog":
        return cls(Course.from_dict(item) for item in data.get("courses", []))

    def copy(self) -> "Catalog":
        return Catalog(self.all())
