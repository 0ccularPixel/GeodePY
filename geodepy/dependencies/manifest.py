"""Helpers for writing Geode mod metadata and dependency maps."""
from __future__ import annotations
import json
from pathlib import Path
from typing import Any
from geodepy.diagnostics import GeodePyError


def _read(path: Path) -> dict[str, Any]:
    try:
        manifest = json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, json.JSONDecodeError) as error:
        raise GeodePyError(f"Could not read mod.json: {error}", filename=str(path), code="GPY3002") from error
    if not isinstance(manifest, dict):
        raise GeodePyError("mod.json root must be an object.", filename=str(path), code="GPY3003")
    return manifest


def _write(path: Path, manifest: dict[str, Any]) -> None:
    path.write_text(json.dumps(manifest, indent=4) + "\n", encoding="utf-8")


def merge_manifest(path: str | Path, metadata: dict[str, Any],
                   dependencies: list[dict[str, Any]]) -> dict[str, Any]:
    manifest_path = Path(path)
    manifest = _read(manifest_path)
    for key, value in metadata.items():
        if value is not None:
            manifest[key] = value
    dep_map = manifest.setdefault("dependencies", {})
    if not isinstance(dep_map, dict):
        raise GeodePyError("mod.json dependencies must be an object mapping mod IDs to versions.", filename=str(path), code="GPY3004")
    for dep in dependencies:
        dep_map[dep["id"]] = dep["version"] if dep.get("required", True) else {
            "version": dep["version"], "required": False
        }
    _write(manifest_path, manifest)
    return manifest


def add_dependency(manifest_path: str | Path, dependency: dict[str, Any]) -> dict[str, Any]:
    """Add or update one dependency while preserving all other manifest fields."""
    path = Path(manifest_path)
    manifest = _read(path)
    dep_id = dependency.get("id")
    if not isinstance(dep_id, str) or not dep_id.strip():
        raise ValueError("dependency requires a non-empty id")
    version = dependency.get("version", "any")
    dep_map = manifest.setdefault("dependencies", {})
    if not isinstance(dep_map, dict):
        raise GeodePyError("mod.json dependencies must be an object.", filename=str(path), code="GPY3004")
    dep_map[dep_id] = version if dependency.get("required", True) else {
        "version": version, "required": False
    }
    _write(path, manifest)
    return manifest
