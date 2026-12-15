"""Declarations used by GeodePy source files.

These objects describe a mod; they are not a runtime implementation of Geode.
The compiler reads the source AST and translates supported declarations.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, TypeVar

F = TypeVar("F", bound=Callable[..., object])


@dataclass(frozen=True, slots=True)
class Mod:
    """Metadata for a Geode mod."""

    id: str
    name: str
    version: str = "1.0.0"

    def __post_init__(self) -> None:
        if not self.id.strip():
            raise ValueError("Mod id cannot be empty.")
        if not self.name.strip():
            raise ValueError("Mod name cannot be empty.")
        if not self.version.strip():
            raise ValueError("Mod version cannot be empty.")

    def on_load(self, function: F) -> F:
        """Mark a function as the mod's load handler."""
        setattr(function, "__geodepy_event__", "Loaded")
        return function


def log(message: str) -> None:
    """Declare a log operation for the GeodePy compiler.

    This function is a DSL marker and must not be called to execute a mod.
    """
    raise RuntimeError(
        "GeodePy DSL calls are compiled into native Geode code; "
        "they are not executed as ordinary Python."
    )
