# GeodePy architecture

GeodePy is a Python authoring library and compiler toolchain, not a Python runtime embedded in Geometry Dash. Supported Python DSL constructs are lowered to a conventional native Geode C++ project. The output mod has no Python runtime dependency.

## Execution model

1. A developer authors a mod in a Python entrypoint.
2. The compiler parses the Python AST and validates metadata, dependency declarations, lifecycle handlers and UI declarations.
3. Dependency IDs are written into the standard Geode mod.json dependency map.
4. The optional/automatic resolver queries the official Geode Index, follows the listing's source link, checks out the advertised repository and inspects the API header patterns.
5. When Clang is available, advertised headers are parsed into a cached C++ declaration index.
6. The compiler emits native C++ and a Python-to-C++ source map.
7. The official Geode CLI resolves and links dependency packages, configures, builds, packages and can launch the native mod.

The resolver's source checkout is for inspection and API discovery. It does not copy another mod's implementation into the generated mod. Geode CLI remains responsible for downloading the actual dependency package and linking its public headers/libraries.

## Python authoring surface

- Module-level metadata fields mirror mod.json.
- Deps accepts positional dependency declarations; legacy loaddep and optional keywords remain supported.
- dependency.load("author.mod-id") declares any valid Geode mod ID without network activity during Python import.
- DependencySpec allows explicit version constraints.
- use("mod-id", headers=[...]) declares a dependency and explicit public headers.
- include("header") inserts a native header.
- cpp("...") inserts literal C++ at file scope or inside supported callbacks.
- on_load marks the native mod-load callback.
- on_menu declares native controls attached through a MenuLayer hook.
- on_click marks a native menu-button callback.
- button(), label() and alert() lower into native Cocos2d/Geode UI code.

The supported callback subset currently includes logging, alert popups and native C++ escape blocks. Unsupported Python constructs fail with source diagnostics rather than being silently miscompiled.

## Dependency discovery and source inspection

Dependency declarations are universal: there is no per-mod integration allowlist. Curated aliases for frequently used IDs remain optional conveniences, but arbitrary IDs use the same resolver.

For each dependency, the resolver records the Geode website listing URL, source URL, version, API header patterns, concrete matching source headers and (when Clang can parse them) C++ declarations. The cache lives under .geodepy/dependencies/<mod-id>. A version change invalidates the previous source checkout so the resolver can prefer a matching repository tag.

Public API metadata and public headers are the supported interface. Private implementation details, undocumented symbols and source that cannot be accessed are not treated as usable APIs. A dependency may still be declared even when its source cannot be inspected.

The current symbol index is discovery data. GeodePy does not yet generate general Python-callable wrappers for arbitrary C++ functions. Until such bindings exist, dependency APIs can be included and called through native C++ escape blocks.

## Built-ins versus external mods

The built-in SDK catalog describes commonly used Geode and Cocos2d concepts. It is metadata for discovery and authoring, not a guarantee that every listed API has a Python binding today.

NodeIDs is an external Geode mod. The legacy alias geode.node_ids resolves to geode.node-ids, adds the dependency and includes the SDK's NodeIDs header. A curated, versioned Python catalog exposes commonly used layer IDs through geodepy.node_ids, and the compiler generates a matching C++ header for native escape blocks.

## SDK discovery

SDKScanner is a lightweight regex-based declaration discovery tool. ClangASTScanner invokes Clang's real C++ parser for an individual header when a compatible compiler and correct SDK flags are available. Neither scanner alone is a complete Python binding generator.

## Compatibility and provenance

Generated or discovered API information should retain:
- source repository and source header;
- dependency version used for discovery;
- Geode SDK and Geometry Dash target versions;
- whether the symbol was parsed, advertised, inferred or manually curated.

Unverified metadata must never silently become generated C++.
