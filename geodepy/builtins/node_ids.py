"""Built-in integration metadata for the official NodeIDs Geode mod."""

from __future__ import annotations
from dataclasses import dataclass

NODE_IDS_DEPENDENCY = {
    "id": "geode.node-ids",
    "version": ">=v1.24.1",
    "repository": "https://github.com/geode-sdk/NodeIDs",
    "documentation": "https://docs.geode-sdk.org/tutorials/nodetree",
}

@dataclass(frozen=True, slots=True)
class NodeIDsIntegration:
    dependency_id: str = NODE_IDS_DEPENDENCY["id"]
    version: str = NODE_IDS_DEPENDENCY["version"]

    def dependency_manifest_entry(self) -> dict[str, str]:
        return {self.dependency_id: self.version}

    @staticmethod
    def cpp_include() -> str:
        return "#include <Geode/modify/EditorUI.hpp>"

    @staticmethod
    def provide_for_snippet(variable: str = "this") -> str:
        if not variable.isidentifier():
            raise ValueError("variable must be a valid C++ identifier")
        return f"NodeIDs::provideFor({variable});"
