# Python modules and generated native output

GeodePy projects keep `main.py` as the entrypoint. Larger mods can split code into ordinary Python files under `src/` and import the functions they need. These modules are compiled into native C++ as part of the same mod; Python is not embedded in the finished `.geode` file.

## Project layout

~~~text
MyMod/
├── main.py                 # Required Python entrypoint
├── mod.json
├── CMakeLists.txt
├── src/                    # Optional Python modules
│   ├── ui/
│   │   ├── menu.py
│   │   └── settings.py
│   ├── systems/
│   │   ├── networking.py
│   │   └── storage.py
│   └── utils.py
├── compiled/               # Generated C++ (do not edit)
│   ├── main.cpp
│   └── geodepy_node_ids.hpp
├── resources/
└── build/                  # Native CMake/Geode output
~~~

`src/` is optional. A small mod can keep everything in `main.py`. Create subfolders and Python files as the project grows.

## Importing a helper module

For now, use explicit imports in this form:

~~~python
# main.py
import geodepy
from src.systems.storage import save_score

@geodepy.on_load
def on_load():
    save_score(120)
~~~

~~~python
# src/systems/storage.py
def save_score(score: int) -> None:
    geodepy.write_file("score.txt", str(score))
~~~

GeodePy follows these imports recursively, compiles imported functions into native C++, and links calls between them. `src` folders work as namespace directories; `__init__.py` files are not required. Modules may import `geodepy` and other modules under `src/`.

## Helper function rules

Plain helper functions are supported when their positional parameters have explicit annotations. Supported types are `str`, `int`, `float`, `double` and `bool`; return annotations use the same types or `None`. For example:

~~~python
def calculate_score(base: int, multiplier: float) -> float:
    return base * multiplier
~~~

Use top-level GeodePy decorators such as `@geodepy.on_menu`, `@geodepy.on_click` and `@geodepy.on_load` for lifecycle and UI handlers. Module-level executable statements and arbitrary third-party Python imports are not supported by the native compiler.

## Generated output and build

`geodepy compile .` writes generated C++ and headers to `compiled/`. The directory is generated output: do not edit it directly, and feel free to delete it before compiling again.

GeodePy adds a managed CMake block that discovers `compiled/**/*.cpp` and adds the files to the native Geode target. Existing CMake/Geode SDK configuration is retained. The project's regular `src/*.cpp` glob remains available for optional hand-written native extensions, but normal GeodePy authoring does not require C++.

~~~powershell
geodepy compile .
geodepy build .
~~~

`geodepy build .` compiles Python first, then runs the normal native Geode build. After a successful build, GeodePy copies the newest `.geode` package found under `build/` into the project root. The original build artifact remains in `build/`.

## Current limitations

Imports currently use `from src.package.module import function`. Module aliases, `import src.module`, wildcard imports, arbitrary external Python packages, Python classes, async functions and module-level runtime statements are not supported. Imported helpers are compiled into the generated native translation unit at this stage; splitting each Python module into a separate generated `.cpp` file is a future optimisation. All generated files still live under `compiled/`.

---

| [Prev Page](03-diagnostics.md) | 7.4 - Multi-file Projects | [Next Page](../08-sdk-and-compiler/index.md) |
|:---|:---:|---:|
