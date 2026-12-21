"""Typed errors for the course planner."""


class PlannerError(Exception):
    """Base error for all planner operations."""


class ValidationError(PlannerError):
    """Raised when user supplied data fails validation."""


class NotFoundError(PlannerError):
    """Raised when a referenced course, term, or program is missing."""


class DuplicateError(PlannerError):
    """Raised when adding an item whose identifier already exists."""


class CycleError(PlannerError):
    """Raised when prerequisite relationships form a cycle."""

    def __init__(self, cycle):
        self.cycle = list(cycle)
        super().__init__("Prerequisite cycle detected: " + " -> ".join(self.cycle))


class ScheduleConflictError(PlannerError):
    """Raised when a strict scheduling operation finds a time conflict."""


class PersistenceError(PlannerError):
    """Raised when reading or writing planner data fails."""
