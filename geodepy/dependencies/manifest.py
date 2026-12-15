"""Helpers for writing current Geode mod.json metadata and dependencies."""
from __future__ import annotations
import json
from pathlib import Path
from typing import Any
from geodepy.diagnostics import GeodePyError


def merge_manifest(path: str | Path, metadata: dict[str, Any],
                   dependencies: list[dict[str, Any]]) -> dict[str, Any]:
    manifest_path = Path(path)
    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8-sig"))
    except (OSError, json.JSONDecodeError) as error:
        raise GeodePyError(f"Could not read mod.json: {error}", filename=str(path),
                           code="GPY3002") from error
    if not isinstance(manifest, dict):
        raise GeodePyError("mod.json root must be an object.", filename=str(path), code="GPY3003")
    for key, value in metadata.items():
        if value is not None:
            manifest[key] = value
    dep_map = manifest.setdefault("dependencies", {})
    if not isinstance(dep_map, dict):
        raise GeodePyError("mod.json dependencies must be an object mapping mod IDs to versions.",
                           filename=str(path), code="GPY3004")
    for dep in dependencies:
        dep_map[dep["id"]] = dep["version"]
    manifest_path.write_text(json.dumps(manifest, indent=4) + "\n", encoding="utf-8")
    return manifest


def add_dependency(manifest_path: str | Path, dependency: dict[str, str]) -> dict[str, Any]:
    """Add a dependency using Geode's current ID-to-version manifest format."""
    path = Path(manifest_path)
    try:
        manifest = json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, json.JSONDecodeError) as error:
        raise GeodePyError(f"Could not read mod.json: {error}", filename=str(path),
                           code="GPY3002") from error
    if not isinstance(manifest, dict):
        raise GeodePyError("mod.json root must be an object.", filename=str(path), code="GPY3003")
    dep_id = dependency.get("id")
    if not dep_id:
        raise ValueError("dependency requires a non-empty id")
    dep_map = manifest.setdefault("dependencies", {})
    if not isinstance(dep_map, dict):
        raise GeodePyError("mod.json dependencies must be an object.", filename=str(path),
                           code="GPY3004")
    dep_map[dep_id] = dependency.get("version", "*")
    path.write_text(json.dumps(manifest, indent=4) + "\n", encoding="utf-8")
    return manifest
