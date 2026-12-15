"""Safe helpers for editing Geode mod.json dependency declarations."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from geodepy.diagnostics import GeodePyError


def add_dependency(
    manifest_path: str | Path,
    dependency: dict[str, str],
) -> dict[str, Any]:
    """Add or update a dependency in mod.json without discarding other fields."""
    path = Path(manifest_path)
    if not path.is_file():
        raise GeodePyError("mod.json was not found.", filename=str(path), code="GPY3001")

    try:
        manifest = json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, json.JSONDecodeError) as error:
        raise GeodePyError(
            f"Could not read mod.json: {error}",
            filename=str(path),
            code="GPY3002",
        ) from error

    if not isinstance(manifest, dict):
        raise GeodePyError("mod.json root must be an object.", filename=str(path), code="GPY3003")

    dep_id = dependency.get("id")
    if not dep_id:
        raise ValueError("dependency requires a non-empty id")

    dependencies = manifest.setdefault("dependencies", [])
    if not isinstance(dependencies, list):
        raise GeodePyError(
            "mod.json dependencies must be an array.",
            filename=str(path),
            code="GPY3004",
        )

    updated = False
    for index, existing in enumerate(dependencies):
        if isinstance(existing, dict) and existing.get("id") == dep_id:
            dependencies[index] = {**existing, **dependency}
            updated = True
            break
    if not updated:
        dependencies.append(dependency)

    path.write_text(json.dumps(manifest, indent=4) + "\n", encoding="utf-8")
    return manifest
