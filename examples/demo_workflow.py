"""Runnable example: audit, plan, recommend, forecast, and persist.

Run from the project root:

    python3 examples/demo_workflow.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from course_planner import CoursePlannerAPI  # noqa: E402


def main() -> None:
    api = CoursePlannerAPI.demo()

    print("== Audit ==")
    print(api.audit()["summary"])
    print()

    print("== Generated plan ==")
    result = api.generate_plan("Fall 2027")
    print(result["report"])
    print("Plan problems:", api.check_current_plan() or "none")
    print()

    print("== Recommendations for next Fall ==")
    for item in api.recommend(season="Fall", limit=5):
        print(f"{item['code']}: {item['title']} "
              f"(score {item['score']:g}) — {'; '.join(item['reasons'])}")
    print()

    print("== GPA forecast ==")
    needed = api.required_average(target_gpa=3.5, future_credits=30)
    print(f"Current GPA {api.gpa():.2f}; average needed over the next "
          f"30 credits for a 3.50 overall: {needed}")
    print()

    print("== Bottleneck courses ==")
    for item in api.bottlenecks(limit=5):
        print(f"{item['code']} unlocks {item['unlocks']} downstream courses")


if __name__ == "__main__":
    main()
