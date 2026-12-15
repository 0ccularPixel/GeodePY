# GeodePy architecture

GeodePy is a Python library and compiler toolchain, not a Python runtime embedded in Geometry Dash.

## Execution model

1. A developer authors a mod in a Python entrypoint.
2. The compiler parses the Python AST and validates GeodePy declarations.
3. Built-in dependency aliases resolve to real Geode mod IDs and registered public headers.
4. Metadata and dependencies are merged into the normal Geode mod.json.
5. The generator emits native C++ and a Python-to-C++ source map.
6. The official Geode CLI configures, builds, packages, and can launch the native mod.

Players do not need Python installed. Unsupported Python constructs fail with a source diagnostic instead of being silently miscompiled.

## Python authoring surface

- Module-level metadata fields mirror mod.json.
- Deps(loaddep=...) declares required mods; optional= declares optional mods.
- DependencySpec allows explicit version constraints.
- use("alias") activates a registered dependency and its public header.
- include("header") inserts a native header.
- cpp("...") inserts literal C++ at file scope or inside the generated load handler.
- on_load marks the current supported lifecycle callback.

The C++ escape hatch is intentional. It allows hook classes and SDK/dependency calls before equivalent Python-native lowering exists.

## Built-ins versus external mods

The built-in SDK catalog describes commonly used Geode and Cocos2d concepts. It is metadata for discovery and authoring, not a guarantee that every listed API has a Python binding today.

NodeIDs is an external Geode mod. GeodePy resolves the alias geode.node_ids to geode.node-ids, adds the dependency, and includes Geode/utils/NodeIDs.hpp. A curated, versioned Python catalog exposes commonly used layer IDs through geodepy.node_ids.PauseLayer.play_button and lookup/search helpers. The compiler generates a matching C++ header so escape blocks can use geodepy::node_ids::PauseLayer::play_button without duplicating string literals.

GMD API (hjfod.gmd-api) and Texture Loader (geode.texture-loader) are included as documented API dependencies with their public headers. More Index mods should only be added when their IDs, versions, and public headers are verified.

## Index and SDK discovery

The IndexClient performs read-only lookups by exact mod ID using the official Geode Index API. It does not guess undocumented routes.

SDKScanner is a lightweight regex-based declaration discovery tool. ClangASTScanner invokes Clang's real C++ parser for an individual header when a compatible compiler and correct SDK flags are available. Neither scanner alone is a complete Python binding generator.

## Compatibility and provenance

Every generated binding should eventually record:
- source header and declaration location;
- SDK revision/version used to generate it;
- target game/platform metadata where applicable;
- whether the symbol was verified, inferred, or manually curated.

Unverified metadata must never silently become generated C++.
