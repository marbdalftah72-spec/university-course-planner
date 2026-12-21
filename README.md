# University Course Planner

Author: Ammar — AI Engineer

A runnable, standard-library-only Python toolkit for planning a
university degree: course catalogs, prerequisite graphs, degree audits,
multi-term plan generation, timetable conflict detection, GPA forecasting,
next-course recommendations, workload analytics, Markdown reporting, and
JSON/CSV persistence — exposed through both a command line interface and a
programmatic API facade.

No third-party packages are required. Python 3.10 or newer is enough.

## Quick start

```bash
cd project69-university-course-planner

# Demo: audit, generated multi-term plan, recommendations
python3 -m course_planner demo

# Write a demo workspace you can edit, then plan from it
python3 -m course_planner init workspace.json
python3 -m course_planner --workspace workspace.json audit
python3 -m course_planner --workspace workspace.json plan --start "Fall 2027"

# Explore the catalog
python3 -m course_planner catalog
python3 -m course_planner search algorithms
python3 -m course_planner search dept:Mathematics level:200+ tag:proof
python3 -m course_planner course CS301
python3 -m course_planner prerequisites CS490
python3 -m course_planner recommend --season Fall
python3 -m course_planner eligible
python3 -m course_planner bottlenecks
python3 -m course_planner summary
python3 -m course_planner export-csv --output catalog.csv

# Record progress and save it back
python3 -m course_planner --workspace workspace.json complete CS102 A --save workspace.json
```

Without `--workspace`, commands run against a built-in demo catalog
(28 courses across 13 departments), a BSc Computing program, and a sample
learner profile with four completed courses.

## Python API

```python
from course_planner import CoursePlannerAPI

api = CoursePlannerAPI.demo()          # or CoursePlannerAPI.load("workspace.json")
print(api.audit()["summary"])          # progress, credits, GPA
result = api.generate_plan("Fall 2027")  # respects prerequisites, seasons,
                                         # credit caps, difficulty caps,
                                         # corequisites, and time conflicts
print(result["report"])                # Markdown plan by term
print(api.recommend(season="Fall"))    # ranked, explained next courses
print(api.search("dept:Computing tag:systems"))
print(api.required_average(target_gpa=3.5, future_credits=30))
api.record_completion("CS102", "A")
api.save("workspace.json")
```

Lower-level pieces are importable too: `Catalog`, `Course`, `Term`,
`DegreeProgram`, `PrerequisiteGraph`, `PlanGenerator`, `audit_degree`,
`compute_gpa`, `search_courses`, and more. See `docs/api.md`.

## What it does

- **Catalog** — validated courses with credits, level, department,
  prerequisites, corequisites, seasons offered, meeting times, difficulty,
  tags, capacity, and enrollment; indexed lookups by department, level,
  tag, and season.
- **Prerequisite graph** — transitive prerequisites, missing-course lists,
  eligibility, dependents, unlock counts, chain depth, cycle detection,
  topological ordering, and longest chain.
- **Plan generation** — greedy term-by-term scheduling that honors
  prerequisite order, season availability, per-term credit and difficulty
  caps, corequisites, full courses, and weekly time conflicts; required
  and high-unlock courses are scheduled first. Unscheduled courses and
  warnings are reported instead of silently dropped.
- **Plan checking** — audits any plan for unknown courses, wrong seasons,
  prerequisite/corequisite ordering, credit overloads, and clashes.
- **Degree audit** — earned credits, percent complete, GPA versus the
  program minimum, required-course progress, and per-group elective
  progress with a graduation-readiness verdict.
- **Grades** — letter-grade points, credit-weighted GPA, earned credits,
  projected GPA, and the average grade needed to reach a target GPA
  (including detecting unreachable targets).
- **Scheduling** — pairwise conflict detection with overlap minutes,
  weekly minutes, busy/free intervals per day, and timetable rendering.
- **Search** — free-text relevance ranking plus structured filters, and a
  compact query syntax such as `dept:Math level:200+ tag:proof graphs`.
- **Recommendations** — eligible next courses ranked by requirement
  priority, downstream unlocks, season, and workload, each with reasons;
  plus blocker explanations for courses that cannot be taken yet.
- **Analytics** — credits and difficulty per term, workload labels,
  department and level distributions, bottleneck courses, catalog summary.
- **Reporting** — Markdown or plain-text catalog, plan, audit, and
  timetable reports.
- **Persistence and exchange** — versioned JSON workspaces written
  atomically (temporary file plus rename), and CSV/JSON import and export
  for catalogs and plans.

## Project layout

```text
course_planner/        the package (22 modules)
  models.py            Course, Term, PlanEntry, DegreeProgram, LearnerProfile
  catalog.py           in-memory catalog with indexes
  prerequisites.py     prerequisite graph analysis
  planner.py           Plan, PlanGenerator, check_plan
  degree.py            degree audit
  grades.py            GPA and grade forecasting
  schedule.py          timetable conflicts and free gaps
  search.py            filtered, ranked catalog search
  recommendations.py   ranked next courses with reasons
  analytics.py         workload and distribution analytics
  reporting.py         Markdown/text reports
  persistence.py       atomic JSON workspace save/load
  import_export.py     CSV/JSON catalog and plan exchange
  validation.py        cross-object validation
  config.py            PlannerConfig
  sample_data.py       built-in demo catalog, program, profile
  api.py               CoursePlannerAPI facade (dict/string results)
  cli.py               argparse command line interface
  errors.py, utils.py  typed errors and shared helpers
tests/                 unittest suite (94 tests)
docs/                  architecture, usage, API, and data-format guides
examples/              runnable example script
```

## Running the tests

```bash
python3 -m unittest discover -s tests -v
```

## Configuration

`PlannerConfig` controls plan generation: `max_credits_per_term`,
`min_credits_per_term`, `include_summer`, `include_winter`, `max_terms`,
`max_difficulty_per_term`, `prefer_easier_first`, `allow_full_courses`,
and `passing_grade_points`. It is stored inside the workspace JSON.

## Data format

A workspace is one JSON object with `schema_version`, `catalog`,
`program`, `profile`, `plan`, and `config`. See `docs/data-format.md`
for the full schema and the CSV column layout.

## License

MIT — see `LICENSE`.

---

## 🖼️ Project Snapshot

![University Course Planner cover](https://capsule-render.vercel.app/api?type=waving&color=0:0f2027,50:203a43,100:2c5364&height=160&section=header&text=Course%20Planner&fontSize=38&fontColor=ffffff&animation=fadeIn)

![University Course Planner repository card](https://github-readme-stats.vercel.app/api/pin/?username=marbdalftah72-spec&repo=university-course-planner&theme=tokyonight&hide_border=true)

[🌐 Portfolio](https://marbdalftah72-spec.github.io/portfolio/) · [💼 LinkedIn](https://www.linkedin.com/in/ammar-abdelfttah-4279b0325/) · [🐙 GitHub Profile](https://github.com/marbdalftah72-spec)
