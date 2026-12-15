# 1. Getting started

## 1.1 Prerequisites

- Python 3.10 or newer.
- Official Geode CLI and a compatible Geode SDK.
- A supported C++ compiler, CMake and build generator.
- Geometry Dash and Geode installed for test/run workflows.

On Windows, use PowerShell. GeodePy forwards SDK management to Geode CLI rather than implementing a second SDK installer.

## 1.2 Install from source

From a checkout of this repository:

~~~powershell
py -m pip install -e .
py -m pip install -e ".[dev]"
pytest
~~~

The package is pre-alpha; editable installation is the clearest way to test current repository changes.

## 1.3 Inspect the toolchain

~~~powershell
geodepy doctor
geode --version
geode sdk list
~~~

The Geode CLI is the authority for installed SDK state.

## 1.4 Create a project

~~~powershell
geodepy new\n\n# Or use the non-interactive command:\ngeodepy init MyFirstMod --id username.my_first_mod --name "My First Mod" --developer "Username" --template structured
cd MyFirstMod
~~~

The interactive creator offers empty, structured and button-example templates. The initializer creates the native Geode project files and preserves an existing native src/main.cpp.

## 1.5 First mod

~~~python
import geodepy

geodepy.name = "My First Mod"
geodepy.id = "username.my_first_mod"
geodepy.desc = "A native mod authored in Python."
geodepy.version = "v1.0.0"
geodepy.developer = "Username"

@geodepy.on_load
def on_load():
    geodepy.log("My First Mod loaded!")
~~~

Exactly one on_load handler is currently required.

## 1.6 Compile, build and test

~~~powershell
geodepy compile .
geodepy build .
geodepy test .
geodepy run .
~~~

Compile generates src/main.cpp and updates mod.json. Build invokes the official Geode native build. Test builds and launches the game through Geode CLI. Run launches the project.

## 1.7 Project layout

~~~text
MyFirstMod/
  main.py
  mod.json
  CMakeLists.txt
  resources/
  src/
    main.cpp
    geodepy_node_ids.hpp
  .geodepy/
    dependencies/
  .geodepy-map.json
~~~

Edit main.py rather than generated C++ unless intentionally maintaining a native-only section. Generated output is overwritten on the next compile.
