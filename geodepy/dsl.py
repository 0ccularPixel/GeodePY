"""Declarations used by GeodePy source files."""
from __future__ import annotations
from dataclasses import dataclass
from typing import Callable, TypeVar
F = TypeVar("F", bound=Callable[..., object])

@dataclass(frozen=True, slots=True)
class Mod:
    id: str
    name: str
    version: str = "1.0.0"
    def __post_init__(self) -> None:
        if not self.id.strip() or not self.name.strip() or not self.version.strip():
            raise ValueError("Mod id, name, and version cannot be empty.")
    def on_load(self, function: F) -> F:
        setattr(function, "__geodepy_event__", "Loaded")
        return function

def on_load(function: F) -> F:
    """Mark a top-level function as the native Geode mod load handler."""
    setattr(function, "__geodepy_event__", "Loaded")
    return function

def log(message: str) -> None:
    """Declare a native Geode log operation; this marker is compiled, not run."""
    raise RuntimeError("GeodePy DSL calls are compiled into native Geode code.")
