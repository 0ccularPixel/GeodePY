"""Curated metadata for commonly used Geode ecosystem dependencies."""
from __future__ import annotations

COMMON_DEPENDENCIES = {
    "geode.node_ids": {
        "id": "geode.node-ids", "name": "Node IDs", "version": ">=v1.25.1",
        "description": "Standard node IDs for Geode layers.",
        "repository": "https://github.com/geode-sdk/NodeIDs",
        "documentation": "https://docs.geode-sdk.org/tutorials/nodetree",
        "header": "Geode/utils/NodeIDs.hpp",
        "kind": "integration",
    },
    "geode.node-ids": {
        "id": "geode.node-ids", "name": "Node IDs", "version": ">=v1.25.1",
        "description": "Standard node IDs for Geode layers.",
        "repository": "https://github.com/geode-sdk/NodeIDs",
        "documentation": "https://docs.geode-sdk.org/tutorials/nodetree",
        "header": "Geode/utils/NodeIDs.hpp",
        "kind": "integration",
    },
    "geode.texture_loader": {
        "id": "geode.texture-loader", "name": "Texture Loader", "version": ">=v1.11.0",
        "description": "Texture pack discovery and application API.",
        "header": "geode.texture-loader/include/TextureLoader.hpp",
        "documentation": "https://github.com/geode-sdk/textureldr",
        "kind": "api",
    },
    "geode.texture-loader": {
        "id": "geode.texture-loader", "name": "Texture Loader", "version": ">=v1.11.0",
        "description": "Texture pack discovery and application API.",
        "header": "geode.texture-loader/include/TextureLoader.hpp",
        "documentation": "https://github.com/geode-sdk/textureldr",
        "kind": "api",
    },
    "geode.custom-keybinds": {
        "id": "geode.custom-keybinds", "name": "Custom Keybinds", "version": "any",
        "description": "Geode's cross-platform custom keybind settings and input integration.",
        "repository": "https://github.com/geode-sdk/CustomKeybinds",
        "documentation": "https://github.com/geode-sdk/CustomKeybinds",
        "kind": "integration",
    },
    "geode.custom_keybinds": {
        "id": "geode.custom-keybinds", "name": "Custom Keybinds", "version": "any",
        "description": "Geode's cross-platform custom keybind settings and input integration.",
        "repository": "https://github.com/geode-sdk/CustomKeybinds",
        "documentation": "https://github.com/geode-sdk/CustomKeybinds",
        "kind": "integration",
    },
    "geode.gmd_api": {
        "id": "hjfod.gmd-api", "name": "GMD API", "version": ">=v1.0.0",
        "description": "API for working with Geometry Dash .GMD files.",
        "header": "hjfod.gmd-api/include/GMD.hpp",
        "documentation": "https://docs.geode-sdk.org/mods/dependencies/",
        "kind": "api",
    },
    "hjfod.gmd-api": {
        "id": "hjfod.gmd-api", "name": "GMD API", "version": ">=v1.0.0",
        "description": "API for working with Geometry Dash .GMD files.",
        "header": "hjfod.gmd-api/include/GMD.hpp",
        "documentation": "https://docs.geode-sdk.org/mods/dependencies/",
        "kind": "api",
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
