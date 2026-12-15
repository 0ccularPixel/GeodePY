"""Create standard Geode projects with selectable GeodePy starter templates."""
from __future__ import annotations
import json
import re
from pathlib import Path

TEMPLATES = {"empty": "Empty project", "structured": "Structured project", "button": "Random-message button example"}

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
        return metadata + '''
# Five messages are selected natively at random when the menu button is clicked.
@geodepy.on_menu
def menu():
    geodepy.button(
        "Random Message",
        on_click=show_random_message,
        position=(0, -110),
        id="random-message-button",
    )


@geodepy.on_click
def show_random_message():
    message = geodepy.random_int(1, 5)
    if message == 1:
        geodepy.alert("GeodePy", "Hello from your new mod!")
    elif message == 2:
        geodepy.alert("GeodePy", "You found the random message button.")
    elif message == 3:
        geodepy.alert("GeodePy", "Five messages. One button. Random chaos.")
    elif message == 4:
        geodepy.alert("GeodePy", "Keep building cool Geode mods.")
    else:
        geodepy.alert("GeodePy", "This message was picked at random!")


@geodepy.on_load
def on_load():
    geodepy.log("Random message example loaded.")
'''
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

file(GLOB_RECURSE SOURCES CONFIGURE_DEPENDS src/*.cpp)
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
        ".gitignore": "build/\nbuild-*/\n.geodepy/\n.geodepy-map.json\n__pycache__/\n*.py[cod]\n",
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
