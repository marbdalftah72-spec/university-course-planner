"""Workload, distribution, and bottleneck analytics."""
from __future__ import annotations

from collections import Counter, defaultdict
from collections.abc import Iterable

from .catalog import Catalog
from .models import Term
from .planner import Plan
from .prerequisites import PrerequisiteGraph


def credits_per_term(plan: Plan, catalog: Catalog) -> dict[str, float]:
    result: dict[str, float] = {}
    for term in plan.terms():
        result[term.name] = plan.credits_in_term(term, catalog)
    return result


def difficulty_per_term(plan: Plan, catalog: Catalog) -> dict[str, int]:
    result: dict[str, int] = {}
    for term, entries in plan.by_term().items():
        result[term.name] = sum(catalog.get(e.course_code).difficulty
                                for e in entries if e.course_code in catalog)
    return result


def department_distribution(codes: Iterable[str], catalog: Catalog) -> dict[str, float]:
    totals: dict[str, float] = defaultdict(float)
    for code in codes:
        course = catalog.find(code)
        if course:
            totals[course.department] += course.credits
    return dict(sorted((k, round(v, 2)) for k, v in totals.items()))


def level_distribution(codes: Iterable[str], catalog: Catalog) -> dict[int, int]:
    counter: Counter[int] = Counter()
    for code in codes:
        course = catalog.find(code)
        if course:
            counter[course.level // 100 * 100] += 1
    return dict(sorted(counter.items()))


def bottleneck_courses(catalog: Catalog, limit: int = 10) -> list[tuple[str, int]]:
    """Courses that unlock the most downstream courses, highest first."""
    graph = PrerequisiteGraph(catalog)
    ranked = sorted(((code, graph.unlock_count(code)) for code in catalog.codes()),
                    key=lambda pair: (-pair[1], pair[0]))
    return [(code, count) for code, count in ranked if count > 0][:limit]


def average_difficulty(codes: Iterable[str], catalog: Catalog) -> float:
    values = [catalog.get(c).difficulty for c in codes if c in catalog]
    return round(sum(values) / len(values), 3) if values else 0.0


def workload_label(credits: float, difficulty_total: int) -> str:
    score = credits + difficulty_total * 0.7
    if score < 12:
        return "light"
    if score < 22:
        return "moderate"
    if score < 30:
        return "heavy"
    return "very heavy"


def term_workloads(plan: Plan, catalog: Catalog) -> list[dict]:
    credits = credits_per_term(plan, catalog)
    difficulty = difficulty_per_term(plan, catalog)
    rows = []
    for term in plan.terms():
        rows.append({"term": term.name, "credits": credits.get(term.name, 0.0),
                     "difficulty": difficulty.get(term.name, 0),
                     "label": workload_label(credits.get(term.name, 0.0),
                                             difficulty.get(term.name, 0)),
                     "courses": len(plan.by_term().get(term, []))})
    return rows


def catalog_summary(catalog: Catalog) -> dict:
    courses = catalog.all()
    return {
        "course_count": len(courses),
        "total_credits": catalog.total_credits(),
        "departments": catalog.departments(),
        "department_counts": dict(sorted(Counter(c.department for c in courses).items())),
        "levels": level_distribution(catalog.codes(), catalog),
        "full_courses": [c.code for c in courses if c.is_full],
        "average_credits": round(catalog.total_credits() / len(courses), 3) if courses else 0.0,
    }


def graduation_term(plan: Plan) -> Term | None:
    terms = plan.terms()
    return terms[-1] if terms else None
