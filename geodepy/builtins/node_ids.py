"""First-party integration metadata for geode.node-ids.

Node IDs are supplied by the official NodeIDs Geode mod, not invented or
compiled into GeodePy. GeodePy makes the dependency and common access pattern
available as a built-in integration.
"""

from __future__ import annotations

from dataclasses import dataclass

NODE_IDS_DEPENDENCY = {
    "id": "geode.node-ids",
    "version": "v1.10.0",
    "importance": "required",
    "repository": "https://github.com/geode-sdk/NodeIDs",
    "documentation": "https://docs.geode-sdk.org/tutorials/nodetree",
}


@dataclass(frozen=True, slots=True)
class NodeIDsIntegration:
    """Describe NodeIDs integration for generated mod projects."""

    dependency_id: str = NODE_IDS_DEPENDENCY["id"]
    version: str = NODE_IDS_DEPENDENCY["version"]

    def dependency_manifest_entry(self) -> dict[str, str]:
        """Return the upstream-documented Geode mod.json dependency entry."""
        return {
            "id": self.dependency_id,
            "version": self.version,
            "importance": "required",
        }

    @staticmethod
    def cpp_include() -> str:
        """Return the documented Geode EditorUI modification include."""
        return "#include <Geode/modify/EditorUI.hpp>"

    @staticmethod
    def provide_for_snippet(variable: str = "this") -> str:
        """Return the documented call used after a layer has initialized."""
        if not variable.isidentifier():
            raise ValueError("variable must be a valid C++ identifier")
        return f"NodeIDs::provideFor({variable});"
