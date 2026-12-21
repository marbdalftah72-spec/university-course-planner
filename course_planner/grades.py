"""Grade points, GPA computation, and grade forecasting."""
from __future__ import annotations

from collections.abc import Iterable, Mapping

from .errors import ValidationError

GRADE_POINTS: dict[str, float] = {
    "A+": 4.0, "A": 4.0, "A-": 3.7,
    "B+": 3.3, "B": 3.0, "B-": 2.7,
    "C+": 2.3, "C": 2.0, "C-": 1.7,
    "D+": 1.3, "D": 1.0, "D-": 0.7,
    "F": 0.0, "P": 0.0, "NP": 0.0, "W": 0.0, "I": 0.0,
}
NON_GPA_GRADES = {"P", "NP", "W", "I"}


def grade_points(grade: str) -> float:
    value = str(grade).strip().upper()
    if value not in GRADE_POINTS:
        raise ValidationError(f"Unknown grade: {grade!r}")
    return GRADE_POINTS[value]


def is_passing(grade: str, threshold: float = 1.0) -> bool:
    value = str(grade).strip().upper()
    if value == "P":
        return True
    if value in {"NP", "W", "I"}:
        return False
    return grade_points(value) >= threshold


def compute_gpa(records: Iterable[tuple[float, str]]) -> float:
    """Credit-weighted GPA from ``(credits, grade)`` pairs."""
    total_points = 0.0
    total_credits = 0.0
    for credits, grade in records:
        value = str(grade).strip().upper()
        if value in NON_GPA_GRADES:
            continue
        if float(credits) <= 0:
            raise ValidationError("Credits must be positive for GPA")
        total_points += float(credits) * grade_points(value)
        total_credits += float(credits)
    if total_credits == 0:
        return 0.0
    return round(total_points / total_credits, 4)


def gpa_from_completed(completed: Mapping[str, str], credits_by_code: Mapping[str, float]) -> float:
    records = []
    for code, grade in completed.items():
        if code in credits_by_code:
            records.append((credits_by_code[code], grade))
    return compute_gpa(records)


def earned_credits(records: Iterable[tuple[float, str]], threshold: float = 1.0) -> float:
    return round(sum(float(c) for c, g in records if is_passing(g, threshold)), 2)


def projected_gpa(current_gpa: float, current_credits: float,
                  future: Iterable[tuple[float, str]]) -> float:
    future_list = [(float(c), g) for c, g in future
                   if str(g).strip().upper() not in NON_GPA_GRADES]
    future_credits = sum(c for c, _ in future_list)
    if current_credits + future_credits == 0:
        return 0.0
    points = current_gpa * current_credits + sum(c * grade_points(g) for c, g in future_list)
    return round(points / (current_credits + future_credits), 4)


def required_average(current_gpa: float, current_credits: float,
                     target_gpa: float, future_credits: float) -> float | None:
    """Average grade points needed over future credits to hit a target GPA.

    Returns ``None`` when the target is mathematically unreachable.
    """
    if future_credits <= 0:
        raise ValidationError("Future credits must be positive")
    if not (0 <= target_gpa <= 4.0):
        raise ValidationError("Target GPA must be between 0 and 4")
    needed = (target_gpa * (current_credits + future_credits)
              - current_gpa * current_credits) / future_credits
    if needed > 4.0:
        return None
    return round(max(0.0, needed), 4)


def letter_for_points(points: float) -> str:
    if not (0 <= points <= 4.0):
        raise ValidationError("Grade points must be between 0 and 4")
    for letter in ("A", "A-", "B+", "B", "B-", "C+", "C", "C-", "D+", "D", "D-"):
        if points >= GRADE_POINTS[letter] - 1e-9:
            return letter
    return "F"


def grade_distribution(grades: Iterable[str]) -> dict[str, int]:
    counts: dict[str, int] = {}
    for grade in grades:
        value = str(grade).strip().upper()
        grade_points(value)
        counts[value] = counts.get(value, 0) + 1
    return dict(sorted(counts.items()))
