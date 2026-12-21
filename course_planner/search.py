"""Catalog search with structured filters and relevance ranking."""
from __future__ import annotations

from dataclasses import dataclass

from .catalog import Catalog
from .models import Course
from .utils import normalize_season


@dataclass
class SearchFilters:
    query: str = ""
    department: str | None = None
    min_level: int | None = None
    max_level: int | None = None
    min_credits: float | None = None
    max_credits: float | None = None
    season: str | None = None
    tag: str | None = None
    max_difficulty: int | None = None
    only_with_seats: bool = False
    limit: int | None = None


def _score(course: Course, query: str) -> int:
    if not query:
        return 0
    q = query.strip().lower()
    score = 0
    if course.code.lower() == q.replace(" ", ""):
        score += 100
    elif course.code.lower().startswith(q.replace(" ", "")):
        score += 50
    if q in course.title.lower():
        score += 30
    if q in course.department.lower():
        score += 15
    if q in course.description.lower():
        score += 10
    if any(q == tag or q in tag for tag in course.tags):
        score += 20
    for word in q.split():
        if word in course.title.lower():
            score += 5
    return score


def search_courses(catalog: Catalog, filters: SearchFilters | None = None,
                   **kwargs) -> list[Course]:
    if filters is None:
        filters = SearchFilters(**kwargs)
    elif kwargs:
        for key, value in kwargs.items():
            setattr(filters, key, value)
    results: list[tuple[int, Course]] = []
    for course in catalog.all():
        if filters.department and course.department.lower() != filters.department.lower():
            continue
        if filters.min_level is not None and course.level < filters.min_level:
            continue
        if filters.max_level is not None and course.level > filters.max_level:
            continue
        if filters.min_credits is not None and course.credits < filters.min_credits:
            continue
        if filters.max_credits is not None and course.credits > filters.max_credits:
            continue
        if filters.season and normalize_season(filters.season) not in course.terms_offered:
            continue
        if filters.tag and filters.tag.lower() not in course.tags:
            continue
        if filters.max_difficulty is not None and course.difficulty > filters.max_difficulty:
            continue
        if filters.only_with_seats and course.is_full:
            continue
        score = _score(course, filters.query)
        if filters.query and score == 0:
            continue
        results.append((score, course))
    results.sort(key=lambda pair: (-pair[0], pair[1].code))
    courses = [course for _, course in results]
    if filters.limit is not None:
        courses = courses[:max(0, filters.limit)]
    return courses


def parse_query(text: str) -> SearchFilters:
    """Parse tokens like ``dept:Math level:200+ tag:proof season:Fall graphs``."""
    filters = SearchFilters()
    words: list[str] = []
    for token in str(text).split():
        if ":" not in token:
            words.append(token)
            continue
        key, _, value = token.partition(":")
        key = key.lower()
        if key in {"dept", "department"}:
            filters.department = value
        elif key == "tag":
            filters.tag = value
        elif key == "season":
            filters.season = value
        elif key == "level":
            if value.endswith("+"):
                filters.min_level = int(value[:-1])
            elif value.endswith("-"):
                filters.max_level = int(value[:-1])
            else:
                filters.min_level = int(value)
                filters.max_level = int(value) + 99
        elif key == "credits":
            filters.max_credits = float(value)
        elif key == "difficulty":
            filters.max_difficulty = int(value)
        elif key == "seats":
            filters.only_with_seats = value.lower() in {"yes", "true", "1"}
        else:
            words.append(token)
    filters.query = " ".join(words)
    return filters
