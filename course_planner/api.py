"""Programmatic API facade over every planner subsystem.

The facade returns plain dictionaries and strings so it can sit behind a
web layer, a notebook, or another program without leaking internals.
"""
from __future__ import annotations

from pathlib import Path
from collections.abc import Iterable, Mapping

from .analytics import bottleneck_courses, catalog_summary, term_workloads
from .catalog import Catalog
from .config import PlannerConfig
from .degree import audit_degree
from .errors import ValidationError
from .grades import compute_gpa, required_average
from .import_export import courses_from_csv, courses_to_csv, plan_to_csv
from .models import Course, DegreeProgram, LearnerProfile, Term
from .persistence import load_workspace, save_workspace
from .planner import Plan, PlanGenerator, check_plan
from .prerequisites import PrerequisiteGraph
from .recommendations import explain_blockers, recommend_next
from .reporting import audit_report, catalog_report, plan_report, timetable_report
from .sample_data import build_sample_workspace
from .schedule import find_conflicts
from .search import parse_query, search_courses


class CoursePlannerAPI:
    def __init__(self, catalog: Catalog | None = None,
                 program: DegreeProgram | None = None,
                 profile: LearnerProfile | None = None,
                 plan: Plan | None = None,
                 config: PlannerConfig | None = None):
        self.catalog = catalog or Catalog()
        self.program = program
        self.profile = profile
        self.plan = plan or Plan(program_name=program.name if program else "")
        self.config = config or PlannerConfig()

    @classmethod
    def demo(cls) -> "CoursePlannerAPI":
        workspace = build_sample_workspace()
        return cls(**workspace)

    @classmethod
    def load(cls, path: str | Path) -> "CoursePlannerAPI":
        return cls(**load_workspace(path))

    def save(self, path: str | Path) -> str:
        return str(save_workspace(path, self.catalog, self.program,
                                  self.profile, self.plan, self.config))

    # -- catalog ---------------------------------------------------------
    def add_course(self, data: Mapping) -> dict:
        course = Course.from_dict(dict(data))
        self.catalog.add(course)
        return course.to_dict()

    def get_course(self, code: str) -> dict:
        return self.catalog.get(code).to_dict()

    def remove_course(self, code: str) -> dict:
        return self.catalog.remove(code).to_dict()

    def list_courses(self, department: str | None = None) -> list[dict]:
        courses = (self.catalog.by_department(department) if department
                   else self.catalog.all())
        return [c.to_dict() for c in courses]

    def search(self, query: str = "", **filters) -> list[dict]:
        if query and not filters:
            parsed = parse_query(query)
            return [c.to_dict() for c in search_courses(self.catalog, parsed)]
        return [c.to_dict() for c in search_courses(self.catalog, query=query, **filters)]

    def catalog_summary(self) -> dict:
        return catalog_summary(self.catalog)

    def catalog_problems(self) -> list[str]:
        return self.catalog.problems()

    # -- prerequisites ---------------------------------------------------
    def prerequisites(self, code: str, transitive: bool = True) -> list[str]:
        graph = PrerequisiteGraph(self.catalog)
        return (graph.transitive_prerequisites(code) if transitive
                else graph.direct_prerequisites(code))

    def eligible(self, completed: Iterable[str] | None = None) -> list[dict]:
        done = list(completed) if completed is not None else self._completed_codes()
        graph = PrerequisiteGraph(self.catalog)
        return [c.to_dict() for c in graph.eligible_courses(done)]

    def blockers(self, code: str) -> list[str]:
        return explain_blockers(self.catalog, code, self._completed_codes())

    def bottlenecks(self, limit: int = 10) -> list[dict]:
        return [{"code": code, "unlocks": count}
                for code, count in bottleneck_courses(self.catalog, limit)]

    # -- planning --------------------------------------------------------
    def _completed_codes(self) -> list[str]:
        return list(self.profile.completed) if self.profile else []

    def _require_program(self) -> DegreeProgram:
        if self.program is None:
            raise ValidationError("No degree program is loaded")
        return self.program

    def generate_plan(self, start_term: str = "Fall 2027",
                      extra: Iterable[str] = ()) -> dict:
        program = self._require_program()
        generator = PlanGenerator(self.catalog, self.config)
        result = generator.generate(program, self._completed_codes(),
                                    Term.parse(start_term), extra=extra)
        self.plan = result.plan
        return {"plan": result.plan.to_dict(), "unscheduled": result.unscheduled,
                "warnings": result.warnings, "complete": result.is_complete,
                "report": plan_report(result.plan, self.catalog)}

    def check_current_plan(self) -> list[str]:
        return check_plan(self.plan, self.catalog, self._completed_codes())

    def plan_conflicts(self, term_name: str) -> list[dict]:
        term = Term.parse(term_name)
        courses = [self.catalog.get(e.course_code)
                   for e in self.plan.by_term().get(term, [])
                   if e.course_code in self.catalog]
        # by_term keys carry max_credits; match by name as a fallback.
        if not courses:
            for plan_term, entries in self.plan.by_term().items():
                if plan_term.name == term.name:
                    courses = [self.catalog.get(e.course_code) for e in entries
                               if e.course_code in self.catalog]
        return [{"first": c.first, "second": c.second, "day": c.day,
                 "overlap_minutes": c.overlap_minutes}
                for c in find_conflicts(courses)]

    def workloads(self) -> list[dict]:
        return term_workloads(self.plan, self.catalog)

    # -- degree and grades ----------------------------------------------
    def audit(self) -> dict:
        program = self._require_program()
        completed = self.profile.completed if self.profile else {}
        result = audit_degree(program, self.catalog, completed,
                              self.config.passing_grade_points)
        return {"summary": result.summary(), "earned_credits": result.earned_credits,
                "total_credits": result.total_credits,
                "percent_complete": result.percent_complete, "gpa": result.gpa,
                "can_graduate": result.can_graduate,
                "required_remaining": result.required_remaining,
                "groups": [{"name": g.name, "earned_credits": g.earned_credits,
                            "required_credits": g.required_credits,
                            "satisfied": g.satisfied} for g in result.groups],
                "report": audit_report(result)}

    def record_completion(self, code: str, grade: str) -> dict:
        if self.profile is None:
            self.profile = LearnerProfile(name="Learner")
        self.profile.record_completion(code, grade)
        return self.profile.to_dict()

    def gpa(self, records: Iterable[tuple[float, str]] | None = None) -> float:
        if records is not None:
            return compute_gpa(records)
        if not self.profile:
            return 0.0
        pairs = [(self.catalog.get(code).credits, grade)
                 for code, grade in self.profile.completed.items()
                 if code in self.catalog]
        return compute_gpa(pairs)

    def required_average(self, target_gpa: float, future_credits: float) -> float | None:
        current_credits = sum(self.catalog.get(c).credits
                              for c in self._completed_codes() if c in self.catalog)
        return required_average(self.gpa(), current_credits, target_gpa, future_credits)

    def recommend(self, season: str | None = None, limit: int = 10) -> list[dict]:
        return [{"code": r.course.code, "title": r.course.title, "score": r.score,
                 "reasons": list(r.reasons)}
                for r in recommend_next(self.catalog, self._completed_codes(),
                                        self.program, season=season, limit=limit)]

    # -- reports and exchange -------------------------------------------
    def report(self, kind: str = "plan") -> str:
        if kind == "plan":
            return plan_report(self.plan, self.catalog)
        if kind == "catalog":
            return catalog_report(self.catalog)
        if kind == "audit":
            return self.audit()["report"]
        if kind == "timetable":
            courses = [self.catalog.get(c) for c in self.plan.codes()
                       if c in self.catalog]
            return timetable_report(courses)
        raise ValidationError(f"Unknown report kind: {kind!r}")

    def export_courses_csv(self) -> str:
        return courses_to_csv(self.catalog)

    def import_courses_csv(self, text: str) -> int:
        imported = courses_from_csv(text)
        return self.catalog.add_many(imported.all(), replace=True)

    def export_plan_csv(self) -> str:
        return plan_to_csv(self.plan, self.catalog)
