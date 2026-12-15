# 9. Implemented features, limitations and roadmap

## 9.1 Implemented

- Python package, CLI and native project workflow.
- Literal metadata extraction and mod.json merge.
- Lazy arbitrary Geode dependency declarations.
- Geode Index lookup and website source-link discovery.
- Repository checkout/cache and public API header pattern discovery.
- Optional Clang AST declaration scanning.
- Native $on_mod(Loaded) lifecycle.
- Main-menu MenuLayer hook.
- Native buttons, toggles, labels and resource sprites.
- Click callbacks and UI state operations by declared ID.
- Explicit typed $modify hooks and on_update sugar.
- Logging, alerts, settings/saved values, sound, window dimensions and random helpers.
- Scalar expressions, f-strings, conditionals, loops and returns within the documented subset.
- NodeIDs catalog and compile-time string lowering.
- Native include/escape support.
- Python-to-C++ source maps and Geode CLI build/test/run forwarding.

## 9.2 Not a complete Geode port

Not yet complete: general Python runtime semantics; arbitrary Python functions/classes/imports; full Cocos2d scene graph; all Geometry Dash bindings; every Geode loader subsystem; keybinds, custom settings UI, notifications, networking, IPC, file utilities and platform APIs; automatic bindings for arbitrary third-party APIs; C++ overload resolution and template support; pointer ownership/lifetime; live reload, debugger and GUI designer.

## 9.3 Why a full port is substantial

Geode is a C++ loader and SDK with templates, game bindings and Cocos2d classes. A real Python port must solve language semantics, C++ type mapping, ownership, callback lifetime, event dispatch, wrapper compilation and ABI compatibility. Downloading source or parsing headers does not make every API safely callable from Python.

## 9.4 Roadmap

### Stage A — compiler
Expand scalar/type inference, diagnostics, source maps, local helper functions and safe data structures. Add regression fixtures.

### Stage B — Geode facade
Add ownership-aware wrappers for nodes, layers, menus, sprites, labels, buttons, text inputs and animations. Add hook/event decorators, settings UI, keybinds, notifications, resources and file access.

### Stage C — SDK bindings
Parse SDK headers using the target compile database. Map C++ primitives, enums, structs, classes, pointers and references. Generate wrappers and Python stubs. Support overloads and report unsupported templates. Compile every wrapper against the selected SDK.

### Stage D — third-party APIs
Discover public headers from Index metadata and explicit source links. Generate dependency-specific wrappers and stubs, version caches, and native linkage against official dependency packages.

### Stage E — developer experience
Add language server/autocomplete, live diagnostics, debugger, examples and integration tests against real Geode SDK releases.

## 9.5 Definition of done

A feature is complete only when it has a Python authoring API, compiler lowering, generated native code, validation/diagnostics, automated tests, documentation and a build against the intended SDK. Adding a function name to the Python namespace alone is not implementation.


For a subsystem-by-subsystem status table, see the [Geode API coverage map](geode-api-map.md). That page is the authoritative checklist for what remains before GeodePy can claim broad Geode SDK parity.
