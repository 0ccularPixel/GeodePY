# GeodePy

**A Python-first library for authoring native Geometry Dash Geode mods.**

GeodePy is a Python package and compiler framework. You author a mod in Python; GeodePy lowers supported declarations into ordinary C++ and updates the normal Geode project files. The finished mod is native: players do not need Python installed.

> Early development: the compiler is a deliberately limited DSL compiler, not a general Python-to-C++ translator.

## Authoring a mod

~~~python
import geodepy

geodepy.name = "Mod Name"
geodepy.id = "username.mod_name"
geodepy.desc = "Example Desc"
geodepy.version = "v1.0.0"
geodepy.developer = "Username"
geodepy.geode = "6.1.0"
geodepy.gd = {"win": "2.2091", "android": "2.2091"}

deps = geodepy.Deps(
    loaddep=["geode.node_ids", "geode.gmd_api"],
    optional="someone.cool-api",
)

@geodepy.on_load
def on_load():
    geodepy.log("Hello from my native Geode mod!")
~~~

Module-level metadata fields map to mod.json. Dictionary and list literals are supported for structured metadata, including GD platform versions, tags, settings, resources, incompatibilities, and API metadata.

## Dependencies and API imports

Use geodepy.Deps to declare external Geode mods:

- loaddep adds required dependencies.
- optional adds optional dependencies.
- Values can be a single ID or a list of IDs.
- geode.node_ids resolves to the real mod ID geode.node-ids.
- geode.gmd_api resolves to hjfod.gmd-api, a documented Geode dependency API.
- geode.texture_loader resolves to geode.texture-loader, the Geode Team Texture Loader API.
- geodepy.DependencySpec("some.mod", ">=v1.2.0") sets a specific version constraint.

Registered required API dependencies automatically add their known public header. You can also write geodepy.use("geode.gmd_api") to activate a registered dependency and its header in one declaration.

For other Index API mods, specify their public headers:

~~~python
geodepy.use("author.some-api", headers=["include/API.hpp"])
~~~

The IndexClient exposes public header/include patterns a mod advertises through its API metadata. Some entries are wildcard patterns; choose a concrete header from the mod source before adding it to a C++ include declaration. Use geodepy.include("path/to/header.hpp") to add a custom native header without activating a dependency.

GeodePy writes dependencies into Geode's mod.json dependency map. Geode CLI resolves and downloads dependencies and provides their headers/libraries to the native build. Importing Python's geodepy package does not download external mods.

## Built-in node IDs

The built-in node ID catalog is available through Python:

~~~python
import geodepy

geodepy.node_ids.PauseLayer.play_button
# "play-button"

geodepy.node_ids.EditorUI.move_up_button
# "move-up-button"

geodepy.node_ids.find("checkpoint")
~~~

The catalog includes common IDs from MenuLayer, PauseLayer, EditorUI, PlayLayer, LevelInfoLayer, LevelSelectLayer, ProfilePage, LevelBrowserLayer, and many other layers. It is based on NodeIDs v1.25.1 for Geometry Dash 2.2091 and Geode 6.1.0.

The compiler also generates src/geodepy_node_ids.hpp automatically. Native C++ escape blocks can use constants such as geodepy::node_ids::PauseLayer::play_button instead of hard-coded strings.

~~~python
geodepy.include("Geode/modify/MenuLayer.hpp")

geodepy.cpp("""
class $modify(MyMenuLayer, MenuLayer) {
    bool init() {
        if (!MenuLayer::init()) return false;
        auto menu = this->getChildByID(geodepy::node_ids::MenuLayer::main_menu);
        auto iconKitButton = menu->getChildByID(
            geodepy::node_ids::MenuLayer::icon_kit_button
        );
        return true;
    }
};
""")

@geodepy.on_load
def on_load():
    geodepy.log("Node ID hook registered.")
~~~

You can browse the catalog with geodepy.node_ids.PauseLayer.all(), search it with geodepy.node_ids.find("checkpoint"), or use the CLI commands below.

## Native C++ escape hatch

The current Python compiler cannot translate arbitrary Python. geodepy.cpp("...") lets you insert literal C++ at file scope (for native $modify hook classes) or inside the generated load handler. geodepy.include("...") adds a header.

This is the bridge to the full Geode SDK and dependency APIs while Python-native lowering grows. C++ escape blocks are passed through as authored and must be valid C++. They are not sandboxed or type-checked by GeodePy before the native compiler sees them.

## Geode Index and SDK tools

Importing geodepy exposes the authoring API, curated SDK API catalog, NodeIDs and GMD API integrations, node ID catalog, SDK scanners, project generator, and Geode Index client.

~~~python
import geodepy

mod = geodepy.IndexClient().get_mod("geode.node-ids")
print(mod.name, mod.version)
print(mod.api_headers)
~~~

The Index client currently supports lookup by exact mod ID and reads advertised public API headers. It does not invent undocumented search endpoints or infer undocumented C++ APIs.

## Create and build a project

Install GeodePy in editable mode:

~~~powershell
python -m pip install -e ".[dev]"
~~~

Create a native Geode project with a Python entrypoint:

~~~powershell
geodepy init C:/Mods/MyMod --id username.my-mod --name MyMod --developer Username
~~~

Useful commands:

~~~powershell
geodepy doctor
geodepy init C:/Mods/MyMod --id username.my-mod --name MyMod --developer Username
geodepy apis
geodepy deps
geodepy node-ids
geodepy node-ids PauseLayer
geodepy node-ids --search checkpoint
geodepy index-mod geode.node-ids
geodepy scan-sdk C:/GeodeSDK
geodepy scan-header C:/GeodeSDK/loader/include/Geode/Geode.hpp
geodepy compile C:/Mods/MyMod
geodepy build C:/Mods/MyMod
geodepy test C:/Mods/MyMod
geodepy run C:/Mods/MyMod
~~~

- init creates a native Geode CLI project and Python entrypoint.
- node-ids lists layers, IDs, or search matches from the built-in catalog.
- scan-sdk is a best-effort regex discovery index.
- scan-header invokes Clang's C++ AST parser and may need extra include/define arguments for complex SDK headers.
- compile translates Python source, updates mod.json, generates src/main.cpp and geodepy_node_ids.hpp, and writes a Python-to-C++ source map.
- build compiles Python source, then invokes the official geode build command.
- test builds and then launches Geometry Dash with geode run.
- run launches Geometry Dash without rebuilding.

The target for compile/build must currently be a Geode CLI project with mod.json and CMakeLists.txt. The generated CMake project uses the GEODE_SDK environment variable.

## Compiler boundary

The current compiler supports literal metadata, required and optional dependency declarations, registered and custom dependency activation, header includes, one @geodepy.on_load handler, logging, file-scope native C++ blocks, and native C++ inside the load handler. Unsupported Python is reported with its source filename and line rather than silently producing incorrect C++.

The SDK scanner is for discovery; the optional Clang AST scanner parses individual headers. Neither is yet a complete Python binding generator. Full native hook/event lowering, broad SDK bindings, richer Index API discovery, and complete runtime-to-source diagnostics remain ongoing work.

## Geode references

- Geode SDK: https://github.com/geode-sdk/geode
- Geode documentation: https://docs.geode-sdk.org/
- Geode Mod Index API: https://api.geode-sdk.org/
- NodeIDs: https://github.com/geode-sdk/NodeIDs
