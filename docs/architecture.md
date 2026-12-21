# Architecture

The planner is a layered, standard-library-only Python package. Lower
layers know nothing about higher ones, so each subsystem can be used and
tested on its own.

## Layers

1. **Foundations** — `errors.py` (typed exceptions), `utils.py` (course
   codes, seasons, days, times, term sequences), `config.py`
   (`PlannerConfig`), and `models.py` (`Course`, `Term`, `PlanEntry`,
   `RequirementGroup`, `DegreeProgram`, `LearnerProfile`). Models are
   dataclasses that validate and normalize themselves on construction and
   round-trip through plain dictionaries.
2. **Catalog and graph** — `catalog.py` stores courses with indexed
   lookups; `prerequisites.py` treats prerequisites as a directed graph
   and answers eligibility, transitive closure, dependents, unlock
   counts, depth, cycle detection, and topological ordering questions.
   `validation.py` checks cross-object references (unknown prerequisites,
   program references, duplicate plan entries).
3. **Domain services** — `planner.py` (multi-term plan generation and
   plan checking), `degree.py` (degree audit), `grades.py` (GPA and
   forecasting), `schedule.py` (timetable conflicts and free gaps),
   `search.py` (ranked, filtered search), `recommendations.py` (ranked
   next courses with reasons), and `analytics.py` (workload and
   distribution statistics).
4. **Presentation and storage** — `reporting.py` renders Markdown/text
   reports, `persistence.py` saves and loads versioned JSON workspaces
   atomically, and `import_export.py` handles CSV/JSON exchange.
5. **Interfaces** — `api.py` (`CoursePlannerAPI`) composes every service
   behind dictionary/string results suitable for embedding, and `cli.py`
   provides the `python -m course_planner` command line. `sample_data.py`
   supplies the built-in demo catalog, program, and profile.

## Plan generation

`PlanGenerator.generate` first computes the wanted course set: required
courses, requested extras, their transitive prerequisites, and enough
elective-group options to satisfy each group's credit minimum (easiest
options first). It then walks term by term from the start term. In each
term, a course is a candidate when it is offered that season, all its
prerequisites were completed or scheduled in earlier terms, and it is not
full (unless configured otherwise). Candidates are ranked with required
courses first, then by how many downstream courses they unlock, then by
level and code. A candidate is placed only if the term's credit cap,
difficulty cap, corequisite availability, and weekly timetable all allow
it. Anything left after `max_terms` terms is reported as unscheduled with
a warning — never silently dropped.

`check_plan` independently verifies any plan (generated or hand-built):
unknown courses, season availability, prerequisite/corequisite ordering,
per-term credit overloads, and time conflicts.

## Design choices

- **No dependencies.** Everything runs on the Python 3.10+ standard
  library, so the project works anywhere Python does.
- **Validation at the edges.** Models normalize codes (`cs 101` becomes
  `CS101`), seasons, and days, and reject invalid credits, levels,
  difficulties, and meeting times immediately.
- **Atomic persistence.** Workspaces are written to a temporary sibling
  file and renamed into place, so an interrupted write cannot corrupt the
  previous workspace.
- **Explainable output.** Recommendations carry human-readable reasons,
  audits explain every requirement group, and plan generation reports
  warnings for anything it could not schedule.
