"""University Course Planner.

A standard-library-only toolkit for course catalogs, prerequisite graphs,
degree audits, multi-term plan generation, scheduling, GPA forecasting,
recommendations, reporting, and JSON/CSV persistence.
"""
from .api import CoursePlannerAPI
from .catalog import Catalog
from .config import PlannerConfig
from .degree import AuditResult, audit_degree
from .errors import (CycleError, DuplicateError, NotFoundError, PersistenceError,
                     PlannerError, ScheduleConflictError, ValidationError)
from .grades import compute_gpa, grade_points, required_average
from .models import (Course, DegreeProgram, LearnerProfile, PlanEntry,
                     RequirementGroup, Term)
from .planner import Plan, PlanGenerator, PlanResult, check_plan
from .prerequisites import PrerequisiteGraph
from .recommendations import recommend_next
from .search import SearchFilters, search_courses

__version__ = "1.0.0"

__all__ = [
    "AuditResult", "Catalog", "Course", "CoursePlannerAPI", "CycleError",
    "DegreeProgram", "DuplicateError", "LearnerProfile", "NotFoundError",
    "PersistenceError", "Plan", "PlanEntry", "PlanGenerator", "PlanResult",
    "PlannerConfig", "PlannerError", "PrerequisiteGraph", "RequirementGroup",
    "ScheduleConflictError", "SearchFilters", "Term", "ValidationError",
    "audit_degree", "check_plan", "compute_gpa", "grade_points",
    "recommend_next", "required_average", "search_courses", "__version__",
]
