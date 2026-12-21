# API reference

## `CoursePlannerAPI`

The facade in `course_planner/api.py` composes all subsystems and returns
plain dictionaries, lists, and strings.

```python
from course_planner import CoursePlannerAPI

api = CoursePlannerAPI.demo()                 # built-in demo data
api = CoursePlannerAPI.load("workspace.json") # from disk
api.save("workspace.json")
```

### Catalog

- `add_course(data: dict) -> dict` — validate and add a course.
- `get_course(code) -> dict`, `remove_course(code) -> dict`.
- `list_courses(department=None) -> list[dict]`.
- `search(query="", **filters) -> list[dict]` — free text or structured
  filters (`department`, `min_level`, `max_level`, `season`, `tag`,
  `max_difficulty`, `only_with_seats`, `limit`).
- `catalog_summary() -> dict`, `catalog_problems() -> list[str]`.

### Prerequisites

- `prerequisites(code, transitive=True) -> list[str]`.
- `eligible(completed=None) -> list[dict]` — defaults to the profile.
- `blockers(code) -> list[str]` — why a course cannot be taken yet.
- `bottlenecks(limit=10) -> list[dict]` — `code` and `unlocks` pairs.

### Planning

- `generate_plan(start_term="Fall 2027", extra=()) -> dict` with keys
  `plan`, `unscheduled`, `warnings`, `complete`, and `report`.
- `check_current_plan() -> list[str]` — problems with the stored plan.
- `plan_conflicts(term_name) -> list[dict]`.
- `workloads() -> list[dict]` — per-term credits, difficulty, and label.

### Degree and grades

- `audit() -> dict` — summary, credits, percent, GPA, graduation
  readiness, remaining requirements, group progress, and a full report.
- `record_completion(code, grade) -> dict`.
- `gpa(records=None) -> float` — profile GPA or GPA of given
  `(credits, grade)` pairs.
- `required_average(target_gpa, future_credits) -> float | None` — the
  average grade points needed, or `None` if unreachable.
- `recommend(season=None, limit=10) -> list[dict]` — ranked courses with
  scores and reasons.

### Reports and exchange

- `report(kind)` where kind is `plan`, `catalog`, `audit`, or `timetable`.
- `export_courses_csv() -> str`, `import_courses_csv(text) -> int`,
  `export_plan_csv() -> str`.

## Lower-level modules

Everything the facade uses is importable directly:

```python
from course_planner import (Catalog, Course, DegreeProgram, PlanGenerator,
                            PrerequisiteGraph, Term, audit_degree,
                            check_plan, compute_gpa, search_courses)
```

Errors derive from `PlannerError`: `ValidationError`, `NotFoundError`,
`DuplicateError`, `CycleError`, `ScheduleConflictError`, and
`PersistenceError`.
