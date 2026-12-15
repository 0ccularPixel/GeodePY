"""Declarative UI primitives understood by the GeodePy native compiler."""
from __future__ import annotations
from dataclasses import dataclass
from typing import Callable

@dataclass(frozen=True, slots=True)
class UIElement:
    kind: str
    text: str
    x: float = 0
    y: float = 0
    callback: str | None = None
    element_id: str | None = None
    scale: float = 1.0

def button(text: str, *, on_click: Callable | str, position=(0, 0),
           id: str | None = None, scale: float = 1.0, parent: str = "center",\n           parent_id: str | None = None, relative: bool = False) -> None:
    """Declare a native Geode menu button inside an on_menu handler."""
    raise RuntimeError("GeodePy UI declarations are compiled into native C++.")

def label(text: str, *, position=(0, 0), id: str | None = None,
          scale: float = 1.0) -> None:
    """Declare a native bitmap-font label inside an on_menu handler."""
    raise RuntimeError("GeodePy UI declarations are compiled into native C++.")


def sprite(image: str, *, position=(0, 0), id: str | None = None,
           scale: float = 1.0) -> None:
    """Add a native CCSprite using an image in the mod's resources directory."""
    raise RuntimeError("GeodePy UI declarations are compiled into native C++.")


def toggle(text: str, *, on_click: Callable | str, position=(0, 0),
           id: str | None = None, scale: float = 1.0,
           default: bool = False, parent: str = "center",\n           parent_id: str | None = None, relative: bool = False) -> None:
    """Declare a native Geometry Dash checkbox/toggler in the main menu."""
    raise RuntimeError("GeodePy UI declarations are compiled into native C++.")

def image_button(image: str, *, on_click: Callable | str, position=(0, 0),
                 id: str | None = None, scale: float = 1.0) -> None:
    """Declare a native sprite-backed menu button using a project resource image."""
    raise RuntimeError("GeodePy UI declarations are compiled into native C++.")


def info_button(*, on_click: Callable | str, text: str = "Quote",
                id: str | None = None, scale: float = 1.0) -> None:
    """Add a labeled circular button to the existing bottom-menu beside the Geode button."""
    raise RuntimeError("GeodePy UI declarations are compiled into native C++.")
