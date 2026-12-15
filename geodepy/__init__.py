"""GeodePy: a Python-first framework for native Geode mod development."""
from geodepy.compiler import compile_project, compile_source
from geodepy.diagnostics import GeodePyError
from geodepy.dsl import Mod, log, on_load
from geodepy.dependencies import Deps, DependencySpec
from geodepy.builtins import BUILTIN_APIS, COMMON_DEPENDENCIES, NODE_IDS_DEPENDENCY, NodeIDsIntegration

__version__ = "0.2.0"
name: str | None = None
id: str | None = None
desc: str | None = None
version: str | None = None
developer: str | None = None
geode: str | None = None
gd: dict[str, str] | str | None = None

__all__ = [
    "BUILTIN_APIS", "COMMON_DEPENDENCIES", "Deps", "DependencySpec",
    "GeodePyError", "Mod", "NODE_IDS_DEPENDENCY", "NodeIDsIntegration",
    "compile_project", "compile_source", "developer", "desc", "geode", "gd",
    "id", "log", "name", "on_load", "version",
]
