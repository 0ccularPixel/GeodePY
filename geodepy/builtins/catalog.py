"""Curated, versioned metadata for commonly used Geode APIs.

This catalog is descriptive metadata, not a claim that every entry is currently
translatable by the prototype compiler. SDK introspection will validate symbols
against the user's installed headers before code generation.
"""

from __future__ import annotations

from typing import Any

BUILTIN_APIS: dict[str, dict[str, Any]] = {
    "geode.log": {
        "kind": "namespace",
        "cpp": "geode::log",
        "description": "Geode logging utilities.",
        "members": {
            "info": {"kind": "function", "cpp": "geode::log::info", "signature": "info(message)", "supported_by_prototype": True},
            "warn": {"kind": "function", "cpp": "geode::log::warn", "signature": "warn(message)"},
            "error": {"kind": "function", "cpp": "geode::log::error", "signature": "error(message)"},
            "debug": {"kind": "function", "cpp": "geode::log::debug", "signature": "debug(message)"},
        },
        "source": "https://docs.geode-sdk.org/",
    },
    "geode.Mod": {
        "kind": "class",
        "cpp": "geode::Mod",
        "description": "The currently loaded Geode mod instance and mod metadata APIs.",
        "source": "https://docs.geode-sdk.org/",
    },
    "geode.Loader": {
        "kind": "class",
        "cpp": "geode::Loader",
        "description": "Geode loader and installed-mod discovery APIs.",
        "source": "https://docs.geode-sdk.org/",
    },
    "cocos2d.CCNode": {
        "kind": "class",
        "cpp": "cocos2d::CCNode",
        "description": "Base scene-graph node used throughout Geometry Dash.",
        "source": "https://docs.geode-sdk.org/",
    },
    "cocos2d.CCLayer": {
        "kind": "class",
        "cpp": "cocos2d::CCLayer",
        "description": "Base layer node.",
        "source": "https://docs.geode-sdk.org/",
    },
    "cocos2d.CCSprite": {
        "kind": "class",
        "cpp": "cocos2d::CCSprite",
        "description": "2D sprite node.",
        "source": "https://docs.geode-sdk.org/",
    },
    "cocos2d.CCLabelBMFont": {
        "kind": "class",
        "cpp": "cocos2d::CCLabelBMFont",
        "description": "Bitmap-font label node.",
        "source": "https://docs.geode-sdk.org/",
    },
    "geode.hooks": {
        "kind": "concept",
        "cpp": "Geode $modify / $override",
        "description": "Geode's compile-time hook and modification system. Requires SDK-aware native generation.",
        "source": "https://docs.geode-sdk.org/",
    },
    "geode.events": {
        "kind": "concept",
        "cpp": "geode::EventListener",
        "description": "Geode event listeners and event propagation.",
        "source": "https://docs.geode-sdk.org/",
    },
}


def get_api(name: str) -> dict[str, Any] | None:
    """Return built-in API metadata by dotted Python-facing name."""
    return BUILTIN_APIS.get(name)
