"""Planner configuration with validation and JSON round-tripping."""
from __future__ import annotations

from dataclasses import asdict, dataclass

from .errors import ValidationError


@dataclass
class PlannerConfig:
    max_credits_per_term: float = 18.0
    min_credits_per_term: float = 0.0
    include_summer: bool = True
    include_winter: bool = False
    max_terms: int = 16
    max_difficulty_per_term: int = 18
    prefer_easier_first: bool = False
    allow_full_courses: bool = False
    passing_grade_points: float = 1.0

    def __post_init__(self):
        self.validate()

    def validate(self) -> None:
        if not (0 < self.max_credits_per_term <= 30):
            raise ValidationError("max_credits_per_term must be in (0, 30]")
        if not (0 <= self.min_credits_per_term <= self.max_credits_per_term):
            raise ValidationError("min_credits_per_term must not exceed the maximum")
        if not (1 <= int(self.max_terms) <= 40):
            raise ValidationError("max_terms must be between 1 and 40")
        if int(self.max_difficulty_per_term) < 1:
            raise ValidationError("max_difficulty_per_term must be positive")
        if not (0.0 <= self.passing_grade_points <= 4.0):
            raise ValidationError("passing_grade_points must be between 0 and 4")

    def with_overrides(self, **overrides) -> "PlannerConfig":
        data = self.to_dict()
        unknown = set(overrides) - set(data)
        if unknown:
            raise ValidationError(f"Unknown config keys: {sorted(unknown)}")
        data.update(overrides)
        return PlannerConfig(**data)

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict) -> "PlannerConfig":
        if not isinstance(data, dict):
            raise ValidationError("Config data must be an object")
        return cls(**data)
