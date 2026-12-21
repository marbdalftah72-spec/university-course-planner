"""JSON persistence for catalogs, programs, profiles, plans, and config."""
from __future__ import annotations

import json
import os
import tempfile
from pathlib import Path

from .catalog import Catalog
from .config import PlannerConfig
from .errors import PersistenceError
from .models import DegreeProgram, LearnerProfile
from .planner import Plan

SCHEMA_VERSION = 1


def workspace_to_dict(catalog: Catalog, program: DegreeProgram | None = None,
                      profile: LearnerProfile | None = None,
                      plan: Plan | None = None,
                      config: PlannerConfig | None = None) -> dict:
    return {
        "schema_version": SCHEMA_VERSION,
        "catalog": catalog.to_dict(),
        "program": program.to_dict() if program else None,
        "profile": profile.to_dict() if profile else None,
        "plan": plan.to_dict() if plan else None,
        "config": config.to_dict() if config else None,
    }


def workspace_from_dict(data: dict) -> dict:
    if not isinstance(data, dict):
        raise PersistenceError("Workspace data must be a JSON object")
    version = data.get("schema_version", SCHEMA_VERSION)
    if version != SCHEMA_VERSION:
        raise PersistenceError(f"Unsupported schema version: {version!r}")
    try:
        return {
            "catalog": Catalog.from_dict(data.get("catalog") or {"courses": []}),
            "program": (DegreeProgram.from_dict(data["program"])
                        if data.get("program") else None),
            "profile": (LearnerProfile.from_dict(data["profile"])
                        if data.get("profile") else None),
            "plan": Plan.from_dict(data["plan"]) if data.get("plan") else None,
            "config": (PlannerConfig.from_dict(data["config"])
                       if data.get("config") else PlannerConfig()),
        }
    except PersistenceError:
        raise
    except Exception as exc:
        raise PersistenceError(f"Could not load workspace: {exc}") from exc


def save_workspace(path: str | Path, catalog: Catalog,
                   program: DegreeProgram | None = None,
                   profile: LearnerProfile | None = None,
                   plan: Plan | None = None,
                   config: PlannerConfig | None = None) -> Path:
    target = Path(path)
    payload = workspace_to_dict(catalog, program, profile, plan, config)
    text = json.dumps(payload, indent=2, sort_keys=True) + "\n"
    target.parent.mkdir(parents=True, exist_ok=True)
    # Write to a sibling temporary file, then rename, so an interrupted
    # write never leaves a half-written workspace behind.
    fd, tmp_name = tempfile.mkstemp(dir=str(target.parent), suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            handle.write(text)
        os.replace(tmp_name, target)
    except OSError as exc:
        try:
            os.unlink(tmp_name)
        except OSError:
            pass
        raise PersistenceError(f"Could not save workspace to {target}: {exc}") from exc
    return target


def load_workspace(path: str | Path) -> dict:
    target = Path(path)
    try:
        text = target.read_text(encoding="utf-8")
    except OSError as exc:
        raise PersistenceError(f"Could not read {target}: {exc}") from exc
    try:
        data = json.loads(text)
    except json.JSONDecodeError as exc:
        raise PersistenceError(f"Invalid JSON in {target}: {exc}") from exc
    return workspace_from_dict(data)


def save_json(path: str | Path, payload: dict) -> Path:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n",
                      encoding="utf-8")
    return target


def load_json(path: str | Path) -> dict:
    target = Path(path)
    try:
        return json.loads(target.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise PersistenceError(f"Could not load JSON from {target}: {exc}") from exc
