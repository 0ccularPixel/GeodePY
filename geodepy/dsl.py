"""Declarations and native escape hatches used by GeodePy source files."""
from __future__ import annotations
from typing import Callable, TypeVar
F = TypeVar("F", bound=Callable[..., object])

def _mark(event: str, function: F) -> F:
    setattr(function, "__geodepy_event__", event)
    return function

def on_load(function: F) -> F:
    """Mark a top-level function as the native Geode mod load handler."""
    return _mark("Loaded", function)

def on_menu(function: F) -> F:
    """Mark a function that declares controls attached to the main menu."""
    return _mark("MenuLayer", function)

def on_click(function: F) -> F:
    """Mark a native menu-button callback."""
    return _mark("Click", function)

def log(message: str) -> None:
    """Emit a native Geode info log when compiled."""
    raise RuntimeError("GeodePy DSL calls are compiled into native Geode code.")

def cpp(source: str) -> None:
    """Insert native C++ at file scope or inside a generated handler."""
    raise RuntimeError("GeodePy C++ escape blocks are compiled, not executed in Python.")

def include(header: str) -> None:
    """Include a native header in the generated C++ translation unit."""
    raise RuntimeError("GeodePy include declarations are compiled, not executed in Python.")

def use(mod_id_or_alias: str, headers: list[str] | None = None) -> None:
    """Declare a Geode Index dependency and optionally include public API headers."""
    raise RuntimeError("GeodePy dependency activation is compiled, not executed in Python.")
