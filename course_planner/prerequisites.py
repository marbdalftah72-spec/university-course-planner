"""Prerequisite graph analysis: eligibility, chains, cycles, ordering."""
from __future__ import annotations

from collections.abc import Iterable

from .catalog import Catalog
from .errors import CycleError, NotFoundError
from .models import Course
from .utils import normalize_code


class PrerequisiteGraph:
    def __init__(self, catalog: Catalog):
        self.catalog = catalog

    def direct_prerequisites(self, code: str) -> list[str]:
        return list(self.catalog.get(code).prerequisites)

    def transitive_prerequisites(self, code: str) -> list[str]:
        """All ancestors of a course, prerequisites before dependents."""
        ordered: list[str] = []
        seen: set[str] = set()

        def visit(current: str, stack: list[str]):
            if current in stack:
                raise CycleError(stack[stack.index(current):] + [current])
            if current in seen:
                return
            course = self.catalog.find(current)
            if course is None:
                raise NotFoundError(f"Course {current} not found")
            for prereq in course.prerequisites:
                visit(prereq, stack + [current])
            seen.add(current)
            if current != normalize_code(code):
                ordered.append(current)

        visit(normalize_code(code), [])
        return ordered

    def missing(self, code: str, completed: Iterable[str]) -> list[str]:
        done = {normalize_code(c) for c in completed}
        return [c for c in self.transitive_prerequisites(code) if c not in done]

    def direct_missing(self, code: str, completed: Iterable[str]) -> list[str]:
        done = {normalize_code(c) for c in completed}
        return [c for c in self.direct_prerequisites(code) if c not in done]

    def is_eligible(self, code: str, completed: Iterable[str]) -> bool:
        return not self.direct_missing(code, completed)

    def eligible_courses(self, completed: Iterable[str],
                         candidates: Iterable[str] | None = None) -> list[Course]:
        done = {normalize_code(c) for c in completed}
        pool = (self.catalog.all() if candidates is None
                else [self.catalog.get(c) for c in candidates])
        return [c for c in pool if c.code not in done and self.is_eligible(c.code, done)]

    def dependents(self, code: str, transitive: bool = False) -> list[str]:
        key = normalize_code(code)
        direct = [c.code for c in self.catalog.dependents(key)]
        if not transitive:
            return direct
        result: list[str] = []
        queue = list(direct)
        seen = set()
        while queue:
            current = queue.pop(0)
            if current in seen:
                continue
            seen.add(current)
            result.append(current)
            queue.extend(c.code for c in self.catalog.dependents(current))
        return result

    def unlock_count(self, code: str) -> int:
        return len(self.dependents(code, transitive=True))

    def depth(self, code: str) -> int:
        """Length of the longest prerequisite chain ending at this course."""
        course = self.catalog.get(code)
        if not course.prerequisites:
            return 0
        return 1 + max(self.depth(p) for p in course.prerequisites)

    def find_cycle(self) -> list[str] | None:
        state: dict[str, int] = {}  # 0 unvisited implicit, 1 active, 2 done
        stack: list[str] = []

        def visit(code: str):
            state[code] = 1
            stack.append(code)
            course = self.catalog.find(code)
            if course is not None:
                for prereq in course.prerequisites:
                    if state.get(prereq, 0) == 1:
                        return stack[stack.index(prereq):] + [prereq]
                    if state.get(prereq, 0) == 0 and prereq in self.catalog:
                        found = visit(prereq)
                        if found:
                            return found
            stack.pop()
            state[code] = 2
            return None

        for code in self.catalog.codes():
            if state.get(code, 0) == 0:
                found = visit(code)
                if found:
                    return found
        return None

    def assert_acyclic(self) -> None:
        cycle = self.find_cycle()
        if cycle:
            raise CycleError(cycle)

    def topological_order(self, codes: Iterable[str] | None = None) -> list[str]:
        """Order courses so every prerequisite precedes its dependents."""
        self.assert_acyclic()
        wanted = None if codes is None else {normalize_code(c) for c in codes}
        result: list[str] = []
        seen: set[str] = set()

        def visit(code: str):
            if code in seen:
                return
            course = self.catalog.find(code)
            if course is None:
                raise NotFoundError(f"Course {code} not found")
            for prereq in course.prerequisites:
                if wanted is None or prereq in wanted:
                    visit(prereq)
            seen.add(code)
            result.append(code)

        pool = self.catalog.codes() if wanted is None else sorted(wanted)
        for code in pool:
            visit(code)
        return result

    def longest_chain(self) -> list[str]:
        best: list[str] = []
        for code in self.catalog.codes():
            chain = self.transitive_prerequisites(code) + [code]
            # transitive list is topological but may interleave branches;
            # rebuild one longest path by depth for a clean answer.
            path = [code]
            current = self.catalog.get(code)
            while current.prerequisites:
                nxt = max(current.prerequisites, key=lambda p: self.depth(p))
                path.append(nxt)
                current = self.catalog.get(nxt)
            path.reverse()
            if len(path) > len(best):
                best = path
            _ = chain
        return best
