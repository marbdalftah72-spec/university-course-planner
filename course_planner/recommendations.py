"""Ranked next-course recommendations with explanations."""
from __future__ import annotations

from dataclasses import dataclass
from collections.abc import Iterable

from .catalog import Catalog
from .models import Course, DegreeProgram
from .prerequisites import PrerequisiteGraph
from .utils import normalize_code


@dataclass(frozen=True)
class Recommendation:
    course: Course
    score: float
    reasons: tuple[str, ...]


def recommend_next(catalog: Catalog, completed: Iterable[str],
                   program: DegreeProgram | None = None,
                   season: str | None = None,
                   limit: int = 10,
                   exclude: Iterable[str] = ()) -> list[Recommendation]:
    done = {normalize_code(c) for c in completed}
    excluded = {normalize_code(c) for c in exclude}
    graph = PrerequisiteGraph(catalog)
    required = set(program.required_codes) if program else set()
    group_codes: set[str] = set()
    if program:
        for group in program.groups:
            group_codes.update(group.course_codes)
    recommendations: list[Recommendation] = []
    for course in graph.eligible_courses(done):
        if course.code in excluded:
            continue
        if season and not course.offered_in(season):
            continue
        if course.is_full:
            continue
        score = 0.0
        reasons: list[str] = []
        if course.code in required:
            score += 50
            reasons.append("required for the degree program")
        elif course.code in group_codes:
            score += 25
            reasons.append("counts toward a requirement group")
        unlocks = graph.unlock_count(course.code)
        if unlocks:
            score += min(30, unlocks * 4)
            reasons.append(f"unlocks {unlocks} downstream course(s)")
        if season:
            score += 5
            reasons.append(f"offered in {season}")
        score += max(0, 6 - course.difficulty)
        if course.difficulty <= 2:
            reasons.append("lighter workload")
        if not reasons:
            reasons.append("prerequisites are complete")
        recommendations.append(Recommendation(course, round(score, 2), tuple(reasons)))
    recommendations.sort(key=lambda r: (-r.score, r.course.code))
    return recommendations[:max(0, limit)]


def explain_blockers(catalog: Catalog, code: str,
                     completed: Iterable[str]) -> list[str]:
    graph = PrerequisiteGraph(catalog)
    course = catalog.get(code)
    blockers = [f"Missing prerequisite {c}" for c in graph.direct_missing(code, completed)]
    if course.is_full:
        blockers.append(f"{course.code} has no seats left")
    return blockers
