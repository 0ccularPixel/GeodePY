# GeodePy architecture

GeodePy is a Python authoring layer and compiler toolchain for native Geometry Dash Geode mods. It does not embed Python in Geometry Dash. Supported Python constructs are lowered to ordinary C++ and built by the official Geode CLI; released .geode files do not need a Python runtime.

## End-to-end pipeline

1. A developer authors a mod in a Python entrypoint.
2. The AST compiler reads module metadata, dependency declarations, UI declarations, lifecycle handlers, per-frame update hooks, native utility calls and generic C++ hook declarations.
3. The compiler lowers the supported Python subset to native C++ and emits a Python-to-C++ source map.
4. Dependency declarations are merged into the standard Geode mod.json dependency map.
5. Dependency resolution queries the official Geode Index. If Index metadata does not expose a source URL, the resolver fetches the public Geode mod page and extracts its explicit Source Code/Repository link.
6. The resolver checks out the advertised repository, reads public API header patterns, matches concrete headers and caches metadata/source.
7. When Clang is available, public headers are parsed into a structured C++ declaration index.
8. The official Geode CLI resolves and links dependency packages, configures, builds, packages, installs and launches the native mod.

The source checkout is for inspection and API discovery only. GeodePy does not copy a dependency's implementation into the generated mod. The Geode CLI remains responsible for installing the actual dependency package and supplying its public include/library paths.

## Python authoring surface

### Module metadata

Module-level fields mirror mod.json, including name, id, desc, version, developer, developers, geode, gd, repository, links, issues, incompatibilities, tags, settings, resources, early_load and api. Structured fields must be literal Python lists/dictionaries.

### Dependencies

- Deps accepts positional dependency declarations; legacy loaddep and optional keywords remain supported.
- dependency.load("author.mod-id") declares any valid Geode mod ID without network activity during Python import.
- DependencySpec supports explicit version constraints.
- use("mod-id", headers=[...]) declares a dependency and explicit public headers.
- Dependency declarations are universal; curated aliases are convenience only.

### Native UI

The current lifecycle and native helper compiler supports load, menu, click and PlayLayer update callbacks, plus logging, alerts, settings/saved values, sound playback, window dimensions and pseudo-random helpers. The current main-menu UI compiler supports:
- button(): native CCMenuItemSpriteExtra and ButtonSprite;
- toggle(): native CCMenuItemToggler using Geometry Dash checkbox sprites;
- label(): native CCLabelBMFont;
- sprite(): native CCSprite loaded from the project's resources directory;
- set_visible(), set_scale(), set_position(), set_rotation(), set_opacity(), set_color(), set_enabled(), set_text(), is_toggled() and set_toggled() for stateful callbacks;
- alert() for native FLAlertLayer popups.

UI node IDs are validated for uniqueness and state operations are checked against declared element types. Sprite assets must exist under resources/ and cannot escape that directory through path traversal or symlinks.

### Lifecycle and hooks

- on_load marks the native Geode mod-load callback.
- on_menu declares controls attached through a MenuLayer modification.
- on_click marks a native menu-item callback.
- hook("ClassName", "methodName", ...) generates a native $modify class for a method whose signature the developer explicitly supplies.

Generic hooks support C++ parameter and return type strings. The Python function's positional arguments are mapped to the generated C++ parameters. Non-void hooks must call the original method; its return value is the fallback unless the Python-authored body returns an override. GeodePy does not guess a method signature from its name.

### Native settings and saved data

get_setting()/set_setting() lower to Mod::get()->getSettingValue/setSettingValue. get_saved()/set_saved() lower to Geode's persistent mod save-container API. Supported scalar values are bool, integer, float and string. User-facing settings still need to be declared in mod.json or module-level geodepy.settings metadata.

### Native function subset

Lifecycle, click and hook bodies support:
- local scalar variables and assignments;
- augmented assignments;
- numeric and string expressions;
- comparisons and boolean expressions;
- f-strings, including literal format specifications;
- if/else, while and range-based for loops;
- break, continue and return;
- logging levels, alerts, settings/saved values and UI state operations;
- literal C++ escape blocks.

Common numeric helpers include abs, min, max, round, pow, int, float, bool, str and len for strings. Unsupported statements and expressions produce source-located diagnostics rather than being silently omitted.

This is a defined Python subset, not a full Python compiler. The update lifecycle sugar maps to PlayLayer::postUpdate(float dt); explicit hooks remain available for other methods. Arbitrary Python imports, classes, collections, exceptions, async functions, closures and general runtime semantics are not currently translated.

## Dependency source discovery

The resolver first uses Index source metadata. When it is absent, GeodeWebsiteClient reads https://geode-sdk.org/mods/<mod-id> and prefers an explicit Source Code link over author or README links. Supported hosting providers include GitHub, GitLab, Codeberg, Bitbucket and SourceHut.

For each dependency, the resolver records:
- Geode listing URL and source repository URL;
- version and raw Index metadata;
- advertised API header patterns;
- concrete matching public headers;
- Clang declarations when parsing is available.

The cache lives under .geodepy/dependencies/<mod-id>. Source checkouts are invalidated when the resolved version or repository URL changes. Source inspection is optional: a dependency can remain declared even when its repository is private or unavailable.

Header discovery reads Index api.headers/api.include metadata and falls back to the source repository's mod.json API declarations. It supports common C/C++ header extensions and ignores symlinks that resolve outside the checkout.

## Clang API discovery

ClangASTScanner invokes Clang's JSON AST parser and records namespaces, classes, enums, free functions, public methods, constructors, fields, aliases, signatures, return types, parameter types/names, access, static/virtual/const flags and source lines.

The API symbol cache is discovery data, not an automatic Python binding. GeodePy does not yet synthesize general Python-callable wrappers for arbitrary C++ APIs. Until those bindings exist, dependency APIs can be included and called through native C++ escape blocks.

SDKScanner remains a lightweight regex-based discovery tool. Neither scanner alone is a complete C++ semantic model or Python binding generator.

## ImGui integration

A parameterless on_imgui handler is lowered into a native draw callback registered through the external gd-imgui-cocos library. The compiler adds the ImGui header and injects the CMake package/link configuration into standard GeodePy project files. The handler runs every frame and uses a focused set of immediate-mode widget wrappers. This is an optional dependency, not part of the base Geode SDK.

## Optional mod integration

is_mod_loaded(mod_id) lowers to Loader::get()->isModLoaded(mod_id). It can guard optional integration paths, but it cannot guarantee that a specific node, event or API exists. The built-in dependency catalog includes verified mod IDs for selected ecosystem packages; public API availability must still be checked against the dependency's exported headers.

## Geode CLI integration

GeodePy invokes the official Geode CLI for build, test and run. The sdk, profile and config commands are passed through to the official CLI, and the generic geode command forwards any other CLI operation. SDK installation, profile setup and native packaging therefore retain Geode's official behavior.

## Built-ins and provenance

The built-in SDK catalog describes commonly used Geode and Cocos2d concepts. It is metadata for discovery and authoring, not a guarantee that every listed API has a Python binding.

NodeIDs is an external Geode mod. The legacy alias geode.node_ids resolves to geode.node-ids, adds the dependency and includes the SDK's NodeIDs header. A curated, versioned Python catalog exposes commonly used layer IDs through geodepy.node_ids, and the compiler generates a matching C++ header for native escape blocks.

Generated or discovered API information should retain its source repository/header, dependency version, Geode SDK and Geometry Dash target versions, and whether a symbol was parsed, advertised, inferred or manually curated. Unverified metadata must never silently become generated C++.
