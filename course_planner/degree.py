"""Degree audit: requirement progress and graduation readiness."""
from __future__ import annotations

from dataclasses import dataclass, field
from collections.abc import Mapping

from .catalog import Catalog
from .grades import gpa_from_completed, is_passing
from .models import DegreeProgram
from .utils import normalize_code, percent


@dataclass
class GroupProgress:
    name: str
    earned_credits: float
    required_credits: float
    earned_courses: int
    required_courses: int
    satisfied: bool
    completed_codes: list[str] = field(default_factory=list)
    remaining_codes: list[str] = field(default_factory=list)

    @property
    def percent_complete(self) -> float:
        return percent(self.earned_credits, self.required_credits)


@dataclass
class AuditResult:
    program_name: str
    earned_credits: float
    total_credits: float
    gpa: float
    min_gpa: float
    required_completed: list[str]
    required_remaining: list[str]
    groups: list[GroupProgress]
    unknown_completed: list[str]

    @property
    def percent_complete(self) -> float:
        return percent(self.earned_credits, self.total_credits)

    @property
    def credits_remaining(self) -> float:
        return round(max(0.0, self.total_credits - self.earned_credits), 2)

    @property
    def gpa_ok(self) -> bool:
        return self.gpa >= self.min_gpa

    @property
    def can_graduate(self) -> bool:
        return (not self.required_remaining
                and all(g.satisfied for g in self.groups)
                and self.earned_credits >= self.total_credits
                and self.gpa_ok)

    def summary(self) -> str:
        state = "ready to graduate" if self.can_graduate else "in progress"
        return (f"{self.program_name}: {self.earned_credits:g}/{self.total_credits:g} "
                f"credits ({self.percent_complete:g}%), GPA {self.gpa:.2f}, {state}")


def audit_degree(program: DegreeProgram, catalog: Catalog,
                 completed: Mapping[str, str],
                 passing_threshold: float = 1.0) -> AuditResult:
    normalized = {normalize_code(k): str(v).upper() for k, v in completed.items()}
    passed = {code for code, grade in normalized.items()
              if is_passing(grade, passing_threshold)}
    unknown = sorted(code for code in normalized if code not in catalog)
    earned = round(sum(catalog.get(c).credits for c in passed if c in catalog), 2)
    credits_by_code = {c.code: c.credits for c in catalog.all()}
    gpa = gpa_from_completed(normalized, credits_by_code)
    required_completed = [c for c in program.required_codes if c in passed]
    required_remaining = [c for c in program.required_codes if c not in passed]
    groups: list[GroupProgress] = []
    for group in program.groups:
        done_codes = [c for c in group.course_codes if c in passed]
        group_credits = round(sum(catalog.get(c).credits for c in done_codes
                                  if c in catalog), 2)
        satisfied = (group_credits >= group.min_credits
                     and len(done_codes) >= group.min_courses)
        groups.append(GroupProgress(
            name=group.name, earned_credits=group_credits,
            required_credits=group.min_credits, earned_courses=len(done_codes),
            required_courses=group.min_courses, satisfied=satisfied,
            completed_codes=done_codes,
            remaining_codes=[c for c in group.course_codes if c not in passed]))
    return AuditResult(program_name=program.name, earned_credits=earned,
                       total_credits=program.total_credits, gpa=gpa,
                       min_gpa=program.min_gpa,
                       required_completed=required_completed,
                       required_remaining=required_remaining, groups=groups,
                       unknown_completed=unknown)
