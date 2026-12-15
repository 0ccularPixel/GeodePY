"""GeodePy: a Python-first framework for native Geode mod development."""

from geodepy.compiler import compile_project, compile_source
from geodepy.diagnostics import GeodePyError
from geodepy.dsl import Mod, log

__version__ = "0.1.0"

__all__ = [
    "GeodePyError",
    "Mod",
    "compile_project",
    "compile_source",
    "log",
]
