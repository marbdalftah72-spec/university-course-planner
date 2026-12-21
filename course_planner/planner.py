"""Multi-term plan generation and plan inspection."""
from __future__ import annotations

from dataclasses import dataclass, field
from collections.abc import Iterable

from .catalog import Catalog
from .config import PlannerConfig
from .errors import ValidationError
from .models import DegreeProgram, PlanEntry, Term
from .prerequisites import PrerequisiteGraph
from .schedule import find_conflicts
from .utils import normalize_code, term_sequence


@dataclass
class Plan:
    entries: list[PlanEntry] = field(default_factory=list)
    program_name: str = ""

    def add(self, entry: PlanEntry) -> PlanEntry:
        if any(e.course_code == entry.course_code and e.status != "dropped"
               for e in self.entries):
            raise ValidationError(f"{entry.course_code} is already in the plan")
        self.entries.append(entry)
        return entry

    def remove(self, code: str) -> PlanEntry:
        key = normalize_code(code)
        for index, entry in enumerate(self.entries):
            if entry.course_code == key:
                return self.entries.pop(index)
        raise ValidationError(f"{key} is not in the plan")

    def codes(self, statuses: Iterable[str] | None = None) -> list[str]:
        wanted = None if statuses is None else set(statuses)
        return [e.course_code for e in self.entries
                if wanted is None or e.status in wanted]

    def by_term(self) -> dict[Term, list[PlanEntry]]:
        grouped: dict[Term, list[PlanEntry]] = {}
        for entry in sorted(self.entries, key=lambda e: (e.term.key, e.course_code)):
            grouped.setdefault(entry.term, []).append(entry)
        return grouped

    def terms(self) -> list[Term]:
        return sorted({e.term for e in self.entries}, key=lambda t: t.key)

    def entry_for(self, code: str) -> PlanEntry | None:
        key = normalize_code(code)
        for entry in self.entries:
            if entry.course_code == key:
                return entry
        return None

    def credits_in_term(self, term: Term, catalog: Catalog) -> float:
        total = 0.0
        for entry in self.entries:
            if entry.term == term and entry.status != "dropped":
                course = catalog.find(entry.course_code)
                if course:
                    total += course.credits
        return round(total, 2)

    def total_credits(self, catalog: Catalog) -> float:
        total = 0.0
        for entry in self.entries:
            if entry.status == "dropped":
                continue
            course = catalog.find(entry.course_code)
            if course:
                total += course.credits
        return round(total, 2)

    def to_dict(self) -> dict:
        return {"program_name": self.program_name,
                "entries": [e.to_dict() for e in self.entries]}

    @classmethod
    def from_dict(cls, data: dict) -> "Plan":
        return cls(entries=[PlanEntry.from_dict(e) for e in data.get("entries", [])],
                   program_name=data.get("program_name", ""))


@dataclass
class PlanResult:
    plan: Plan
    unscheduled: list[str]
    warnings: list[str]

    @property
    def is_complete(self) -> bool:
        return not self.unscheduled


class PlanGenerator:
    """Greedy term-by-term scheduler honoring prerequisites and offerings."""

    def __init__(self, catalog: Catalog, config: PlannerConfig | None = None):
        self.catalog = catalog
        self.config = config or PlannerConfig()
        self.graph = PrerequisiteGraph(catalog)

    def wanted_courses(self, program: DegreeProgram, completed: Iterable[str],
                       extra: Iterable[str] = ()) -> list[str]:
        done = {normalize_code(c) for c in completed}
        wanted: list[str] = []
        seen: set[str] = set()

        def include(code: str):
            code = normalize_code(code)
            if code in done or code in seen:
                return
            course = self.catalog.find(code)
            if course is None:
                return
            for prereq in course.prerequisites:
                include(prereq)
            seen.add(code)
            wanted.append(code)

        for code in program.required_codes:
            include(code)
        for code in extra:
            include(code)
        # Elective groups: add cheapest-difficulty options until credits met.
        for group in program.groups:
            have = sum(self.catalog.get(c).credits for c in group.course_codes
                       if c in done or c in seen)
            options = [self.catalog.get(c) for c in group.course_codes
                       if c not in done and c not in seen and c in self.catalog]
            options.sort(key=lambda c: (c.difficulty, c.code))
            for option in options:
                if have >= group.min_credits:
                    break
                include(option.code)
                have += option.credits
        return wanted

    def generate(self, program: DegreeProgram, completed: Iterable[str],
                 start_term: Term, extra: Iterable[str] = ()) -> PlanResult:
        self.graph.assert_acyclic()
        done = {normalize_code(c) for c in completed}
        remaining = set(self.wanted_courses(program, done, extra))
        warnings: list[str] = []
        for code in sorted(program.all_referenced_codes()):
            if code not in self.catalog:
                warnings.append(f"Program course {code} is missing from the catalog")
        plan = Plan(program_name=program.name)
        terms = [Term(year=y, season=s, max_credits=self.config.max_credits_per_term)
                 for y, s in term_sequence(start_term.year, start_term.season,
                                           self.config.max_terms,
                                           include_summer=self.config.include_summer,
                                           include_winter=self.config.include_winter)]
        scheduled_before: set[str] = set(done)
        for term in terms:
            if not remaining:
                break
            credits_used = 0.0
            difficulty_used = 0
            chosen: list[str] = []
            candidates = []
            for code in remaining:
                course = self.catalog.get(code)
                if not course.offered_in(term.season):
                    continue
                if any(p not in scheduled_before for p in course.prerequisites):
                    continue
                if course.is_full and not self.config.allow_full_courses:
                    continue
                candidates.append(course)
            # Required and high-unlock courses first; optionally easier first.
            def rank(course):
                required_rank = 0 if course.code in program.required_codes else 1
                difficulty = course.difficulty if self.config.prefer_easier_first else 0
                return (required_rank, -self.graph.unlock_count(course.code),
                        difficulty, course.level, course.code)

            candidates.sort(key=rank)
            for course in candidates:
                if credits_used + course.credits > self.config.max_credits_per_term:
                    continue
                if difficulty_used + course.difficulty > self.config.max_difficulty_per_term:
                    continue
                trial = [self.catalog.get(c) for c in chosen] + [course]
                if find_conflicts(trial):
                    continue
                # Corequisites must be done, chosen now, or schedulable now.
                coreq_ok = True
                for coreq in course.corequisites:
                    if coreq in scheduled_before or coreq in chosen:
                        continue
                    coreq_course = self.catalog.find(coreq)
                    if (coreq_course is None or coreq not in remaining
                            or not coreq_course.offered_in(term.season)
                            or credits_used + course.credits + coreq_course.credits
                            > self.config.max_credits_per_term):
                        coreq_ok = False
                        break
                    chosen.append(coreq)
                    credits_used += coreq_course.credits
                    difficulty_used += coreq_course.difficulty
                if not coreq_ok:
                    continue
                chosen.append(course.code)
                credits_used += course.credits
                difficulty_used += course.difficulty
            for code in chosen:
                plan.entries.append(PlanEntry(course_code=code, term=term))
                remaining.discard(code)
            scheduled_before.update(chosen)
        unscheduled = sorted(remaining)
        if unscheduled:
            warnings.append(
                f"{len(unscheduled)} course(s) could not be scheduled within "
                f"{self.config.max_terms} terms: {', '.join(unscheduled)}")
        return PlanResult(plan=plan, unscheduled=unscheduled, warnings=warnings)


def check_plan(plan: Plan, catalog: Catalog,
               completed: Iterable[str] = ()) -> list[str]:
    """Return problems: unknown courses, order violations, overloads, clashes."""
    problems: list[str] = []
    done = {normalize_code(c) for c in completed}
    term_of: dict[str, Term] = {}
    for entry in plan.entries:
        if entry.course_code not in catalog:
            problems.append(f"Unknown course {entry.course_code} in plan")
        term_of[entry.course_code] = entry.term
    for entry in plan.entries:
        course = catalog.find(entry.course_code)
        if course is None:
            continue
        if not course.offered_in(entry.term.season):
            problems.append(f"{course.code} is not offered in {entry.term.name}")
        for prereq in course.prerequisites:
            if prereq in done:
                continue
            prereq_term = term_of.get(prereq)
            if prereq_term is None:
                problems.append(f"{course.code} prerequisite {prereq} is not planned")
            elif prereq_term.key >= entry.term.key:
                problems.append(
                    f"{course.code} prerequisite {prereq} must be in an earlier term")
        for coreq in course.corequisites:
            if coreq in done:
                continue
            coreq_term = term_of.get(coreq)
            if coreq_term is None or coreq_term.key > entry.term.key:
                problems.append(f"{course.code} corequisite {coreq} is not planned in time")
    for term, entries in plan.by_term().items():
        courses = [catalog.get(e.course_code) for e in entries
                   if e.course_code in catalog and e.status != "dropped"]
        credits = sum(c.credits for c in courses)
        if credits > term.max_credits:
            problems.append(f"{term.name} has {credits:g} credits, over the "
                            f"{term.max_credits:g} limit")
        for conflict in find_conflicts(courses):
            problems.append(f"{term.name}: {conflict.describe()}")
    return problems
