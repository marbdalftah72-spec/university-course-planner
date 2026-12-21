"""Core domain models for courses, terms, plans, and degree programs."""
from __future__ import annotations

from dataclasses import asdict, dataclass, field

from .errors import ValidationError
from .utils import format_time, normalize_code, normalize_day, normalize_season, term_key

STATUSES = ("planned", "in_progress", "completed", "dropped", "waitlisted")


@dataclass(frozen=True)
class Course:
    code: str
    title: str
    credits: float = 3.0
    department: str = "General"
    level: int = 100
    prerequisites: tuple[str, ...] = ()
    corequisites: tuple[str, ...] = ()
    terms_offered: tuple[str, ...] = ("Fall", "Spring")
    meeting_days: tuple[str, ...] = ()
    start_minute: int | None = None
    end_minute: int | None = None
    difficulty: int = 3
    tags: tuple[str, ...] = ()
    description: str = ""
    capacity: int | None = None
    enrolled: int = 0

    def __post_init__(self):
        object.__setattr__(self, "code", normalize_code(self.code))
        if not str(self.title).strip():
            raise ValidationError("Course title must not be empty")
        object.__setattr__(self, "title", str(self.title).strip())
        if not (0 < float(self.credits) <= 12):
            raise ValidationError("Course credits must be in (0, 12]")
        if not (100 <= int(self.level) <= 999):
            raise ValidationError("Course level must be between 100 and 999")
        object.__setattr__(self, "prerequisites",
                           tuple(normalize_code(c) for c in self.prerequisites))
        object.__setattr__(self, "corequisites",
                           tuple(normalize_code(c) for c in self.corequisites))
        if self.code in self.prerequisites:
            raise ValidationError("A course cannot be its own prerequisite")
        object.__setattr__(self, "terms_offered",
                           tuple(normalize_season(s) for s in self.terms_offered))
        object.__setattr__(self, "meeting_days",
                           tuple(normalize_day(d) for d in self.meeting_days))
        if (self.start_minute is None) != (self.end_minute is None):
            raise ValidationError("Meeting start and end must be given together")
        if self.start_minute is not None:
            if not (0 <= self.start_minute < self.end_minute <= 24 * 60):
                raise ValidationError("Meeting end must be after its start")
            if not self.meeting_days:
                raise ValidationError("A timed course needs at least one meeting day")
        if not (1 <= int(self.difficulty) <= 5):
            raise ValidationError("Difficulty must be between 1 and 5")
        object.__setattr__(self, "tags",
                           tuple(str(t).strip().lower() for t in self.tags if str(t).strip()))
        if self.capacity is not None and self.capacity < 0:
            raise ValidationError("Capacity must not be negative")
        if self.enrolled < 0:
            raise ValidationError("Enrolled count must not be negative")

    @property
    def meeting_label(self) -> str:
        if self.start_minute is None:
            return "Asynchronous"
        days = "/".join(self.meeting_days)
        return f"{days} {format_time(self.start_minute)}-{format_time(self.end_minute)}"

    @property
    def weekly_minutes(self) -> int:
        if self.start_minute is None:
            return 0
        return (self.end_minute - self.start_minute) * len(self.meeting_days)

    @property
    def seats_left(self) -> int | None:
        if self.capacity is None:
            return None
        return max(0, self.capacity - self.enrolled)

    @property
    def is_full(self) -> bool:
        return self.capacity is not None and self.enrolled >= self.capacity

    def offered_in(self, season: str) -> bool:
        return normalize_season(season) in self.terms_offered

    def to_dict(self) -> dict:
        data = asdict(self)
        for key in ("prerequisites", "corequisites", "terms_offered", "meeting_days", "tags"):
            data[key] = list(data[key])
        return data

    @classmethod
    def from_dict(cls, data: dict) -> "Course":
        if not isinstance(data, dict):
            raise ValidationError("Course data must be an object")
        allowed = set(cls.__dataclass_fields__)  # type: ignore[attr-defined]
        unknown = set(data) - allowed
        if unknown:
            raise ValidationError(f"Unknown course fields: {sorted(unknown)}")
        kwargs = dict(data)
        for key in ("prerequisites", "corequisites", "terms_offered", "meeting_days", "tags"):
            if key in kwargs and kwargs[key] is not None:
                kwargs[key] = tuple(kwargs[key])
        return cls(**kwargs)


@dataclass(frozen=True)
class Term:
    year: int
    season: str
    max_credits: float = 18.0

    def __post_init__(self):
        object.__setattr__(self, "season", normalize_season(self.season))
        object.__setattr__(self, "year", int(self.year))
        if not (1900 <= self.year <= 2200):
            raise ValidationError("Term year out of supported range")
        if not (0 < float(self.max_credits) <= 30):
            raise ValidationError("Term max credits must be in (0, 30]")

    @property
    def name(self) -> str:
        return f"{self.season} {self.year}"

    @property
    def key(self) -> tuple[int, int]:
        return term_key(self.year, self.season)

    def __lt__(self, other):
        if not isinstance(other, Term):
            return NotImplemented
        return self.key < other.key

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict) -> "Term":
        return cls(**data)

    @classmethod
    def parse(cls, text: str, max_credits: float = 18.0) -> "Term":
        parts = str(text).strip().split()
        if len(parts) != 2:
            raise ValidationError(f"Term must look like 'Fall 2027', got {text!r}")
        try:
            year = int(parts[1])
        except ValueError as exc:
            raise ValidationError(f"Invalid term year in {text!r}") from exc
        return cls(year=year, season=parts[0], max_credits=max_credits)


@dataclass
class PlanEntry:
    course_code: str
    term: Term
    status: str = "planned"
    grade: str | None = None
    note: str = ""

    def __post_init__(self):
        self.course_code = normalize_code(self.course_code)
        if self.status not in STATUSES:
            raise ValidationError(f"Status must be one of {STATUSES}")
        if self.grade is not None:
            self.grade = str(self.grade).strip().upper() or None

    def to_dict(self) -> dict:
        return {"course_code": self.course_code, "term": self.term.to_dict(),
                "status": self.status, "grade": self.grade, "note": self.note}

    @classmethod
    def from_dict(cls, data: dict) -> "PlanEntry":
        return cls(course_code=data["course_code"], term=Term.from_dict(data["term"]),
                   status=data.get("status", "planned"), grade=data.get("grade"),
                   note=data.get("note", ""))


@dataclass(frozen=True)
class RequirementGroup:
    name: str
    min_credits: float
    course_codes: tuple[str, ...] = ()
    min_courses: int = 0

    def __post_init__(self):
        if not str(self.name).strip():
            raise ValidationError("Requirement group needs a name")
        if float(self.min_credits) < 0 or int(self.min_courses) < 0:
            raise ValidationError("Requirement minimums must not be negative")
        object.__setattr__(self, "course_codes",
                           tuple(normalize_code(c) for c in self.course_codes))

    def to_dict(self) -> dict:
        data = asdict(self)
        data["course_codes"] = list(self.course_codes)
        return data

    @classmethod
    def from_dict(cls, data: dict) -> "RequirementGroup":
        kwargs = dict(data)
        kwargs["course_codes"] = tuple(kwargs.get("course_codes", ()))
        return cls(**kwargs)


@dataclass(frozen=True)
class DegreeProgram:
    name: str
    total_credits: float
    required_codes: tuple[str, ...] = ()
    groups: tuple[RequirementGroup, ...] = ()
    min_gpa: float = 2.0
    department: str = "General"

    def __post_init__(self):
        if not str(self.name).strip():
            raise ValidationError("Program name must not be empty")
        if float(self.total_credits) <= 0:
            raise ValidationError("Program total credits must be positive")
        if not (0.0 <= float(self.min_gpa) <= 4.0):
            raise ValidationError("Minimum GPA must be between 0 and 4")
        object.__setattr__(self, "required_codes",
                           tuple(normalize_code(c) for c in self.required_codes))
        names = [g.name for g in self.groups]
        if len(names) != len(set(names)):
            raise ValidationError("Requirement group names must be unique")

    def all_referenced_codes(self) -> set[str]:
        codes = set(self.required_codes)
        for group in self.groups:
            codes.update(group.course_codes)
        return codes

    def to_dict(self) -> dict:
        return {"name": self.name, "total_credits": self.total_credits,
                "required_codes": list(self.required_codes),
                "groups": [g.to_dict() for g in self.groups],
                "min_gpa": self.min_gpa, "department": self.department}

    @classmethod
    def from_dict(cls, data: dict) -> "DegreeProgram":
        return cls(name=data["name"], total_credits=data["total_credits"],
                   required_codes=tuple(data.get("required_codes", ())),
                   groups=tuple(RequirementGroup.from_dict(g) for g in data.get("groups", ())),
                   min_gpa=data.get("min_gpa", 2.0),
                   department=data.get("department", "General"))


@dataclass
class LearnerProfile:
    """A person whose completed work the planner tracks."""

    name: str
    program_name: str = ""
    completed: dict[str, str] = field(default_factory=dict)
    target_graduation: str = ""

    def __post_init__(self):
        if not str(self.name).strip():
            raise ValidationError("Profile name must not be empty")
        self.completed = {normalize_code(k): str(v).strip().upper()
                          for k, v in dict(self.completed).items()}

    def record_completion(self, code: str, grade: str) -> None:
        self.completed[normalize_code(code)] = str(grade).strip().upper()

    def has_completed(self, code: str) -> bool:
        return normalize_code(code) in self.completed

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict) -> "LearnerProfile":
        return cls(**data)
