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
    parent: str = "center"
    parent_id: str | None = None
    relative: bool = False


def button(text: str, *, on_click: Callable | str, position=(0, 0),
           id: str | None = None, scale: float = 1.0, parent: str = "center",
           parent_id: str | None = None, relative: bool = False, page_layer_id: str | None = None,
           page_layer_class: str = "MenuLayer") -> None:
    """Declare a native button in the selected UI parent."""
    raise RuntimeError("GeodePy UI declarations are compiled into native C++.")


def label(text: str, *, position=(0, 0), id: str | None = None,
          scale: float = 1.0, parent: str = "center",
          parent_id: str | None = None, relative: bool = False, page_layer_id: str | None = None,
           page_layer_class: str = "MenuLayer") -> None:
    """Declare a native bitmap-font label in the selected UI parent."""
    raise RuntimeError("GeodePy UI declarations are compiled into native C++.")


def sprite(image: str, *, position=(0, 0), id: str | None = None,
           scale: float = 1.0, parent: str = "center",
           parent_id: str | None = None, relative: bool = False, page_layer_id: str | None = None,
           page_layer_class: str = "MenuLayer") -> None:
    """Add a native CCSprite to the selected UI parent."""
    raise RuntimeError("GeodePy UI declarations are compiled into native C++.")


def toggle(text: str, *, on_click: Callable | str, position=(0, 0),
           id: str | None = None, scale: float = 1.0,
           default: bool = False, parent: str = "center",
           parent_id: str | None = None, relative: bool = False, page_layer_id: str | None = None,
           page_layer_class: str = "MenuLayer") -> None:
    """Declare a native Geometry Dash checkbox/toggler in the selected parent."""
    raise RuntimeError("GeodePy UI declarations are compiled into native C++.")


def image_button(image: str, *, on_click: Callable | str, position=(0, 0),
                 id: str | None = None, scale: float = 1.0, parent: str = "center",
                 parent_id: str | None = None, relative: bool = False, page_layer_id: str | None = None,
           page_layer_class: str = "MenuLayer") -> None:
    """Declare a sprite-backed menu button in the selected UI parent."""
    raise RuntimeError("GeodePy UI declarations are compiled into native C++.")


def info_button(*, on_click: Callable | str, text: str = "Quote",
                id: str | None = None, scale: float = 1.0,
                parent: str = "bottom-menu", parent_id: str | None = None,
                relative: bool = False, page_layer_id: str | None = None,
           page_layer_class: str = "MenuLayer") -> None:
    """Add a labeled circular button to a selected menu parent."""
    raise RuntimeError("GeodePy UI declarations are compiled into native C++.")


def pause_menu_button(*, on_click: Callable | str, text: str = "Quote",
                      position=(0, 0), id: str | None = None,
                      scale: float = 1.0, parent_id: str = "right-button-menu",
                      page_layer_id: str = "mainlayer") -> None:
    """Add a circular button to PauseLayer > mainlayer > right-button-menu.

    GeodePy recursively resolves both node IDs, verifies the target is a CCMenu,
    inserts the item, then refreshes the menu layout. Override IDs only when the
    target game's node hierarchy differs.
    """
    raise RuntimeError("GeodePy UI declarations are compiled into native C++.")
