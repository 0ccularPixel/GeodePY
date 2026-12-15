"""Registry of common Geode ecosystem dependencies.

Entries are metadata for dependency discovery and project generation. A listed
dependency is not automatically downloaded or linked unless the user opts in.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class BuiltinDependency:
    id: str
    version: str
    importance: str
    description: str
    repository: str


COMMON_DEPENDENCIES = {
    "node_ids": BuiltinDependency(
        id="geode.node-ids",
        version="v1.10.0",
        importance="required",
        description="Standard node IDs for Geode layers and mod compatibility.",
        repository="https://github.com/geode-sdk/NodeIDs",
    ),
}


def find_dependency(query: str) -> list[BuiltinDependency]:
    """Search built-in dependency metadata by id, key, or description."""
    needle = query.casefold().strip()
    if not needle:
        return list(COMMON_DEPENDENCIES.values())
    return [
        dependency
        for key, dependency in COMMON_DEPENDENCIES.items()
        if needle in key.casefold()
        or needle in dependency.id.casefold()
        or needle in dependency.description.casefold()
    ]
