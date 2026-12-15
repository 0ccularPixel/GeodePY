# GeodePy

**A Python-first library for building native Geometry Dash Geode mods.**

GeodePy is an importable Python package and development framework. Developers describe supported mod behaviour in Python; GeodePy generates conventional C++ projects compiled with the official Geode toolchain. Finished mods are native Geode mods, and players do not need Python installed.

> **Status: early development.** The compiler is currently a narrow prototype. The SDK scanner and built-in API catalog are discovery foundations, not yet complete automatic bindings.

## Goals

- Python-first authoring with native C++ output.
- Broad access to the Geode SDK and commonly used Cocos2d APIs.
- Built-in integrations for common Geode ecosystem dependencies, starting with NodeIDs.
- Automatic project metadata and dependency management.
- SDK-aware code generation, source maps, and Python-oriented diagnostics.
- Official Geode CLI/CMake/Ninja toolchain for native builds.

## Install for development

Requires Python 3.10+.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -e ".[dev]"
python -m pytest
```

## CLI

```powershell
python -m geodepy doctor
python -m geodepy apis
python -m geodepy scan-sdk C:\GeodeSDK
```

The SDK scanner writes a local discovery index to `.geodepy/sdk-index.json` by default. It indexes declarations from installed headers; it is not a complete C++ parser. Clang-based semantic analysis is planned.

The prototype compiler can translate its supported DSL inside an existing Geode project:

```powershell
python -m geodepy compile path\to\your-geode-project
```

## Built-in ecosystem integrations

### NodeIDs

NodeIDs is distributed as the official `geode.node-ids` Geode mod. GeodePy includes integration metadata and helpers so a Python project can request the dependency and generate the documented C++ integration call. GeodePy does not pretend NodeIDs is part of the Geode SDK or bundle a replacement implementation.

Upstream: https://github.com/geode-sdk/NodeIDs

Documentation: https://docs.geode-sdk.org/tutorials/nodetree

### Common API catalog

The initial catalog describes frequently used entry points such as Geode logging, Mod/Loader concepts, Cocos2d nodes, hooks, and events. Metadata is descriptive until validated against the selected SDK. Code generation must use the installed SDK as its authority.

## Architecture

- `geodepy/compiler`: parser, C++ generation, source maps, diagnostics.
- `geodepy/sdk`: local SDK discovery and header introspection.
- `geodepy/builtins`: common API catalog and first-party integrations.
- `geodepy/dependencies`: Geode dependency and manifest helpers.
- `geodepy/build`: planned native build orchestration.
- `geodepy/testing`: planned game launch, deployment, and log capture.

## Roadmap

1. Compiler correctness, diagnostics, and source maps.
2. Clang-backed SDK reflection and generated Python bindings.
3. Built-in NodeIDs and commonly used Geode Index integrations.
4. Dependency resolution and automatic mod project generation.
5. Native build orchestration and source-aware build diagnostics.
6. Game deployment, launch, log capture, and test automation.
7. Broader SDK coverage and native C++ escape hatches.
