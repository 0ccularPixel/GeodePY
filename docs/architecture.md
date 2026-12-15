# GeodePy architecture

GeodePy is a Python library and toolchain, not a Python runtime embedded in Geometry Dash.

## Execution model

1. A developer writes a GeodePy Python source file.
2. The parser builds a Python AST and validates the supported GeodePy DSL.
3. SDK metadata and built-in integrations resolve symbols and dependencies.
4. The generator emits C++ and source maps.
5. Project tooling writes/updates Geode metadata and CMake project files.
6. The official Geode toolchain compiles a conventional native mod.

Arbitrary Python execution is not part of this model. Python constructs need explicit native lowering rules or a deliberate C++ escape hatch.

## Built-ins versus external mods

GeodePy's built-in API catalog describes common SDK concepts and Cocos2d types. The installed SDK remains authoritative; metadata must be checked against headers before generation.

NodeIDs is an external Geode mod. GeodePy provides a first-party integration that can add the official `geode.node-ids` dependency and expose its documented setup pattern. It does not reimplement NodeIDs.

Other Geode Index mods should be represented as opt-in dependency packages with version, repository, license, API metadata, and generated binding information. Do not assume every mod exposes a stable public API.

## SDK introspection

The initial scanner is a lightweight declaration index for discovery. It is not a complete C++ parser and must not be used as the sole source for overload resolution or code generation. The planned semantic backend is Clang/LibClang using the selected SDK's compile configuration.

## Compatibility and provenance

Every generated binding should record:
- source header and declaration location;
- SDK revision/version used to generate it;
- target game/platform metadata where applicable;
- whether the symbol was verified, inferred, or manually curated.

Unverified metadata must never silently become generated C++.
