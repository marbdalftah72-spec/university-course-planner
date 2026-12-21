"""Small shared helpers: codes, terms, times, and text."""
from __future__ import annotations

import re
from collections.abc import Iterable

from .errors import ValidationError

SEASONS = ("Spring", "Summer", "Fall", "Winter")
SEASON_ORDER = {name: index for index, name in enumerate(SEASONS)}
DAYS = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")
DAY_ORDER = {name: index for index, name in enumerate(DAYS)}
_CODE_RE = re.compile(r"^[A-Z]{2,5}\s?\d{3,4}[A-Z]?$")


def normalize_code(code: str) -> str:
    """Normalize a course code such as ``cs 101`` to ``CS101``."""
    if not isinstance(code, str):
        raise ValidationError("Course code must be text")
    cleaned = re.sub(r"[\s\-_]+", "", code.strip().upper())
    if not cleaned:
        raise ValidationError("Course code must not be empty")
    # Re-insert no separator: canonical form is compact, e.g. MATH201.
    if not _CODE_RE.match(cleaned):
        raise ValidationError(f"Invalid course code: {code!r}")
    return cleaned


def is_valid_code(code: object) -> bool:
    try:
        normalize_code(code)  # type: ignore[arg-type]
    except ValidationError:
        return False
    return True


def normalize_season(season: str) -> str:
    if not isinstance(season, str):
        raise ValidationError("Season must be text")
    value = season.strip().title()
    aliases = {"Autumn": "Fall", "Spr": "Spring", "Sum": "Summer"}
    value = aliases.get(value, value)
    if value not in SEASONS:
        raise ValidationError(f"Unknown season: {season!r}; expected one of {SEASONS}")
    return value


def normalize_day(day: str) -> str:
    if not isinstance(day, str):
        raise ValidationError("Day must be text")
    value = day.strip().title()[:3]
    if value not in DAYS:
        raise ValidationError(f"Unknown day: {day!r}")
    return value


def parse_time(value: str) -> int:
    """Parse ``HH:MM`` (24-hour) into minutes after midnight."""
    if not isinstance(value, str):
        raise ValidationError("Time must be text in HH:MM form")
    parts = value.strip().split(":")
    if len(parts) != 2:
        raise ValidationError(f"Invalid time: {value!r}")
    try:
        hour, minute = int(parts[0]), int(parts[1])
    except ValueError as exc:
        raise ValidationError(f"Invalid time: {value!r}") from exc
    if not (0 <= hour <= 23 and 0 <= minute <= 59):
        raise ValidationError(f"Time out of range: {value!r}")
    return hour * 60 + minute


def format_time(minutes: int) -> str:
    if not isinstance(minutes, int) or not 0 <= minutes <= 24 * 60:
        raise ValidationError("Minutes must be an integer in [0, 1440]")
    return f"{minutes // 60:02d}:{minutes % 60:02d}"


def term_key(year: int, season: str) -> tuple[int, int]:
    """Sort key for a term. Spring of a year precedes its Fall."""
    return (int(year), SEASON_ORDER[normalize_season(season)])


def next_term(year: int, season: str) -> tuple[int, str]:
    """Return the following academic term (Spring -> Summer -> Fall -> Winter)."""
    season = normalize_season(season)
    index = SEASON_ORDER[season]
    if index == len(SEASONS) - 1:
        return (int(year) + 1, SEASONS[0])
    return (int(year), SEASONS[index + 1])


def term_sequence(start_year: int, start_season: str, count: int,
                  include_summer: bool = True, include_winter: bool = False):
    """Generate ``count`` consecutive terms, optionally skipping short terms."""
    if count < 0:
        raise ValidationError("Term count must not be negative")
    result: list[tuple[int, str]] = []
    year, season = int(start_year), normalize_season(start_season)
    guard = 0
    while len(result) < count:
        guard += 1
        if guard > count * 4 + 12:
            raise ValidationError("Could not build term sequence")
        skip = (season == "Summer" and not include_summer) or (
            season == "Winter" and not include_winter)
        if not skip:
            result.append((year, season))
        year, season = next_term(year, season)
    return result


def slugify(text: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", str(text).strip().lower()).strip("-")
    return slug or "untitled"


def unique_preserving_order(items: Iterable) -> list:
    seen = set()
    out = []
    for item in items:
        if item not in seen:
            seen.add(item)
            out.append(item)
    return out


def clamp(value: float, low: float, high: float) -> float:
    return max(low, min(high, value))


def percent(part: float, whole: float) -> float:
    if whole <= 0:
        return 100.0 if part >= 0 else 0.0
    return round(clamp(100.0 * part / whole, 0.0, 100.0), 2)
