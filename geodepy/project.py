"""Create standard Geode projects with selectable GeodePy starter templates."""
from __future__ import annotations
import json
import re
from pathlib import Path

TEMPLATES = {
    "empty": "Empty project",
    "structured": "Structured mod foundation",
    "button": "Quote button example",
    "qol": "Quality-of-life toolkit",
    "integration": "Optional mod integration",
    "gameplay": "Gameplay hook starter",
    "imgui": "ImGui overlay",
    "pages": "Lazy pages and keybinds",
}

def _cpp_project_name(mod_id: str) -> str:
    value = re.sub(r"[^A-Za-z0-9_]", "_", mod_id)
    if not value or value[0].isdigit():
        value = "GeodeMod_" + value
    return value

def _entrypoint(template: str, *, mod_id: str, name: str, developer: str,
                description: str, version: str, geode_version: str, gd_version: str) -> str:
    metadata = f'''import geodepy

geodepy.name = {name!r}
geodepy.id = {mod_id!r}
geodepy.desc = {description!r}
geodepy.version = {version!r}
geodepy.developer = {developer!r}
geodepy.geode = {geode_version!r}
geodepy.gd = {{
    "win": {gd_version!r},
    "mac": {gd_version!r},
    "android": {gd_version!r},
    "ios": {gd_version!r},
}}
'''
    if template == "empty":
        return "import geodepy\n"
    if template == "structured":
        return metadata + '''
@geodepy.on_load
def on_load():
    pass


@geodepy.on_menu
def menu():
    pass


@geodepy.on_click
def on_button():
    pass
'''
    if template == "button":
        return metadata + """
@geodepy.on_menu
def main_menu():
    # Adds the Quote button to the main menu's existing bottom button row.
    geodepy.info_button(
        text="Quote",
        id="quotes-main-menu-button",
        parent="bottom-menu",
        on_click=show_quote,
    )


@geodepy.on_menu
def pause_menu():
    # Adds the same Quote button to PauseLayer's existing right-side button menu.
    geodepy.info_button(
        text="Quote",
        id="quotes-pause-menu-button",
        parent="custom",
        parent_id="right-button-menu",
        page_layer_id="mainlayer",
        page_layer_class="PauseLayer",
        on_click=show_quote,
    )


@geodepy.on_click
def show_quote():
    quote_index = geodepy.random_int(0, 9)
    quote = "Keep building cool mods!"

    if quote_index == 1:
        quote = "Geometry Dash never gets easier."
    elif quote_index == 2:
        quote = "One more attempt."
    elif quote_index == 3:
        quote = "Practice makes progress."
    elif quote_index == 4:
        quote = "You found the secret quote button!"
    elif quote_index == 5:
        quote = "Stay determined."
    elif quote_index == 6:
        quote = "Don't let the spikes win."
    elif quote_index == 7:
        quote = "Another day, another level."
    elif quote_index == 8:
        quote = "GeodePy makes modding easier."
    elif quote_index == 9:
        quote = "Never give up!"

    geodepy.alert("Random Quote", quote, "Nice!")


@geodepy.on_load
def on_load():
    geodepy.log("Quote mod loaded successfully!")
"""

    if template == "qol":
        return metadata + """\ngeodepy.settings = [
    {"id": "enabled", "type": "bool", "name": "Enable feature", "default": True},
    {"id": "strength", "type": "float", "name": "Feature strength", "default": 1.0},
]

@geodepy.on_menu
def menu():
    geodepy.label("QoL Toolkit", position=(0, 90), id="qol-title")
    geodepy.toggle("Enable feature", on_click=toggle_feature,
                   position=(0, 35), id="qol-enabled", default=True)
    geodepy.button("Show status", on_click=show_status, position=(0, -25))

@geodepy.on_click
def toggle_feature():
    enabled = geodepy.is_toggled("qol-enabled")
    geodepy.set_setting("enabled", enabled)
    geodepy.set_text("qol-title", "Feature enabled" if enabled else "Feature disabled")

@geodepy.on_click
def show_status():
    enabled = geodepy.get_setting("enabled", True)
    strength = geodepy.get_setting("strength", 1.0)
    geodepy.alert("Feature status", f"Enabled: {enabled}; strength: {strength}")

@geodepy.on_load
def on_load():
    loads = geodepy.get_saved("launch-count", 0)
    geodepy.set_saved("launch-count", loads + 1)
    geodepy.log(f"QoL Toolkit loaded {loads + 1} times")
"""
    if template == "integration":
        return metadata + """\ndeps = geodepy.Deps(
    optional=["geode.node-ids", "geode.custom-keybinds"],
)

@geodepy.on_menu
def menu():
    geodepy.button("Check integrations", on_click=check_integrations,
                   position=(0, 0), id="integration-check")

@geodepy.on_click
def check_integrations():
    if geodepy.is_mod_loaded("geode.node-ids"):
        geodepy.log("NodeIDs is loaded")
    else:
        geodepy.log("NodeIDs is not loaded")

    if geodepy.is_mod_loaded("geode.custom-keybinds"):
        geodepy.alert("Integration", "Custom Keybinds is loaded.")
    else:
        geodepy.alert("Integration", "Custom Keybinds is not currently loaded.")

@geodepy.on_load
def on_load():
    geodepy.log("Optional integration example loaded")
"""
    if template == "gameplay":
        return metadata + """\n@geodepy.on_load
def on_load():
    geodepy.log("Gameplay starter loaded")
    geodepy.set_saved("session-count", geodepy.get_saved("session-count", 0) + 1)

@geodepy.on_update
def update(dt):
    if dt > 0.05:
        geodepy.warn(f"Long frame: {dt} seconds")

@geodepy.hook("PlayLayer", "resetLevel")
def after_reset():
    geodepy.log("Level reset")
"""
    if template == "pages":
        return metadata + """\ngeodepy.settings = [
    {"id": "open-tools", "type": "keybind", "name": "Open tools page",
     "default": "Ctrl+Shift+P", "category": "universal"},
]

@geodepy.on_menu
def menu():
    geodepy.button("Open tools", on_click=open_tools)

@geodepy.page("tools")
def tools_page():
    geodepy.label("Tools page", position=(0, 60))
    geodepy.button("Close", on_click=close_tools, position=(0, -60))

@geodepy.on_click
def open_tools():
    geodepy.open_page("tools")

@geodepy.on_click
def close_tools():
    geodepy.close_page("tools")

@geodepy.on_keybind("open-tools")
def keybind_open_tools():
    geodepy.open_page("tools")

@geodepy.on_load
def on_load():
    geodepy.log("Lazy pages and keybinds ready")
"""
    if template == "imgui":
        return metadata + """\ngeodepy.settings = [
    {"id": "overlay-enabled", "type": "bool", "name": "Overlay enabled", "default": True},
]

@geodepy.on_imgui
def draw_overlay():
    geodepy.imgui_set_next_window_size(420, 240)
    if geodepy.imgui_begin("My GeodePy overlay"):
        geodepy.imgui_text("This window is rendered by Dear ImGui.")
        geodepy.imgui_separator()
        if geodepy.imgui_button("Show alert"):
            geodepy.alert("ImGui", "Your ImGui button works.")
        enabled = geodepy.get_setting("overlay-enabled", True)
        if geodepy.imgui_checkbox("Enable overlay feature", enabled):
            geodepy.set_setting("overlay-enabled", enabled)
        geodepy.imgui_text_wrapped("Use ImGui for dynamic panels, debug tools, and mod menus.")
    geodepy.imgui_end()

@geodepy.on_load
def on_load():
    geodepy.log("ImGui overlay initialised")
"""

    raise ValueError(f"Unknown project template: {template}")

def init_project(path: str | Path, *, mod_id: str, name: str, developer: str,
                 version: str = "v1.0.0",
                 description: str = "A Geometry Dash Geode mod authored with GeodePy.",
                 geode_version: str = "6.1.0", gd_version: str = "2.2091",
                 template: str = "structured") -> Path:
    """Create a native Geode project using an empty, structured or example template."""
    if template not in TEMPLATES:
        raise ValueError(f"Unknown template {template!r}. Choose from: {', '.join(TEMPLATES)}")
    if not mod_id.strip() or not name.strip() or not developer.strip():
        raise ValueError("mod_id, name, and developer are required.")
    if not re.fullmatch(r"[A-Za-z0-9_.-]+", mod_id):
        raise ValueError("mod_id contains unsupported characters.")
    if not re.fullmatch(r"v?\d+\.\d+\.\d+", version):
        raise ValueError("version must be a semantic version such as v1.0.0.")
    if not geode_version.strip() or not gd_version.strip():
        raise ValueError("Geode and Geometry Dash versions cannot be empty.")
    root = Path(path).expanduser().resolve()
    root.mkdir(parents=True, exist_ok=True)
    cpp_name = _cpp_project_name(mod_id)
    cmake = f"""cmake_minimum_required(VERSION 3.21)
set(CMAKE_CXX_STANDARD 23)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_CXX_VISIBILITY_PRESET hidden)

project({cpp_name} VERSION {version.lstrip("v")})

file(GLOB_RECURSE SOURCES CONFIGURE_DEPENDS src/*.cpp compiled/*.cpp)
add_library(${{PROJECT_NAME}} SHARED ${{SOURCES}})

if (NOT DEFINED ENV{{GEODE_SDK}})
    message(FATAL_ERROR "Unable to find Geode SDK! Define GEODE_SDK to point to your Geode SDK.")
endif()

add_subdirectory($ENV{{GEODE_SDK}} ${{CMAKE_CURRENT_BINARY_DIR}}/geode)
setup_geode_mod(${{PROJECT_NAME}})
"""
    files: dict[str, str] = {
        "mod.json": json.dumps({
            "geode": geode_version,
            "gd": {"win": gd_version, "mac": gd_version, "android": gd_version, "ios": gd_version},
            "id": mod_id, "name": name, "version": version, "developer": developer,
            "description": description, "dependencies": {},
        }, indent=4) + "\n",
        "CMakeLists.txt": cmake,
        "main.py": _entrypoint(template, mod_id=mod_id, name=name, developer=developer,
            description=description, version=version, geode_version=geode_version, gd_version=gd_version),
        ".gitignore": "build/\nbuild-*/\ncompiled/\n.geodepy/\n.geodepy-map.json\n__pycache__/\n*.py[cod]\n",
        "about.md": f"# {name}\n\n{description}\n\nAuthored with GeodePy.\n",
        "README.md": f"# {name}\n\n{description}\n\nBuild with: geodepy build .\n",
    }
    existing = [filename for filename in [*files, "src/main.cpp"] if (root / filename).exists()]
    if existing:
        raise FileExistsError("Refusing to overwrite existing project files: " + ", ".join(existing))
    for relative, file_content in files.items():
        target = root / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(file_content, encoding="utf-8")
    (root / "src").mkdir(exist_ok=True)
    (root / "resources").mkdir(exist_ok=True)
    return root
