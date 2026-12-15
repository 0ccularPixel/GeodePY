# GeodePy

**A Python-first library for authoring native Geometry Dash Geode mods.**

GeodePy is imported into a normal Python project. Its compiler reads supported Python declarations, generates C++ and keeps the finished mod native. Players do not need Python installed.

> Early development: the compiler currently supports a deliberately small DSL. It does not translate arbitrary Python.

## Authoring

```python
import geodepy

geodepy.name = "Mod Name"
geodepy.id = "username.mod_name"
geodepy.desc = "Example Desc"
geodepy.version = "1.0.0"
geodepy.developer = "Username"

deps = geodepy.Deps(
    loaddep="geode.node_ids",
)

@geodepy.on_load
def on_load():
    geodepy.log("Hello from my native Geode mod!")
```

The built-in alias `geode.node_ids` resolves to the real Geode mod ID `geode.node-ids`. You can also pass an actual mod ID directly. Use `optional=` for optional dependencies. GeodePy writes dependencies into the current Geode `mod.json` dependency map; Geode CLI resolves and downloads them.

## Install for development

```powershell
python -m pip install -e .
python -m geodepy doctor
python -m geodepy compile path\to\geode-project
```

The target project must currently be an existing Geode CLI project containing `mod.json` and `CMakeLists.txt`.

## Built-in APIs and integrations

Importing `geodepy` exposes the built-in API catalog, dependency declarations, and NodeIDs integration. The API catalog describes commonly used Geode and Cocos2d symbols; SDK-aware validation and broad binding generation are still in development.

NodeIDs is an external Geode mod, not part of the SDK. GeodePy declares it as a dependency and can emit the documented NodeIDs C++ include/call pattern.

## Important distinction

Python imports expose GeodePy's authoring helpers and metadata. They do not download Geode mods at Python import time. Native mod dependencies are written to `mod.json` and resolved by Geode's toolchain.

## Current limitations

- Supported Python DSL is intentionally narrow; arbitrary Python needs explicit native lowering.
- Build orchestration, full SDK bindings, and one-click game testing are roadmap items.
- The installed SDK remains the source of truth for C++ declarations.
