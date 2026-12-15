# GeodePy

**A Python-first library for authoring native Geometry Dash Geode mods.**

GeodePy is a Python package and compiler framework. You author a mod in Python; GeodePy lowers supported declarations into ordinary C++ and updates the normal Geode project files. The finished mod is native: players do not need Python installed.

> Early development: the current compiler is a deliberately limited DSL compiler, not a general Python-to-C++ translator.

## Authoring a mod

```python
import geodepy

geodepy.name = "Mod Name"
geodepy.id = "username.mod_name"
geodepy.desc = "Example Desc"
geodepy.version = "v1.0.0"
geodepy.developer = "Username"
geodepy.geode = "6.0.0"
geodepy.gd = {"win": "2.2091", "android": "2.2091"}

deps = geodepy.Deps(
    loaddep="geode.node_ids",
    optional="someone.cool-api",
)

@geodepy.on_load
def on_load():
    geodepy.log("Hello from my native Geode mod!")
    geodepy.cpp("auto count = this->getChildrenCount();")
```

Module-level metadata fields map to mod.json. Dictionary and list literals are supported for structured metadata.

## Dependencies

Use geodepy.Deps to declare external Geode mods:

- loaddep adds required dependencies.
- optional adds optional dependencies.
- Values can be a single ID or a list of IDs.
- geode.node_ids is a built-in alias for the real mod ID geode.node-ids.
- geodepy.DependencySpec("some.mod", ">=v1.2.0") allows a version constraint.

geodepy.cpp("...") inserts literal C++ inside the generated hook body. This is the native escape hatch for SDK or dependency calls not yet supported by Python lowering. The C++ must be valid and is passed through as authored.

GeodePy writes declarations into Geode's dependency map. Geode CLI resolves dependencies and provides their headers/libraries to the native build. Python imports do not download mods at import time.

## Built-in Geode ecosystem tools

Importing geodepy exposes its authoring helpers, curated API catalog, NodeIDs integration, SDK scanners, and Geode Index client.

```python
import geodepy

mod = geodepy.IndexClient().get_mod("geode.node-ids")
print(mod.name, mod.version)
```

The Index client currently supports lookup by exact mod ID. It does not invent search endpoints or infer undocumented C++ APIs.

## Development commands

Install GeodePy in editable mode:

```powershell
python -m pip install -e ".[dev]"
```

Useful commands:

```powershell
geodepy doctor
geodepy init C:/Mods/MyMod --id username.my-mod --name MyMod --developer Username
geodepy apis
geodepy deps
geodepy index-mod geode.node-ids
geodepy scan-sdk C:\GeodeSDK
geodepy scan-header C:\GeodeSDK\loader\include\Geode\Geode.hpp
geodepy compile C:\Path\To\GeodeMod
geodepy build C:\Path\To\GeodeMod
geodepy run C:\Path\To\GeodeMod
```

init creates a native Geode CLI project and Python entrypoint. scan-sdk is a best-effort regex discovery index. scan-header invokes Clang's C++ AST parser and may need extra include/define arguments for complex SDK headers. build compiles Python source and invokes the official geode build command. test builds and then launches Geometry Dash with geode run. run launches Geometry Dash without rebuilding.

The target for compile and build must currently be a normal Geode CLI project with mod.json and CMakeLists.txt.

## Compiler boundary

GeodePy currently supports metadata declarations, required and optional dependency declarations, one @geodepy.on_load handler, and literal-string logging. Unsupported Python is reported with its source filename and line rather than silently producing incorrect C++.

The long-term architecture is broader: SDK-aware bindings, native hook/event lowering, dependency API imports, source maps, diagnostics, and a complete native build/test workflow. Arbitrary Python features require explicit compiler support or a native C++ escape hatch.

## Geode references

- Geode SDK: https://github.com/geode-sdk/geode
- Geode documentation: https://docs.geode-sdk.org/
- Geode Mod Index API: https://api.geode-sdk.org/
- NodeIDs: https://github.com/geode-sdk/NodeIDs
