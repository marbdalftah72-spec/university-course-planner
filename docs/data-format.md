# Data format

## Workspace JSON

A workspace is a single JSON object. Create one with
`python3 -m course_planner init workspace.json`, then edit it freely.

```json
{
  "schema_version": 1,
  "catalog": { "courses": [ { "code": "CS101", "title": "..." } ] },
  "program": { "name": "BSc Computing", "total_credits": 72 },
  "profile": { "name": "Alex Example", "completed": { "CS101": "A-" } },
  "plan":    { "program_name": "BSc Computing", "entries": [] },
  "config":  { "max_credits_per_term": 18.0, "include_summer": true }
}
```

### Course fields

| Field | Type | Notes |
| --- | --- | --- |
| `code` | string | Normalized, e.g. `cs 101` becomes `CS101` |
| `title` | string | Required, non-empty |
| `credits` | number | In (0, 12], default 3 |
| `department` | string | Default `General` |
| `level` | integer | 100–999, default 100 |
| `prerequisites` | list of codes | Must be completed in earlier terms |
| `corequisites` | list of codes | Same term or earlier |
| `terms_offered` | list of seasons | `Spring`, `Summer`, `Fall`, `Winter` |
| `meeting_days` | list of days | `Mon` … `Sun` |
| `start_minute` / `end_minute` | integer or null | Minutes after midnight; both or neither |
| `difficulty` | integer | 1 (lightest) to 5 (hardest) |
| `tags` | list of strings | Lower-cased on load |
| `description` | string | Free text, searched |
| `capacity` / `enrolled` | integer | Seat tracking; full courses are skipped by default |

### Program fields

`name`, `total_credits`, `required_codes`, `min_gpa`, `department`, and
`groups`: each group has `name`, `min_credits`, `course_codes`, and an
optional `min_courses`.

### Profile fields

`name`, `program_name`, `completed` (map of course code to letter grade),
and `target_graduation`.

### Plan fields

`program_name` plus `entries`, each with `course_code`, `term`
(`year`, `season`, `max_credits`), `status` (`planned`, `in_progress`,
`completed`, `dropped`, `waitlisted`), optional `grade`, and `note`.

### Config fields

See `docs/usage.md` for every `PlannerConfig` option. Unknown keys are
rejected so typos fail loudly instead of being ignored.

## Catalog CSV

`export-csv` writes, and `import_courses_csv` reads, this header:

```text
code,title,credits,department,level,prerequisites,corequisites,
terms_offered,meeting_days,start,end,difficulty,tags,description
```

List-valued columns use semicolons (`CS201;CS202`). `start` and `end` use
24-hour `HH:MM`. Plan CSV export uses
`term,code,title,credits,status,grade`.
