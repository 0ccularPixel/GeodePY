"""GeodePy: a Python-first framework for native Geode mod development.

Importing GeodePy exposes built-in declarations and API metadata. External
Geode mods are resolved by the native Geode toolchain from generated mod.json.
"""
from geodepy.compiler import compile_project, compile_source
from geodepy.diagnostics import GeodePyError
from geodepy.dsl import Mod, log
from geodepy.dependencies import Deps, DependencySpec
from geodepy.builtins import API_CATALOG, COMMON_DEPENDENCIES, NODE_IDS

__version__ = "0.2.0"

# These fields mirror common mod.json metadata and are read by the compiler
# from literal assignments in the user's source file.
name: str | None = None
id: str | None = None
desc: str | None = None
version: str | None = None
developer: str | None = None
geode: str | None = None
gd: dict[str, str] | str | None = None

__all__ = [
    "API_CATALOG", "COMMON_DEPENDENCIES", "Deps", "DependencySpec",
    "GeodePyError", "Mod", "NODE_IDS", "compile_project", "compile_source",
    "developer", "desc", "geode", "gd", "id", "log", "name", "version",
]
