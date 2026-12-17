"""Declarations and native escape hatches used by GeodePy source files."""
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


def on_button(function: F) -> F:
    """Mark a callback for a runtime-created geode::Button; receives no arguments."""
    return _mark("Button", function)


def button_node(text: str, callback: F, font: str = "bigFont.fnt"):
    """Create a native Geode Button with a label and an @geodepy.on_button callback."""
    raise RuntimeError("GeodePy native button factories are compiled into native C++.")

def on_update(function: F) -> F:
    """Run a native callback after each PlayLayer update; receives frame delta time."""
    return _mark("Update", function)

def on_imgui(function: F) -> F:
    """Register an ImGui draw callback rendered every frame by gd-imgui-cocos."""
    return _mark("ImGui", function)

def alert(title: str, message: str, button: str = "OK") -> None:
    """Show a native Geode alert popup from a compiled callback."""
    raise RuntimeError("GeodePy DSL calls are compiled into native Geode code.")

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


def set_visible(id: str, visible: bool) -> None:
    """Set the visibility of a previously declared UI node by ID."""
    raise RuntimeError("GeodePy UI state calls are compiled into native C++.")

def set_scale(id: str, scale: float) -> None:
    """Change the scale of a previously declared UI node by ID."""
    raise RuntimeError("GeodePy UI state calls are compiled into native C++.")

def set_text(id: str, text: str) -> None:
    """Change the text of a previously declared bitmap-font label by ID."""
    raise RuntimeError("GeodePy UI state calls are compiled into native C++.")


def debug(message: str) -> None:
    """Emit a native Geode debug log."""
    raise RuntimeError("GeodePy logging calls are compiled into native Geode code.")

def warn(message: str) -> None:
    """Emit a native Geode warning log."""
    raise RuntimeError("GeodePy logging calls are compiled into native Geode code.")

def error(message: str) -> None:
    """Emit a native Geode error log."""
    raise RuntimeError("GeodePy logging calls are compiled into native Geode code.")


def is_toggled(id: str) -> bool:
    """Read the current state of a declared native toggle in a callback."""
    raise RuntimeError("GeodePy UI state reads are compiled into native C++.")

def set_toggled(id: str, toggled: bool) -> None:
    """Set the current state of a declared native toggle in a callback."""
    raise RuntimeError("GeodePy UI state writes are compiled into native C++.")


def hook(class_name: str, method_name: str, *, call_original: bool = True,
         parameters: list[str] | None = None, returns: str = "void",
         const_method: bool = False):
    """Declare a native C++ method hook with an explicitly supplied signature."""
    def decorate(function: F) -> F:
        setattr(function, "__geodepy_hook__", {
            "class_name": class_name,
            "method_name": method_name,
            "call_original": call_original,
            "parameters": parameters or [],
            "returns": returns,
            "const_method": const_method,
        })
        return function
    return decorate


def get_setting(key: str, default: bool | int | float | str):
    """Read a declared Geode mod setting using its native C++ value type."""
    raise RuntimeError("GeodePy setting access is compiled into native Geode code.")

def set_setting(key: str, value: bool | int | float | str) -> None:
    """Update a declared Geode mod setting."""
    raise RuntimeError("GeodePy setting access is compiled into native Geode code.")

def get_saved(key: str, default: bool | int | float | str):
    """Read a persistently saved Geode mod value, creating its default if absent."""
    raise RuntimeError("GeodePy saved values are compiled into native Geode code.")

def set_saved(key: str, value: bool | int | float | str) -> None:
    """Persist a value in the Geode mod save container."""
    raise RuntimeError("GeodePy saved values are compiled into native Geode code.")


def set_position(id: str, x: float, y: float) -> None:
    """Set a declared UI node's Cocos2d position."""
    raise RuntimeError("GeodePy UI state calls are compiled into native C++.")

def set_rotation(id: str, degrees: float) -> None:
    """Set a declared UI node's rotation in degrees."""
    raise RuntimeError("GeodePy UI state calls are compiled into native C++.")

def set_opacity(id: str, opacity: int) -> None:
    """Set a declared UI node's opacity from 0 to 255."""
    raise RuntimeError("GeodePy UI state calls are compiled into native C++.")

def set_color(id: str, red: int, green: int, blue: int) -> None:
    """Set a declared UI node's RGB tint."""
    raise RuntimeError("GeodePy UI state calls are compiled into native C++.")

def set_enabled(id: str, enabled: bool) -> None:
    """Enable or disable a declared menu button or toggle."""
    raise RuntimeError("GeodePy UI state calls are compiled into native C++.")

def play_sound(sound: str) -> None:
    """Play a Geometry Dash sound/effect by its resource name."""
    raise RuntimeError("GeodePy sound calls are compiled into native Geode code.")

def notify(message: str, icon: str = "info", duration: float = 1.8) -> None:
    """Show a small Geode notification; icon is none/loading/success/warning/error/info."""
    raise RuntimeError("GeodePy notification calls are compiled into native Geode code.")

def window_width() -> float:
    """Return the current Cocos2d window width."""
    raise RuntimeError("GeodePy geometry queries are compiled into native Geode code.")

def window_height() -> float:
    """Return the current Cocos2d window height."""
    raise RuntimeError("GeodePy geometry queries are compiled into native Geode code.")

def mouse_x() -> float:
    """Return the current mouse X coordinate in Cocos2d points."""
    raise RuntimeError("GeodePy mouse queries are compiled into native Geode code.")

def mouse_y() -> float:
    """Return the current mouse Y coordinate in Cocos2d points."""
    raise RuntimeError("GeodePy mouse queries are compiled into native Geode code.")

def set_mouse_position(x: float, y: float) -> None:
    """Set the mouse position using Geode's platform-aware Cocos utility."""
    raise RuntimeError("GeodePy mouse operations are compiled into native Geode code.")

def random_int(minimum: int, maximum: int) -> int:
    """Return a pseudo-random integer in the inclusive range."""
    raise RuntimeError("GeodePy random helpers are compiled into native Geode code.")

def random_float(minimum: float, maximum: float) -> float:
    """Return a pseudo-random floating-point value in the given range."""
    raise RuntimeError("GeodePy random helpers are compiled into native Geode code.")


def center_x() -> float:
    """Return the horizontal center of the current game window."""
    raise RuntimeError("GeodePy geometry helpers are compiled into native Geode code.")

def center_y() -> float:
    """Return the vertical center of the current game window."""
    raise RuntimeError("GeodePy geometry helpers are compiled into native Geode code.")

def clamp(value: float, minimum: float, maximum: float) -> float:
    """Clamp a number between a minimum and maximum."""
    raise RuntimeError("GeodePy math helpers are compiled into native Geode code.")

def lerp(start: float, end: float, amount: float) -> float:
    """Linearly interpolate between start and end; amount is usually 0.0 to 1.0."""
    raise RuntimeError("GeodePy math helpers are compiled into native Geode code.")

def distance(x1: float, y1: float, x2: float, y2: float) -> float:
    """Return the straight-line distance between two points."""
    raise RuntimeError("GeodePy math helpers are compiled into native Geode code.")

def random_chance(percent: float) -> bool:
    """Return True with the given percentage chance (0 to 100)."""
    raise RuntimeError("GeodePy random helpers are compiled into native Geode code.")

def random_choice(values: list[str]) -> str:
    """Pick a random string from a local string list; returns an empty string for an empty list."""
    raise RuntimeError("GeodePy random helpers are compiled into native Geode code.")

def set_anchor(id: str, x: float, y: float) -> None:
    """Set a declared UI node's normalized anchor point."""
    raise RuntimeError("GeodePy UI state calls are compiled into native C++.")

def set_scale_xy(id: str, x: float, y: float) -> None:
    """Set independent horizontal and vertical scale values."""
    raise RuntimeError("GeodePy UI state calls are compiled into native C++.")

def set_content_size(id: str, width: float, height: float) -> None:
    """Set a declared UI node's content size in Cocos2d points."""
    raise RuntimeError("GeodePy UI state calls are compiled into native C++.")

def set_z_order(id: str, z: int) -> None:
    """Set a declared UI node's z-order."""
    raise RuntimeError("GeodePy UI state calls are compiled into native C++.")

def set_cascade_opacity(id: str, enabled: bool) -> None:
    """Enable or disable cascading opacity for a declared RGBA node."""
    raise RuntimeError("GeodePy UI state calls are compiled into native C++.")

def remove_node(id: str) -> None:
    """Remove a declared UI node from its parent."""
    raise RuntimeError("GeodePy UI state calls are compiled into native C++.")

def node(id: str):
    """Return a native CCNode handle from the current hooked layer.

    Handles expose Cocos2d transforms, state getters, child lookup and
    management, actions, layout, and safe type-checked Geode UI operations.
    """
    raise RuntimeError("GeodePy node handles are compiled into native C++.")


def get_node_id(layer: str, name: str) -> str:
    """Resolve a known Geometry Dash node ID by layer and catalog key at compile time."""
    raise RuntimeError("GeodePy NodeIDs lookups are resolved by the native compiler.")


def is_mod_loaded(mod_id: str) -> bool:
    """Check whether a Geode mod ID is currently loaded."""
    raise RuntimeError("GeodePy mod-integration calls are compiled into native Geode code.")


def imgui_begin(title: str) -> bool:
    """Begin an ImGui window inside an @geodepy.on_imgui callback."""
    raise RuntimeError("GeodePy ImGui calls are compiled into native C++.")


def imgui_end() -> None:
    """End the current ImGui window."""
    raise RuntimeError("GeodePy ImGui calls are compiled into native C++.")


def imgui_text(text: str) -> None:
    """Draw plain ImGui text."""
    raise RuntimeError("GeodePy ImGui calls are compiled into native C++.")


def imgui_text_wrapped(text: str) -> None:
    """Draw wrapped ImGui text."""
    raise RuntimeError("GeodePy ImGui calls are compiled into native C++.")


def imgui_button(label: str) -> bool:
    """Draw an ImGui button and return whether it was pressed."""
    raise RuntimeError("GeodePy ImGui calls are compiled into native C++.")


def imgui_checkbox(label: str, value: bool) -> bool:
    """Draw a checkbox, updating a local bool when the user changes it."""
    raise RuntimeError("GeodePy ImGui calls are compiled into native C++.")


def imgui_slider_float(label: str, value: float, minimum: float, maximum: float) -> bool:
    """Draw a float slider that updates a local float."""
    raise RuntimeError("GeodePy ImGui calls are compiled into native C++.")


def imgui_slider_int(label: str, value: int, minimum: int, maximum: int) -> bool:
    """Draw an integer slider that updates a local integer."""
    raise RuntimeError("GeodePy ImGui calls are compiled into native C++.")


def imgui_separator() -> None:
    """Draw an ImGui separator."""
    raise RuntimeError("GeodePy ImGui calls are compiled into native C++.")


def imgui_same_line() -> None:
    """Place the next ImGui item on the same line."""
    raise RuntimeError("GeodePy ImGui calls are compiled into native C++.")


def imgui_collapsing_header(label: str) -> bool:
    """Draw a collapsible ImGui section header."""
    raise RuntimeError("GeodePy ImGui calls are compiled into native C++.")


def imgui_set_next_window_size(width: float, height: float) -> None:
    """Set the next ImGui window size in pixels."""
    raise RuntimeError("GeodePy ImGui calls are compiled into native C++.")


def imgui_progress_bar(fraction: float, width: float = -1.0, height: float = 0.0) -> None:
    """Draw an ImGui progress bar."""
    raise RuntimeError("GeodePy ImGui calls are compiled into native C++.")



# ImGui layout and theming helpers. Style names are human-readable strings
# mapped to Dear ImGui enums by the native compiler.
def imgui_push_style_color(name: str, red: float, green: float, blue: float, alpha: float = 1.0) -> None:
    """Push a named ImGui color (for example 'window_bg' or 'button_hovered')."""
    raise RuntimeError("GeodePy ImGui calls are compiled into native C++.")

def imgui_pop_style_color(count: int = 1) -> None:
    """Pop one or more previously pushed ImGui colors."""
    raise RuntimeError("GeodePy ImGui calls are compiled into native C++.")

def imgui_push_style_var(name: str, value: float) -> None:
    """Push a scalar ImGui style variable such as 'window_rounding' or 'frame_padding_x'."""
    raise RuntimeError("GeodePy ImGui calls are compiled into native C++.")

def imgui_pop_style_var(count: int = 1) -> None:
    """Pop one or more previously pushed ImGui style variables."""
    raise RuntimeError("GeodePy ImGui calls are compiled into native C++.")

def imgui_set_next_window_pos(x: float, y: float) -> None:
    """Set the next ImGui window position in screen coordinates."""
    raise RuntimeError("GeodePy ImGui calls are compiled into native C++.")

def imgui_set_next_window_bg_alpha(alpha: float) -> None:
    """Set the background alpha for the next ImGui window."""
    raise RuntimeError("GeodePy ImGui calls are compiled into native C++.")

def imgui_text_colored(text: str, red: float, green: float, blue: float, alpha: float = 1.0) -> None:
    """Draw text using an RGBA color."""
    raise RuntimeError("GeodePy ImGui calls are compiled into native C++.")

def imgui_spacing() -> None:
    """Add vertical spacing between ImGui items."""
    raise RuntimeError("GeodePy ImGui calls are compiled into native C++.")

def imgui_indent(amount: float = 0.0) -> None:
    """Indent following ImGui content."""
    raise RuntimeError("GeodePy ImGui calls are compiled into native C++.")

def imgui_unindent(amount: float = 0.0) -> None:
    """Remove ImGui indentation."""
    raise RuntimeError("GeodePy ImGui calls are compiled into native C++.")

def imgui_bullet_text(text: str) -> None:
    """Draw a bullet point with text."""
    raise RuntimeError("GeodePy ImGui calls are compiled into native C++.")

def imgui_set_cursor_pos(x: float, y: float) -> None:
    """Set the local cursor position in the current ImGui window."""
    raise RuntimeError("GeodePy ImGui calls are compiled into native C++.")

def is_mod_installed(mod_id: str) -> bool:
    """Check whether a Geode mod is installed, whether or not it is loaded."""
    raise RuntimeError("GeodePy mod-integration calls are compiled into native Geode code.")


def get_mod_name(mod_id: str) -> str:
    """Get an installed mod's display name, or an empty string if it is missing."""
    raise RuntimeError("GeodePy mod metadata calls are compiled into native Geode code.")


def get_mod_version(mod_id: str) -> str:
    """Get an installed mod's version string, or an empty string if it is missing."""
    raise RuntimeError("GeodePy mod metadata calls are compiled into native Geode code.")


def get_mod_description(mod_id: str) -> str:
    """Get an installed mod's description, or an empty string if it is missing."""
    raise RuntimeError("GeodePy mod metadata calls are compiled into native Geode code.")


def get_mod_developers(mod_id: str) -> list[str]:
    """Get an installed mod's developer names as a native string list."""
    raise RuntimeError("GeodePy mod metadata calls are compiled into native Geode code.")


def get_game_version() -> str:
    """Get the running Geometry Dash version."""
    raise RuntimeError("GeodePy loader calls are compiled into native Geode code.")


def get_geode_version() -> str:
    """Get the running Geode version."""
    raise RuntimeError("GeodePy loader calls are compiled into native Geode code.")


def get_all_mods_count() -> int:
    """Get the number of installed Geode mods."""
    raise RuntimeError("GeodePy loader calls are compiled into native Geode code.")


def get_launch_flag(name: str) -> bool:
    """Read a Geode launch flag by name."""
    raise RuntimeError("GeodePy loader calls are compiled into native Geode code.")



def get_game_variable(key: str, default: bool = False) -> bool:
    """Read a Geometry Dash boolean game variable with a fallback value."""
    raise RuntimeError("GeodePy GameManager calls are compiled into native Geode code.")


def set_game_variable(key: str, value: bool) -> None:
    """Write a Geometry Dash boolean game variable."""
    raise RuntimeError("GeodePy GameManager calls are compiled into native Geode code.")


def get_int_game_variable(key: str, default: int = 0) -> int:
    """Read a Geometry Dash integer game variable with a fallback value."""
    raise RuntimeError("GeodePy GameManager calls are compiled into native Geode code.")


def set_int_game_variable(key: str, value: int) -> None:
    """Write a Geometry Dash integer game variable."""
    raise RuntimeError("GeodePy GameManager calls are compiled into native Geode code.")


def get_current_percent() -> float:
    """Get the current PlayLayer completion percentage, or 0 outside gameplay."""
    raise RuntimeError("GeodePy gameplay state calls are compiled into native Geode code.")


def get_current_percent_int() -> int:
    """Get the integer PlayLayer completion percentage, or 0 outside gameplay."""
    raise RuntimeError("GeodePy gameplay state calls are compiled into native Geode code.")


def is_gameplay_active() -> bool:
    """Return whether a PlayLayer is active and accepting gameplay."""
    raise RuntimeError("GeodePy gameplay state calls are compiled into native Geode code.")


def is_practice_mode() -> bool:
    """Return whether the current PlayLayer is in practice mode."""
    raise RuntimeError("GeodePy gameplay state calls are compiled into native Geode code.")


def get_player_x(player: int = 1) -> float:
    """Get player 1 or player 2's current X position; returns 0 if unavailable."""
    raise RuntimeError("GeodePy player state calls are compiled into native Geode code.")


def get_player_y(player: int = 1) -> float:
    """Get player 1 or player 2's current Y position; returns 0 if unavailable."""
    raise RuntimeError("GeodePy player state calls are compiled into native Geode code.")


def get_player_speed(player: int = 1) -> float:
    """Get player 1 or player 2's current movement speed; returns 0 if unavailable."""
    raise RuntimeError("GeodePy player state calls are compiled into native Geode code.")


def is_player_dead(player: int = 1) -> bool:
    """Return whether player 1 or player 2 is dead."""
    raise RuntimeError("GeodePy player state calls are compiled into native Geode code.")


def is_player_on_ground(player: int = 1) -> bool:
    """Return whether player 1 or player 2 is grounded."""
    raise RuntimeError("GeodePy player state calls are compiled into native Geode code.")


def is_player_dashing(player: int = 1) -> bool:
    """Return whether player 1 or player 2 is currently dashing."""
    raise RuntimeError("GeodePy player state calls are compiled into native Geode code.")


def is_player_flying(player: int = 1) -> bool:
    """Return whether player 1 or player 2 is currently flying."""
    raise RuntimeError("GeodePy player state calls are compiled into native Geode code.")


def is_player_platformer(player: int = 1) -> bool:
    """Return whether player 1 or player 2 is in platformer mode."""
    raise RuntimeError("GeodePy player state calls are compiled into native Geode code.")



def get_player_icon(icon_type: str) -> int:
    """Get the selected Geometry Dash icon ID for cube, ship, ball, ufo, wave, robot, spider or swing."""
    raise RuntimeError("GeodePy GameManager calls are compiled into native Geode code.")


def set_player_icon(icon_type: str, icon_id: int) -> None:
    """Set the selected Geometry Dash icon ID for a supported icon type."""
    raise RuntimeError("GeodePy GameManager calls are compiled into native Geode code.")


def get_player_color(slot: int = 1) -> int:
    """Get the primary (1) or secondary (2) player color ID."""
    raise RuntimeError("GeodePy GameManager calls are compiled into native Geode code.")


def set_player_color(slot: int, color_id: int) -> None:
    """Set the primary (1) or secondary (2) player color ID."""
    raise RuntimeError("GeodePy GameManager calls are compiled into native Geode code.")


def get_player_glow() -> bool:
    """Return whether the player glow is enabled."""
    raise RuntimeError("GeodePy GameManager calls are compiled into native Geode code.")


def set_player_glow(enabled: bool) -> None:
    """Enable or disable player glow."""
    raise RuntimeError("GeodePy GameManager calls are compiled into native Geode code.")


def get_player_trail() -> int:
    """Get the selected player trail ID."""
    raise RuntimeError("GeodePy GameManager calls are compiled into native Geode code.")


def set_player_trail(trail_id: int) -> None:
    """Set the selected player trail ID."""
    raise RuntimeError("GeodePy GameManager calls are compiled into native Geode code.")


def set_player_ship_trail(trail_id: int) -> None:
    """Set the selected ship trail ID."""
    raise RuntimeError("GeodePy GameManager calls are compiled into native Geode code.")


def get_player_ship_fire() -> int:
    """Get the selected ship fire ID."""
    raise RuntimeError("GeodePy GameManager calls are compiled into native Geode code.")


def get_player_death_effect() -> int:
    """Get the selected death effect ID."""
    raise RuntimeError("GeodePy GameManager calls are compiled into native Geode code.")


def set_player_death_effect(effect_id: int) -> None:
    """Set the selected death effect ID."""
    raise RuntimeError("GeodePy GameManager calls are compiled into native Geode code.")


def get_player_jetpack() -> int:
    """Get the selected jetpack ID."""
    raise RuntimeError("GeodePy GameManager calls are compiled into native Geode code.")


def set_player_jetpack(jetpack_id: int) -> None:
    """Set the selected jetpack ID."""
    raise RuntimeError("GeodePy GameManager calls are compiled into native Geode code.")


def on_keybind(setting_id: str, *, trigger: str = "press", allow_repeat: bool = False):
    """Register a native keybind callback.

    trigger is "press", "release", or "both". By default only the initial
    key-down event is delivered. Set allow_repeat=True to receive OS repeat
    events too. Handlers may take no arguments, or (down, repeat, timestamp).
    """
    def decorate(function: F) -> F:
        setattr(function, "__geodepy_keybind__", {
            "setting_id": setting_id,
            "trigger": trigger,
            "allow_repeat": allow_repeat,
        })
        return function
    return decorate


def page(page_id: str):
    """Declare a lazily-created native Cocos2d page layer."""
    def decorate(function: F) -> F:
        setattr(function, "__geodepy_page__", page_id)
        return function
    return decorate


def open_page(page_id: str) -> None:
    """Open a declared page, creating its native layer on first use."""
    raise RuntimeError("GeodePy page navigation is compiled into native C++.")


def close_page(page_id: str) -> None:
    """Close a declared page layer by its page ID."""
    raise RuntimeError("GeodePy page navigation is compiled into native C++.")


def change_page(node_id: str) -> None:
    """Switch to an existing page/menu node identified by its Cocos2d node ID.

    If the ID belongs to a menu item, it is activated. Otherwise the target
    node is shown and its sibling nodes are hidden.
    """
    raise RuntimeError("GeodePy page navigation is compiled into native Geode code.")


def open_game_menu(target: str) -> None:
    """Open a built-in Geometry Dash menu or activate/show a node by its Cocos2d ID.

    Special targets: "settings" and "video_settings". Any other non-empty
    string is treated as a node ID in the running scene.
    """
    raise RuntimeError("GeodePy game-menu calls are compiled into native Geode code.")


def open_url(url: str) -> None:
    """Open a URL in the system browser using Geode's safe URL utility."""
    raise RuntimeError("GeodePy browser calls are compiled into native Geode code.")

def nine_slice(frame: str, width: float, height: float, inset: float = 16.0):
    """Create a resizable Geode NineSlice node from a sprite-frame name."""
    raise RuntimeError("GeodePy native node factories are compiled into C++.")

def text_input(width: float, placeholder: str = ""):
    """Create a native Geode TextInput node."""
    raise RuntimeError("GeodePy native node factories are compiled into C++.")

def scroll_layer(width: float, height: float):
    """Create a native Geode vertical ScrollLayer."""
    raise RuntimeError("GeodePy native node factories are compiled into C++.")

def loading_spinner(size: float = 32.0):
    """Create a native Geode LoadingSpinner node."""
    raise RuntimeError("GeodePy native node factories are compiled into C++.")


def on_web_response(function: F) -> F:
    """Mark a callback receiving an asynchronous web response body and HTTP status."""
    return _mark("WebResponse", function)

def web_get(url: str, callback: F) -> None:
    """Fetch a URL asynchronously and call a @geodepy.on_web_response handler."""
    raise RuntimeError("GeodePy web requests are compiled into native Geode code.")


def container():
    """Create a plain Cocos2d CCNode container."""
    raise RuntimeError("GeodePy native node factories are compiled into C++.")

def label_node(text: str):
    """Create a native bitmap-font label node."""
    raise RuntimeError("GeodePy native node factories are compiled into C++.")

def sprite_node(frame: str):
    """Create a sprite node from a loaded sprite-frame name."""
    raise RuntimeError("GeodePy native node factories are compiled into C++.")

def web_request(method: str, url: str, body: str, callback: F) -> None:
    """Send an asynchronous HTTP request and dispatch its text response."""
    raise RuntimeError("GeodePy web requests are compiled into native Geode code.")


def on_text_change(function: F) -> F:
    """Mark a native TextInput change callback receiving the current text."""
    return _mark("TextChange", function)


def scene_node(node_id: str):
    """Find a node by ID in the currently running Cocos2d scene."""
    raise RuntimeError("GeodePy scene lookups are compiled into native C++.")


def json_parse(source: str):
    """Parse JSON text into a native matjson::Value; invalid JSON becomes an empty object."""
    raise RuntimeError("GeodePy JSON calls are compiled into native C++.")

def json_get_string(value, key: str, default: str = "") -> str:
    """Read a string property from a parsed JSON object."""
    raise RuntimeError("GeodePy JSON calls are compiled into native C++.")

def json_get_int(value, key: str, default: int = 0) -> int:
    """Read an integer property from a parsed JSON object."""
    raise RuntimeError("GeodePy JSON calls are compiled into native C++.")

def json_get_number(value, key: str, default: float = 0.0) -> float:
    """Read a numeric property from a parsed JSON object."""
    raise RuntimeError("GeodePy JSON calls are compiled into native C++.")

def json_get_bool(value, key: str, default: bool = False) -> bool:
    """Read a boolean property from a parsed JSON object."""
    raise RuntimeError("GeodePy JSON calls are compiled into native C++.")

def json_has(value, key: str) -> bool:
    """Check whether a JSON object contains a property."""
    raise RuntimeError("GeodePy JSON calls are compiled into native C++.")

def json_size(value) -> int:
    """Return the number of entries in a JSON array or object."""
    raise RuntimeError("GeodePy JSON calls are compiled into native C++.")

def json_string_at(value, index: int, default: str = "") -> str:
    """Read a string from a JSON array by zero-based index."""
    raise RuntimeError("GeodePy JSON calls are compiled into native C++.")

def json_dump(value, indentation: int = 2) -> str:
    """Serialize a JSON value to text."""
    raise RuntimeError("GeodePy JSON calls are compiled into native C++.")


def read_file(path: str, default: str = "") -> str:
    """Read a UTF-8 text file from this mod's private save directory."""
    raise RuntimeError("GeodePy file calls are compiled into native C++.")

def write_file(path: str, contents: str) -> bool:
    """Write UTF-8 text to this mod's private save directory."""
    raise RuntimeError("GeodePy file calls are compiled into native C++.")

def clipboard_read() -> str:
    """Read the current system clipboard as UTF-8 text."""
    raise RuntimeError("GeodePy clipboard calls are compiled into native C++.")

def clipboard_write(contents: str) -> bool:
    """Write UTF-8 text to the system clipboard; return whether it succeeded."""
    raise RuntimeError("GeodePy clipboard calls are compiled into native C++.")

def exit_game(save: bool = True) -> None:
    """Exit Geometry Dash, optionally saving game data first."""
    raise RuntimeError("GeodePy game controls are compiled into native C++.")

def restart_game(save: bool = True) -> None:
    """Restart Geometry Dash, optionally saving game data first."""
    raise RuntimeError("GeodePy game controls are compiled into native C++.")


def on_web_progress(function: F) -> F:
    """Mark a callback receiving download and upload progress percentages (-1 when unknown)."""
    return _mark("WebProgress", function)

def web_request_ex(request_id: str, method: str, url: str, body: str,
                   headers: dict[str, str], params: dict[str, str], timeout: float,
                   callback: F, progress_callback: F | None = None) -> None:
    """Send a configured asynchronous request; request_id can later be cancelled."""
    raise RuntimeError("GeodePy web requests are compiled into native Geode code.")

def cancel_web_request(request_id: str) -> None:
    """Cancel a pending configured web request by its request ID."""
    raise RuntimeError("GeodePy web requests are compiled into native Geode code.")


def on_confirm(function: F) -> F:
    """Mark a callback receiving the confirmation choice from a native popup."""
    return _mark("Confirm", function)

def confirm(title: str, message: str, callback: F, confirm_text: str = "Confirm", cancel_text: str = "Cancel") -> None:
    """Show a native two-button confirmation popup."""
    raise RuntimeError("GeodePy popup calls are compiled into native Geode code.")

def on_file_picked(function: F) -> F:
    """Mark a callback receiving a selected path and whether selection succeeded."""
    return _mark("FilePicked", function)

def pick_file(callback: F, mode: str = "open") -> None:
    """Open the native file picker in open, save, or folder mode."""
    raise RuntimeError("GeodePy file picker calls are compiled into native Geode code.")


def on_keyboard(function: F) -> F:
    """Mark a global keyboard callback receiving key code, action and modifier bits."""
    return _mark("KeyboardInput", function)

def on_text_focus(function: F) -> F:
    """Mark a TextInput focus callback receiving True when focused."""
    return _mark("TextFocus", function)


def json_object():
    """Create a mutable native JSON object."""
    raise RuntimeError("GeodePy JSON calls are compiled into native C++.")

def json_array():
    """Create a mutable native JSON array."""
    raise RuntimeError("GeodePy JSON calls are compiled into native C++.")

def json_get_value(value, key: str):
    """Read a nested JSON value by object key."""
    raise RuntimeError("GeodePy JSON calls are compiled into native C++.")

def json_value_at(value, index: int):
    """Read a nested JSON value by array index; returns null when out of range."""
    raise RuntimeError("GeodePy JSON calls are compiled into native C++.")

def json_set(value, key: str, item) -> None:
    """Set a nested JSON object property to another JSON value."""
    raise RuntimeError("GeodePy JSON calls are compiled into native C++.")

def json_set_string(value, key: str, item: str) -> None:
    raise RuntimeError("GeodePy JSON calls are compiled into native C++.")

def json_set_int(value, key: str, item: int) -> None:
    raise RuntimeError("GeodePy JSON calls are compiled into native C++.")

def json_set_number(value, key: str, item: float) -> None:
    raise RuntimeError("GeodePy JSON calls are compiled into native C++.")

def json_set_bool(value, key: str, item: bool) -> None:
    raise RuntimeError("GeodePy JSON calls are compiled into native C++.")

def json_push(value, item) -> None:
    """Append a JSON value to a native JSON array."""
    raise RuntimeError("GeodePy JSON calls are compiled into native C++.")

def preload_sound(sound: str) -> None:
    """Preload a Geometry Dash sound effect by resource path."""
    raise RuntimeError("GeodePy audio calls are compiled into native C++.")

def preload_music(path: str, no_release: bool = False, music_id: int = 0) -> None:
    """Preload a music resource into the native audio engine."""
    raise RuntimeError("GeodePy audio calls are compiled into native C++.")

def play_music(path: str, loop: bool = True, fade_in: float = 0.0, channel: int = 0) -> None:
    """Play a music resource on an FMOD channel."""
    raise RuntimeError("GeodePy audio calls are compiled into native C++.")

def stop_music(channel: int = 0) -> None:
    """Stop music on the selected FMOD channel."""
    raise RuntimeError("GeodePy audio calls are compiled into native C++.")

def set_music_volume(volume: float) -> None:
    raise RuntimeError("GeodePy audio calls are compiled into native C++.")

def set_sound_volume(volume: float) -> None:
    raise RuntimeError("GeodePy audio calls are compiled into native C++.")

def load_sprite_sheet(plist: str) -> None:
    """Load a Cocos2d sprite-frame plist and its associated texture."""
    raise RuntimeError("GeodePy resource calls are compiled into native C++.")

def sprite_file(path: str):
    """Create a sprite from a PNG in resources/; pass 'icon.png' or 'resources/icon.png'."""
    raise RuntimeError("GeodePy resource calls are compiled into native C++.")


def on_game_event(event_type: str):
    """Register a callback for a Geode GameEvent type such as ModsLoaded or Exiting."""
    def decorate(function: F) -> F:
        setattr(function, "__geodepy_game_event__", event_type)
        return function
    return decorate

def on_scene_change(function: F) -> F:
    """Register a callback before the running scene is switched."""
    return _mark("SceneChange", function)


def markdown_popup(title: str, markdown: str, callback: F,
                   confirm_text: str = "OK", cancel_text: str = "Cancel") -> None:
    """Show a Geode Markdown popup with a native confirmation callback."""
    raise RuntimeError("GeodePy popup calls are compiled into native Geode code.")


# Native components for searchable, scrollable index-style interfaces.
def panel(texture: str, width: float, height: float, inset: float = 16.0):
    """Create a resizable NineSlice panel using a sprite-frame texture."""
    raise RuntimeError("GeodePy native UI factories are compiled into C++.")

def search_field(width: float, placeholder: str = "Search"):
    """Create a native Geode TextInput intended for filtering a list."""
    raise RuntimeError("GeodePy native UI factories are compiled into C++.")

def list_view(width: float, height: float):
    """Create a native ScrollLayer suitable for a vertically arranged result list."""
    raise RuntimeError("GeodePy native UI factories are compiled into C++.")


def native_list_view(items: list, item_height: float = 40.0,
                     width: float = 358.0, height: float = 220.0):
    """Create Geode's virtualized geode::ListView from a list of native CCNode items."""
    raise RuntimeError("GeodePy native ListView creation is compiled into C++.")

# Additional Dear ImGui layout, data-entry and navigation widgets.
def imgui_begin_child(id: str, width: float = 0.0, height: float = 0.0, border: bool = False) -> bool:
    """Begin a scrollable ImGui child region."""
    raise RuntimeError("GeodePy ImGui calls are compiled into native C++.")

def imgui_end_child() -> None:
    """End the current ImGui child region."""
    raise RuntimeError("GeodePy ImGui calls are compiled into native C++.")

def imgui_input_text(label: str, value: str) -> bool:
    """Edit an existing local string using an ImGui text input (512-byte limit)."""
    raise RuntimeError("GeodePy ImGui calls are compiled into native C++.")

def imgui_combo(label: str, selected_index: int, items: list[str]) -> bool:
    """Show a combo from a local string list and update the selected integer index."""
    raise RuntimeError("GeodePy ImGui calls are compiled into native C++.")

def imgui_begin_tab_bar(id: str) -> bool:
    """Begin an ImGui tab bar."""
    raise RuntimeError("GeodePy ImGui calls are compiled into native C++.")

def imgui_begin_tab_item(label: str) -> bool:
    """Begin an ImGui tab item; call imgui_end_tab_item only when it returns True."""
    raise RuntimeError("GeodePy ImGui calls are compiled into native C++.")

def imgui_end_tab_item() -> None:
    raise RuntimeError("GeodePy ImGui calls are compiled into native C++.")

def imgui_end_tab_bar() -> None:
    raise RuntimeError("GeodePy ImGui calls are compiled into native C++.")

def imgui_set_tooltip(text: str) -> None:
    """Show a tooltip for the last ImGui item."""
    raise RuntimeError("GeodePy ImGui calls are compiled into native C++.")

def imgui_set_next_item_width(width: float) -> None:
    raise RuntimeError("GeodePy ImGui calls are compiled into native C++.")

def imgui_begin_table(id: str, columns: int) -> bool:
    """Begin a basic ImGui table."""
    raise RuntimeError("GeodePy ImGui calls are compiled into native C++.")

def imgui_table_next_row() -> None:
    raise RuntimeError("GeodePy ImGui calls are compiled into native C++.")

def imgui_table_next_column() -> None:
    raise RuntimeError("GeodePy ImGui calls are compiled into native C++.")

def imgui_end_table() -> None:
    raise RuntimeError("GeodePy ImGui calls are compiled into native C++.")

def imgui_text_disabled(text: str) -> None:
    raise RuntimeError("GeodePy ImGui calls are compiled into native C++.")

def imgui_dummy(width: float, height: float) -> None:
    raise RuntimeError("GeodePy ImGui calls are compiled into native C++.")


def imgui_push_style_var_vec2(name: str, x: float, y: float) -> None:
    """Push a named two-dimensional ImGui style variable such as window_padding or item_spacing."""
    raise RuntimeError("GeodePy ImGui calls are compiled into native C++.")


def on_select(function: F) -> F:
    """Mark a native SelectList selection callback receiving (value, index)."""
    return _mark("Select", function)

def selector(width: float, items: list[str], on_change: Callable | str):
    """Create a native Geode SelectList from strings and call a decorated on_select handler."""
    raise RuntimeError("GeodePy native UI factories are compiled into C++.")


# More ImGui controls for polished, data-driven interfaces.
def imgui_input_text_hint(label: str, hint: str, value: str) -> bool:
    """Edit a local string with a placeholder hint."""
    raise RuntimeError("GeodePy ImGui calls are compiled into native C++.")

def imgui_selectable(label: str, selected: bool = False) -> bool:
    """Draw a selectable row; returns True when clicked."""
    raise RuntimeError("GeodePy ImGui calls are compiled into native C++.")

def imgui_radio_button(label: str, selected_index: int, value: int) -> bool:
    """Draw a radio option and update the local selected index when clicked."""
    raise RuntimeError("GeodePy ImGui calls are compiled into native C++.")

def imgui_color_edit3(label: str, red: float, green: float, blue: float) -> bool:
    """Edit three existing local float variables as an RGB color."""
    raise RuntimeError("GeodePy ImGui calls are compiled into native C++.")

def imgui_set_next_window_size_constraints(min_width: float, min_height: float, max_width: float, max_height: float) -> None:
    """Set minimum and maximum dimensions for the next ImGui window."""
    raise RuntimeError("GeodePy ImGui calls are compiled into native C++.")

def imgui_begin_disabled(disabled: bool = True) -> None:
    """Begin a disabled ImGui region; pair with imgui_end_disabled."""
    raise RuntimeError("GeodePy ImGui calls are compiled into native C++.")

def imgui_end_disabled() -> None:
    """End a disabled ImGui region."""
    raise RuntimeError("GeodePy ImGui calls are compiled into native C++.")

def imgui_push_id(value: str) -> None:
    """Push a string ID scope to prevent repeated widget-label collisions."""
    raise RuntimeError("GeodePy ImGui calls are compiled into native C++.")

def imgui_pop_id() -> None:
    """Pop the most recent ImGui ID scope."""
    raise RuntimeError("GeodePy ImGui calls are compiled into native C++.")



def on_web_request(function: F) -> F:
    """Register a URL transformation callback for outgoing Geode web requests.

    The callback receives the current URL and must return the URL to use.
    Use get_saved/set_saved for persistent routing preferences.
    """
    return _mark("WebRequestIntercept", function)

 
def on_slider_change(function: F) -> F:
    """Mark a callback receiving the current float value of a native Geode slider."""
    return _mark("SliderChange", function)


def slider_node(minimum: float, maximum: float, value: float, callback: F, alt: bool = False):
    """Create a native Geode SliderNode and bind its drag callback."""
    raise RuntimeError("GeodePy slider creation is compiled into native Geode code.")
