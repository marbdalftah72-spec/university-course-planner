# Usage guide

## Command line

Run everything from the project root with `python3 -m course_planner`.
Add `--workspace path.json` before the command to work on your own data;
without it, commands use the built-in demo data.

| Command | Purpose |
| --- | --- |
| `demo [--start "Fall 2027"]` | Audit, generated plan, and recommendations in one run |
| `init path.json` | Write an editable demo workspace |
| `catalog` | Markdown catalog grouped by department |
| `summary` | Catalog statistics as JSON |
| `audit` | Degree audit report |
| `plan [--start ...] [--extra CODE ...] [--save path]` | Generate a multi-term plan |
| `search words-or-filters` | Ranked catalog search |
| `course CODE` | One course as JSON |
| `prerequisites CODE [--direct]` | Prerequisite chain for a course |
| `recommend [--season Fall] [--limit N]` | Ranked next courses with reasons |
| `eligible` | Courses whose prerequisites are complete |
| `bottlenecks` | Courses unlocking the most downstream courses |
| `export-csv [--output file]` | Catalog as CSV |
| `complete CODE GRADE --save path` | Record a finished course |

### Search syntax

Free words match codes, titles, departments, descriptions, and tags with
relevance ranking. Structured tokens narrow the results:

```bash
python3 -m course_planner search dept:Computing level:300+ season:Fall
python3 -m course_planner search tag:proof
python3 -m course_planner search credits:3 difficulty:2 writing
```

Supported tokens: `dept:`, `level:` (exact hundred, `200+`, or `300-`),
`tag:`, `season:`, `credits:` (maximum), `difficulty:` (maximum), and
`seats:yes` (only courses with seats left).

## Typical workflow

1. `init workspace.json` and edit the catalog, program, and profile.
2. `audit` to see progress and what remains.
3. `plan --start "Fall 2027" --save workspace.json` to generate and store
   a term-by-term plan.
4. Each term, `recommend --season Spring` for next-course ideas and
   `complete CODE GRADE --save workspace.json` as courses finish.
5. Re-run `audit` and `plan` whenever the catalog or program changes.

## Tuning plan generation

Edit the `config` object in the workspace JSON:

- `max_credits_per_term` — credit ceiling per term (default 18).
- `max_difficulty_per_term` — summed difficulty ceiling (default 18).
- `include_summer` / `include_winter` — whether short terms are used.
- `max_terms` — planning horizon (default 16).
- `prefer_easier_first` — rank easier candidates earlier.
- `allow_full_courses` — schedule courses at capacity anyway.
- `passing_grade_points` — grade-point threshold that counts as passing.
