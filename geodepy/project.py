"""Create and configure standard Geode projects for GeodePy authoring."""
from __future__ import annotations
import json
import re
from pathlib import Path


def _cpp_project_name(mod_id: str) -> str:
    value = re.sub(r"[^A-Za-z0-9_]", "_", mod_id)
    if not value or value[0].isdigit():
        value = "GeodeMod_" + value
    return value


def init_project(path: str | Path, *, mod_id: str, name: str, developer: str,
                 version: str = "v1.0.0",
                 description: str = "A Geometry Dash Geode mod authored with GeodePy.",
                 geode_version: str = "6.1.0", gd_version: str = "2.2091") -> Path:
    """Create a native Geode CLI project with a Python authoring entrypoint."""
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
    files: dict[str, str] = {
        "mod.json": json.dumps({
            "geode": geode_version,
            "gd": {"win": gd_version, "mac": gd_version, "android": gd_version, "ios": gd_version},
            "id": mod_id, "name": name, "version": version, "developer": developer,
            "description": description, "dependencies": {},
        }, indent=4) + "\n",
        "CMakeLists.txt": f"""cmake_minimum_required(VERSION 3.21)
set(CMAKE_CXX_STANDARD 23)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_CXX_VISIBILITY_PRESET hidden)

project({_cpp_project_name(mod_id)} VERSION {version.lstrip("v")})

file(GLOB_RECURSE SOURCES CONFIGURE_DEPENDS src/*.cpp)
add_library(${{PROJECT_NAME}} SHARED ${{SOURCES}})

if (NOT DEFINED ENV{{GEODE_SDK}})
    message(FATAL_ERROR "Unable to find Geode SDK! Define GEODE_SDK to point to your Geode SDK.")
endif()

add_subdirectory($ENV{{GEODE_SDK}} ${{CMAKE_CURRENT_BINARY_DIR}}/geode)
setup_geode_mod(${{PROJECT_NAME}})
""",
        "main.py": f"""import geodepy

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

# Add any Geode Index dependencies by their actual mod ID:
# deps = geodepy.Deps(geodepy.dependency.load("author.mod-id"))

@geodepy.on_menu
def menu():
    geodepy.label("Hello, GeodePy!", position=(0, 90), id="geodepy-greeting")
    geodepy.button("Open Popup", on_click=on_button, position=(0, 0), id="geodepy-example-button")
    geodepy.toggle("Enable example", on_click=on_toggle, position=(0, -55),
                   id="geodepy-enabled", default=True)

@geodepy.on_click
def on_button():
    geodepy.set_text("geodepy-greeting", "Button clicked!")
    geodepy.alert("Hello!", "Your first native GeodePy button works.")

@geodepy.on_click
def on_toggle():
    if geodepy.is_toggled("geodepy-enabled"):
        geodepy.set_text("geodepy-greeting", "Feature enabled")
    else:
        geodepy.set_text("geodepy-greeting", "Feature disabled")

@geodepy.on_load
def on_load():
    geodepy.log("Hello from my GeodePy mod!")
""",
        ".gitignore": "build/\nbuild-*/\n.geodepy/\n.geodepy-map.json\n__pycache__/\n*.py[cod]\n",
        "about.md": f"# {name}\n\n{description}\n\nAuthored with GeodePy.\n",
    }
    existing = [filename for filename in [*files, "src/main.cpp"] if (root / filename).exists()]
    if existing:
        raise FileExistsError("Refusing to overwrite existing project files: " + ", ".join(existing))
    for relative, text in files.items():
        target = root / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8")
    (root / "src").mkdir(exist_ok=True)
    return root
