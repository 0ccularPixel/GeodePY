"""Curated metadata for commonly used Geode ecosystem dependencies."""

from __future__ import annotations

COMMON_DEPENDENCIES = {
    "geode.node_ids": {
        "id": "geode.node-ids",
        "name": "Node IDs",
        "version": ">=v1.24.1",
        "description": "Standard node IDs for Geode layers.",
        "repository": "https://github.com/geode-sdk/NodeIDs",
        "documentation": "https://docs.geode-sdk.org/tutorials/nodetree",
    },
    "geode.node-ids": {
        "id": "geode.node-ids",
        "name": "Node IDs",
        "version": ">=v1.24.1",
        "description": "Standard node IDs for Geode layers.",
        "repository": "https://github.com/geode-sdk/NodeIDs",
        "documentation": "https://docs.geode-sdk.org/tutorials/nodetree",
    },
}


def find_dependency(query: str) -> dict[str, str] | None:
    """Find a built-in integration by alias, name, or actual Geode mod ID."""
    key = query.strip().lower()
    item = COMMON_DEPENDENCIES.get(key)
    if item:
        return dict(item)
    for candidate in COMMON_DEPENDENCIES.values():
        if key in (candidate["id"].lower(), candidate["name"].lower()):
            return dict(candidate)
    return None
