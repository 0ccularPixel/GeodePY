# GeodePy documentation

GeodePy is a Python authoring layer that compiles a supported Python subset into native C++ for Geometry Dash Geode. The final mod is a standard .geode package and does not embed CPython.

> Project status: pre-alpha. This documentation separates implemented behavior from planned SDK coverage. A complete mirror of every Geode, Cocos2d and game API is not yet available.

## Chapters

1. Getting started — installation, project creation and build workflow.
2. Authoring language — metadata, supported syntax, expressions and control flow.
3. Python API reference — currently exposed helpers and signatures.
4. Native UI — buttons, toggles, labels, sprites and state operations.
5. Hooks and lifecycle — load, menu, click, update and typed native hooks.
6. Dependencies and API discovery — Index metadata, source repositories, headers and Clang.
7. Compiler internals — AST lowering, C++ output, source maps and diagnostics.
8. Command-line reference — GeodePy and Geode CLI commands.
9. Limitations and roadmap — current boundaries and work required for a full port.
10. Geode API coverage map — subsystem-by-subsystem status and full-port requirements.
11. Examples gallery — annotated sample mods and how to compile them.
12. Architecture — system overview and design contracts.\n13. Library API — programmatic compiler, project, dependency, Index and SDK scanner APIs.

## Core design

- Python is the authoring language.
- Generated C++ is the runtime implementation.
- No Python runtime is embedded in the finished mod.
- Geode CLI remains responsible for SDK setup, native dependency resolution, linking and packaging.
- Unsupported syntax should produce source-located diagnostics, not be silently ignored.
- Third-party public APIs are discovered from advertised headers; private implementation is not treated as stable API.

Check pyproject.toml for the package version and mod.json for the target Geode and Geometry Dash versions.
