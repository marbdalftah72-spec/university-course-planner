"""Command line interface: ``python -m course_planner <command>``."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .api import CoursePlannerAPI
from .errors import PlannerError
from .persistence import save_workspace
from .sample_data import build_sample_workspace


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="course-planner",
        description="University course planning: catalogs, prerequisites, "
                    "degree audits, multi-term plans, and reports.")
    parser.add_argument("--workspace", help="Path to a workspace JSON file")
    sub = parser.add_subparsers(dest="command", required=True)

    demo = sub.add_parser("demo", help="Run the built-in demo end to end")
    demo.add_argument("--start", default="Fall 2027", help="First term, e.g. 'Fall 2027'")

    init = sub.add_parser("init", help="Write a demo workspace JSON file")
    init.add_argument("path", help="Where to write the workspace file")

    sub.add_parser("catalog", help="Print the catalog report")
    sub.add_parser("summary", help="Print catalog summary as JSON")
    sub.add_parser("audit", help="Print the degree audit report")

    plan = sub.add_parser("plan", help="Generate and print a multi-term plan")
    plan.add_argument("--start", default="Fall 2027")
    plan.add_argument("--extra", nargs="*", default=[], help="Extra course codes")
    plan.add_argument("--save", help="Save the workspace (with plan) to this path")

    search = sub.add_parser("search", help="Search the catalog")
    search.add_argument("query", nargs="+", help="Words or filters like dept:Math tag:proof")

    course = sub.add_parser("course", help="Show one course as JSON")
    course.add_argument("code")

    prereq = sub.add_parser("prerequisites", help="List prerequisites of a course")
    prereq.add_argument("code")
    prereq.add_argument("--direct", action="store_true", help="Direct prerequisites only")

    recommend = sub.add_parser("recommend", help="Recommend next courses")
    recommend.add_argument("--season", default=None)
    recommend.add_argument("--limit", type=int, default=10)

    sub.add_parser("eligible", help="List courses whose prerequisites are complete")
    sub.add_parser("bottlenecks", help="List courses unlocking the most others")

    export = sub.add_parser("export-csv", help="Export the catalog as CSV")
    export.add_argument("--output", help="Write to this file instead of stdout")

    complete = sub.add_parser("complete", help="Record a completed course and grade")
    complete.add_argument("code")
    complete.add_argument("grade")
    complete.add_argument("--save", required=True, help="Workspace path to save")
    return parser


def _load_api(args) -> CoursePlannerAPI:
    if getattr(args, "workspace", None):
        return CoursePlannerAPI.load(args.workspace)
    return CoursePlannerAPI.demo()


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        if args.command == "init":
            workspace = build_sample_workspace()
            path = save_workspace(args.path, workspace["catalog"], workspace["program"],
                                  workspace["profile"], workspace["plan"],
                                  workspace["config"])
            print(f"Wrote demo workspace to {path}")
            return 0
        api = _load_api(args)
        if args.command == "demo":
            print(api.report("audit"))
            result = api.generate_plan(start_term=args.start)
            print(result["report"])
            if result["warnings"]:
                print("Warnings:")
                for warning in result["warnings"]:
                    print(f"- {warning}")
            print("Recommended next courses:")
            for item in api.recommend(limit=5):
                print(f"- {item['code']} {item['title']} "
                      f"(score {item['score']:g}): {'; '.join(item['reasons'])}")
        elif args.command == "catalog":
            print(api.report("catalog"), end="")
        elif args.command == "summary":
            print(json.dumps(api.catalog_summary(), indent=2, sort_keys=True))
        elif args.command == "audit":
            print(api.report("audit"), end="")
        elif args.command == "plan":
            result = api.generate_plan(start_term=args.start, extra=args.extra)
            print(result["report"], end="")
            for warning in result["warnings"]:
                print(f"Warning: {warning}", file=sys.stderr)
            if args.save:
                print(f"Saved workspace to {api.save(args.save)}")
        elif args.command == "search":
            for item in api.search(" ".join(args.query)):
                print(f"{item['code']}  {item['title']}  "
                      f"({item['credits']:g} credits, {item['department']})")
        elif args.command == "course":
            print(json.dumps(api.get_course(args.code), indent=2, sort_keys=True))
        elif args.command == "prerequisites":
            codes = api.prerequisites(args.code, transitive=not args.direct)
            print(", ".join(codes) if codes else "No prerequisites.")
        elif args.command == "recommend":
            for item in api.recommend(season=args.season, limit=args.limit):
                print(f"{item['code']}  {item['title']}  score {item['score']:g}  "
                      f"({'; '.join(item['reasons'])})")
        elif args.command == "eligible":
            for item in api.eligible():
                print(f"{item['code']}  {item['title']}")
        elif args.command == "bottlenecks":
            for item in api.bottlenecks():
                print(f"{item['code']}  unlocks {item['unlocks']}")
        elif args.command == "export-csv":
            text = api.export_courses_csv()
            if args.output:
                Path(args.output).write_text(text, encoding="utf-8")
                print(f"Wrote {args.output}")
            else:
                print(text, end="")
        elif args.command == "complete":
            api.record_completion(args.code, args.grade)
            print(f"Recorded {args.code} = {args.grade.upper()}; "
                  f"saved to {api.save(args.save)}")
            print(api.audit()["summary"])
        else:  # pragma: no cover - argparse prevents this
            parser.error(f"Unknown command {args.command}")
    except PlannerError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
