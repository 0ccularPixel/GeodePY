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
    geodepy.dependency.load("geode.node-ids"),
    geodepy.dependency.load("jouca.badgesapi", ">=v1.0.0"),
)

@geodepy.on_load
def on_load():
    geodepy.log("Hello from my native Geode mod!")
~~~

Module-level metadata fields map to mod.json. Dictionary and list literals are supported for structured metadata, including GD platform versions, tags, settings, resources, incompatibilities, and API metadata.

## Dependencies and automatic API discovery

GeodePy accepts arbitrary Geode mod IDs. There is no per-mod integration allowlist.

```python
import geodepy

deps = geodepy.Deps(
    geodepy.dependency.load("geode.node-ids"),
    geodepy.dependency.load("jouca.badgesapi", ">=v1.0.0"),
)
```

`dependency.load()` is deliberately lazy: importing or evaluating a Python authoring file does not make network requests. The compiler writes the IDs and version constraints into the normal Geode `mod.json` dependency map.

Run `geodepy resolve PROJECT` to discover dependencies. For each ID GeodePy:

1. Queries the official Geode Mod Index API and prints the matching Geode website listing.
2. Reads the listing's source/repository link and public API header declarations.
3. Checks out an advertised source repository into `.geodepy/dependencies/<mod-id>/source`.
4. Matches the API header glob patterns against real source files, records concrete headers, and (when Clang is available) parses their C++ declarations into a cached API symbol index.
5. Caches Index metadata, source, and Clang declarations in api-symbols.json for later builds.

`geodepy build` and `geodepy test` perform this discovery automatically. Discovered headers are included from the dependency package path; Geode CLI remains responsible for resolving, installing and linking the actual dependency package. Use `geodepy compile PROJECT --resolve-dependencies` to opt into discovery during a compile-only run.

If a mod has no public source link, GeodePy still keeps the dependency declaration and reports that source/API inspection was unavailable. It does not pretend private implementation details are public. The Geode Index listing and source repository may have different availability and licences; source is cached for inspection, not copied into your mod.

The legacy aliases `geode.node_ids`, `geode.gmd_api`, and `geode.texture_loader` remain convenience names. New integrations should use the actual Geode mod ID.

## Basic native UI

The native UI layer supports main-menu buttons, bitmap-font labels, resource sprites and state updates from callbacks:

```python
import geodepy

geodepy.name = "Button Example"
geodepy.id = "username.button-example"

@geodepy.on_menu
def menu():
    geodepy.label("My Mod", position=(0, 100), id="my-mod-title")
    geodepy.button("Press Me", on_click=pressed,
                   position=(0, 0), id="my-mod-button", scale=1.0)

@geodepy.on_click
def pressed():
    geodepy.alert("Button clicked", "Your native callback ran!", "Nice")

@geodepy.on_load
def on_load():
    geodepy.log("Button Example loaded")
```

GeodePy lowers this into a native `MenuLayer` hook, a `CCMenuItemSpriteExtra` button, a bitmap-font label and a C++ callback. UI positions are Cocos2d coordinates relative to the menu/layer. Callbacks support local scalar variables, arithmetic, comparisons, boolean expressions, if/else, while, range-based for loops, break/continue/return, logging levels, alerts, UI state operations, Geode settings, saved values and native C++ escape blocks. Unsupported statements produce source-located diagnostics.

## Lazy pages and keybinds

Create separate native page layers and only construct their controls when opened. Pages can be opened from buttons, other pages, or global keybinds:

~~~python
geodepy.settings = [
    {"id": "open-tools", "type": "keybind", "name": "Open tools",
     "default": "Ctrl+Shift+P", "category": "universal"}
]

@geodepy.page("tools")
def tools_page():
    geodepy.label("Tools", position=(0, 60))
    geodepy.button("Back", on_click=close_tools, position=(0, -60))

@geodepy.on_click
def open_tools():
    geodepy.open_page("tools")

@geodepy.on_click
def close_tools():
    geodepy.close_page("tools")

@geodepy.on_keybind("open-tools")
def tools_shortcut():
    geodepy.open_page("tools")
~~~

GeodePy compiles each page into a dedicated Cocos2d `CCLayer`. Its layer and controls are created on first open; an existing open page is reused, and closing removes it. Keybinds use Geode's built-in keybind settings, so players can rebind shortcuts in the mod settings without installing Custom Keybinds. The project wizard includes a **pages** template with this setup.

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

The compiler also generates compiled/geodepy_node_ids.hpp automatically. Native C++ escape blocks can use constants such as geodepy::node_ids::PauseLayer::play_button instead of hard-coded strings.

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

## ImGui overlays

GeodePy supports immediate-mode overlays through `@geodepy.on_imgui`, backed by [gd-imgui-cocos](https://github.com/matcool/gd-imgui-cocos). When the compiler finds an ImGui callback, it adds the native header and inserts the CMake dependency automatically.

```python
@geodepy.on_imgui
def draw_overlay():
    if geodepy.imgui_begin("My overlay"):
        geodepy.imgui_text("Hello from ImGui")
        if geodepy.imgui_button("Click me"):
            geodepy.log("Clicked")
        enabled = geodepy.get_setting("enabled", True)
        if geodepy.imgui_checkbox("Enabled", enabled):
            geodepy.set_setting("enabled", enabled)
    geodepy.imgui_end()
```

The callback runs every frame. Keep it lightweight and store persistent state through Geode settings or saved values. The first native configure downloads a pinned, Geometry Dash 2.209-compatible `gd-imgui-cocos` revision; its commit and Dear ImGui version can be changed through `GEODEPY_IMGUI_COCOS_COMMIT` and `GEODEPY_IMGUI_VERSION` in CMake. ImGui support requires a network connection on the first build and has not yet been verified across every Geode target platform.

## Optional mod integrations

Declare optional Geode dependencies and check whether they are loaded before using optional features:

```python
deps = geodepy.Deps(optional=["geode.node-ids"])

@geodepy.on_click
def check_integration():
    if geodepy.is_mod_loaded("geode.node-ids"):
        geodepy.log("NodeIDs is loaded")
```

`is_mod_loaded` is a runtime availability check, not proof that a particular node or API exists. Check the actual feature you intend to use before accessing it.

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
geodepy new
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
geodepy build C:/Mods/MyMod --menu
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

The compiler supports literal mod metadata, arbitrary required/optional dependency IDs, lazy dependency.load declarations, dependency source/API-header discovery, header includes, one @geodepy.on_load handler, multiple @geodepy.on_menu handlers, buttons, labels, decorated click callbacks, logging, and native C++ escape blocks. It is a Python DSL compiler, not an implementation of the full Python language. Unsupported Python is reported with its source filename and line rather than silently producing incorrect C++.

The SDK scanner is for discovery; the optional Clang AST scanner parses individual headers. GeodePy does not yet synthesize Python-callable wrappers for arbitrary C++ APIs; the cached symbol index is discovery data, not an automatic Python binding. The current route for calling a discovered dependency API is to include its public header and use a native C++ escape block. Broader native UI controls, high-level scene/layer/gameplay/editor event helpers, classes, arbitrary Python imports, collections, exceptions, async functions and automatic C++ API-to-Python binding generation remain future compiler work.

## Geode references

- Geode SDK: https://github.com/geode-sdk/geode
- Geode documentation: https://docs.geode-sdk.org/
- Geode Mod Index API: https://api.geode-sdk.org/
- NodeIDs: https://github.com/geode-sdk/NodeIDs


## Stateful UI, sprites and Python control flow

The UI compiler also supports resource sprites and runtime updates:

~~~python
@geodepy.on_menu
def menu():
    geodepy.sprite("icons/logo.png", position=(0, 20), id="logo")
    geodepy.label("Ready", position=(0, -40), id="status")
    geodepy.button("Update", on_click=update_ui)

@geodepy.on_click
def update_ui():
    geodepy.set_visible("logo", False)
    geodepy.set_scale("logo", 1.5)
    geodepy.set_text("status", "Updated!")
~~~

Place sprite assets under the project's resources directory. GeodePy validates that referenced images exist and prevents paths from escaping that directory.

Lifecycle and click callbacks support a deliberately defined native subset: scalar local variables, assignments, augmented assignments, arithmetic, comparisons, boolean expressions, f-strings in log messages, if/else, while, range-based for loops, break, continue and return. The compiler reports unsupported expressions and statements with their Python source location.

### Native toggles

A toggle uses Geometry Dash's native checkbox sprites and CCMenuItemToggler:

~~~python
@geodepy.on_menu
def menu():
    geodepy.toggle(
        "Enable feature",
        on_click=on_toggle,
        position=(0, -50),
        id="feature-enabled",
        default=True,
    )

@geodepy.on_click
def on_toggle():
    if geodepy.is_toggled("feature-enabled"):
        geodepy.set_text("status-label", "Enabled")
    else:
        geodepy.set_text("status-label", "Disabled")
~~~

geodepy.is_toggled(id) reads a declared toggle's current state, and geodepy.set_toggled(id, value) changes it. GeodePy validates that toggle operations target actual toggle elements.

## Generic Geode method hooks

GeodePy can generate native $modify hooks when you provide the method signature from the target Geode/Geometry Dash SDK. For example, PlayLayer::resetLevel() is a no-argument void method:

~~~python
@geodepy.hook("PlayLayer", "resetLevel")
def after_level_reset():
    geodepy.log("The level was reset")
~~~

The default behavior calls the original C++ method first, then runs the Python-authored callback lowered to C++. Set call_original=False to replace the original implementation:

~~~python
@geodepy.hook("PlayLayer", "resetLevel", call_original=False)
def replace_reset():
    geodepy.log("Original reset skipped")
~~~

Hook signatures can include explicit C++ parameter and return types. The compiler validates identifiers, safe type syntax and the Python function's parameter count, then includes the corresponding Geode modify header automatically. It does not infer method signatures from names; use a method whose signature is confirmed in the selected SDK/bindings. See examples/gameplay_hook/main.py for a complete example.

Parameterized methods can declare C++ argument types explicitly. The Python function's positional parameter names are used in the generated C++ method:

~~~python
@geodepy.hook("PlayLayer", "postUpdate", parameters=["float"])
def monitor_frame_time(dt):
    if dt > 0.05:
        geodepy.debug(f"Long frame: {dt} seconds")
~~~

Supported hook argument and return types are bool, int, float, double and std::string. For non-void hooks, the original method must be called; its result is returned automatically unless the Python-authored body returns an override value. Hook signatures are declarations, not guessed from a method name, so verify them against the target Geode bindings/SDK before compiling.

## Geode settings and persistent data

Settings use Geode's native Mod API and must be declared in mod.json (or with the module-level geodepy.settings metadata):

~~~python
geodepy.settings = [
    {"id": "enabled", "type": "bool", "name": "Enabled", "default": True}
]

@geodepy.on_click
def toggle_setting():
    enabled = geodepy.get_setting("enabled", False)
    geodepy.set_setting("enabled", not enabled)
~~~

The default argument provides the C++ type and fallback when the setting key is not present. Supported setting values are bool, int, float and string.

For values saved by Geode automatically with the mod's save container, use get_saved(key, default) and set_saved(key, value). These are separate from user-facing mod settings.

### Geode website source fallback

The resolver does not guess repository URLs from mod IDs. It first reads the official Index metadata, then falls back to the mod's public Geode website listing and looks for its Source Code or Repository anchor. It supports common Git hosting providers and normalizes branch/tree URLs to the repository root. If the listing has no public source link, the dependency remains declared and the resolver reports that source inspection was unavailable.

## Geode CLI integration

GeodePy does not reimplement SDK installation or Geometry Dash profile management. It forwards those operations to the official Geode CLI, preserving the official behavior:

~~~powershell
geodepy sdk install
geodepy sdk install-binaries
geodepy sdk update stable
geodepy config setup
geodepy profile list
~~~

For any Geode CLI command not given a dedicated GeodePy wrapper, use:

~~~powershell
geodepy geode index mods create
~~~

The native build pipeline remains the official Geode CLI. GeodePy compiles the Python entrypoint to C++ first, then invokes geode build/test/run.

Const-qualified C++ methods can set const_method=True:

~~~python
@geodepy.hook("PlayLayer", "isPaused", returns="bool", const_method=True)
def is_paused():
    return True
~~~

### Python NodeIDs references

Curated NodeIDs can be referenced directly in compiled Python expressions. GeodePy resolves them at compile time and emits the actual ID string:

~~~python
import geodepy

@geodepy.on_load
def on_load():
    menu_id = geodepy.node_ids.MenuLayer.main_menu
    geodepy.log(f"Main menu node ID: {menu_id}")
~~~

The equivalent imported alias is supported with from geodepy import node_ids. Unknown layer or element names are compiler errors. These compile-time constants do not require loading Python in Geometry Dash.

### Dynamic native C++ escape blocks

For Geode APIs that do not yet have a high-level Python wrapper, geodepy.cpp accepts an f-string and substitutes compiled native expressions:

~~~python
@geodepy.on_click
def on_button():
    count = 7
    geodepy.cpp(f'log::info("Count: {{}}", {count});')
~~~

This is deliberately an unsafe-power-user escape hatch: the literal portions are inserted as C++ source without semantic validation. The interpolated expressions are still translated and type-checked by Geode's C++ compiler. Use the ordinary DSL wherever it exists.

The UI state API also includes position, rotation, opacity, RGB tint and enabled-state changes. For example:

~~~python
@geodepy.on_click
def style_button():
    geodepy.set_position("logo", 20, 40)
    geodepy.set_rotation("logo", 15)
    geodepy.set_opacity("logo", 180)
    geodepy.set_color("logo", 255, 160, 90)
    geodepy.set_enabled("action-button", False)
~~~


## Full documentation

The chaptered developer manual is in the [documentation index](docs/index.md). It covers setup, the supported Python language, every currently exposed API, native UI, lifecycle hooks, dependency/source discovery, compiler internals, CLI commands, known limitations and the roadmap.

### Gameplay lifecycle and native helpers

~~~python
@geodepy.on_update
def update(dt):
    if dt > 0.1:
        geodepy.warn(f"Frame delta: {dt}")

@geodepy.on_load
def on_load():
    width = geodepy.window_width()
    height = geodepy.window_height()
    geodepy.play_sound("click")
    roll = geodepy.random_int(1, 100)
    geodepy.log(f"View: {width} x {height}; roll: {roll}")
~~~

The update decorator lowers to a typed PlayLayer postUpdate hook. Window dimensions, random helpers and sound playback lower to native Geode/Cocos2d calls. See the API reference for exact constraints.


### Sprite-backed image buttons

~~~python
@geodepy.on_menu
def menu():
    geodepy.image_button("icons/action.png", on_click=pressed,
                         position=(80, 0), id="action-icon")

@geodepy.on_click
def pressed():
    geodepy.log("Image button clicked")
~~~

Image buttons use a project resource sprite and a native CCMenuItemSpriteExtra callback.

Additional node helpers are available for anchor points, independent X/Y scale, content size, z-order, cascade opacity and removal. See the [native UI chapter](docs/04-native-ui/index.md).


### Index the installed Geode SDK

The regular scan-sdk command provides a quick regex inventory. For a semantic Clang AST index of the installed SDK:

~~~powershell
geodepy scan-sdk C:\GeodeSDK --clang --max-headers 250 --output .geodepy\sdk-clang-index.json
~~~

Set --max-headers 0 to attempt every public header. The JSON includes parsed declarations and failures for headers that require additional compiler arguments.

### Pythonic node handles

Inside a layer callback, find a node by ID and call Cocos2d operations as ordinary Python method calls:

~~~python
@geodepy.on_click
def move_status():
    status = geodepy.node("status")
    status.set_position(10, 20)
    status.set_scale(1.25)
    status.set_visible(False)
    status.set_text("Hidden")
~~~

The compiler lowers these methods to native CCNode calls. See the [node handle documentation](docs/04-native-ui/02-node-handles.md) for the full list and type requirements.

See the [examples index](examples/README.md) for complete small projects covering menus, gameplay hooks, helpers and node handles.

Node handles also support Cocos2d actions such as move_to, move_by, scale_to, rotate_to, fade_to, fade_in, fade_out, tint_to, blink, jump_to, jump_by and stop_actions. Durations are specified in seconds. See the [native UI chapter](docs/04-native-ui/index.md) for the full reference.


## Multi-file native projects

GeodePy keeps Python authoring, hand-written C++, and generated C++ separate:

~~~text
MyMod/
├── main.py                 # Python entrypoint
├── mod.json
├── CMakeLists.txt
├── src/                    # Your own C++ translation units and headers
│   ├── systems/
│   │   ├── network.cpp
│   │   └── network.hpp
│   └── ui/
│       ├── widgets.cpp
│       └── widgets.hpp
├── compiled/               # Generated by GeodePy; do not edit
│   ├── main.cpp
│   └── geodepy_node_ids.hpp
├── resources/
└── build/                  # Native CMake/Geode build output
~~~

Put additional native C++ files anywhere under `src/`. The standard Geode CMake source glob picks them up recursively. GeodePy generates its Python entrypoint translation unit and generated headers in `compiled/`, then adds every generated `.cpp` file to the existing Geode target. Use ordinary C++ headers in `src/` to share declarations between your native source files.

Run:

~~~powershell
geodepy compile .
geodepy build .
~~~

The compile stage writes only generated artifacts to `compiled/`; it does not overwrite your native files in `src/`. The build stage runs the normal Geode CLI/CMake pipeline. After a successful build, GeodePy copies the newest `.geode` package found under `build/` into the project root for convenient access. The native build directory remains available for incremental rebuilds. You can delete `compiled/` and GeodePy will regenerate it on the next compile.

This first multi-file implementation supports multiple hand-written C++ translation units alongside the Python-generated entrypoint. It does not yet provide general Python `import`-based splitting into separate generated C++ modules; Python callbacks are still authored in the root entrypoint.
