# Geode API coverage map

This page maps the major Geode/Cocos2d/game-development areas to the current GeodePy surface. Status describes the Python-facing compiler, not whether the underlying C++ API exists in Geode.

Legend:
- **Implemented** — a Python declaration/helper lowers to native C++ and has tests.
- **Partial** — a limited subset exists; substantial API coverage remains.
- **Discovery** — symbols can be inspected/indexed, but are not callable through a general Python binding.
- **Not implemented** — no high-level Python wrapper yet.

## Loader and mod lifecycle

| Geode area | Status | Current GeodePy surface | Remaining work |
|---|---|---|---|
| Mod load callback | Implemented | on_load -> $on_mod(Loaded) | Multiple lifecycle stages and unload semantics |
| Native hooks | Partial | Typed hook decorator and on_update | Automatic signatures, hook ordering, target validation |
| Event system | Not implemented | None | Event subscriptions, priorities, cancellation and lifetimes |
| Mod metadata | Partial | Literal manifest fields merged into mod.json | Full schema validation and version-aware migration |
| Dependencies | Partial | Arbitrary IDs, Index resolution, source discovery | Version graph, conflict diagnostics, full API wrappers |
| Logging | Implemented | log/debug/warn/error | Structured fields, category filters, runtime settings |
| Saved values | Partial | Scalar get_saved/set_saved | Arrays, objects, migrations and serialization |
| Mod settings | Partial | Scalar setting reads/writes | Typed setting schema, custom settings UI and callbacks |
| Resources | Partial | Project sprites and includes | Full resource types, custom assets, atlas handling and runtime resource APIs |
| Loader configuration | Not implemented | Geode CLI passthrough only | Python wrappers for loader configuration APIs |
| Optional mod availability | Implemented | is_mod_loaded(mod_id) -> Loader::isModLoaded | Per-integration capability checks and wrappers |
| Immediate-mode UI | Partial | @on_imgui and focused gd-imgui-cocos widgets | Full ImGui widget coverage, state helpers and platform verification |
| Mod UI framework | Not implemented | None | Native mod settings panels, popup/navigation and UI extension APIs |

## Cocos2d and Geometry Dash UI

| Area | Status | Current GeodePy surface | Remaining work |
|---|---|---|---|
| CCNode basics | Partial | Node handles, transforms, visibility, opacity, color, z-order, removal | Full node property and action coverage |
| CCMenu | Partial | Main-menu generated menu and items | Arbitrary menu trees and touch handling |
| Buttons | Partial | Text and sprite-backed buttons, toggles | Button states, custom textures, selectors and advanced options |
| Labels | Partial | CCLabelBMFont | Other font types, alignment, wrapping and rich text |
| Sprites | Partial | Resource-backed CCSprite | Sprite frames, texture caching and animation |
| Text input | Not implemented | None | CCTextInputNode wrapper and focus/keyboard lifecycle |
| Scroll views | Not implemented | None | Scroll containers, clipping and delegates |
| Tables/lists | Not implemented | None | Reusable cells, data sources and selection callbacks |
| Actions/animation | Not implemented | None | Cocos2d action objects, sequences and safe callback ownership |
| Draw nodes | Not implemented | None | Primitive drawing, paths and custom rendering |
| Layout | Not implemented | Fixed coordinates only | Anchors, constraints, responsive and nested layouts |

## Gameplay and game bindings

| Area | Status | Current GeodePy surface | Remaining work |
|---|---|---|---|
| PlayLayer | Partial | Generic typed hooks and on_update | Player, level, attempt and state wrappers |
| Editor UI | Discovery | NodeIDs catalog and generic hooks | Editor-specific object and tool APIs |
| GameManager | Discovery | Header/API scanners | Python-facing state and progression API |
| PlayerObject | Discovery | Header/API scanners | Movement/state wrappers and safe object handles |
| GameObject | Discovery | Header/API scanners | Typed object access and trigger APIs |
| Level data | Discovery | Header/API scanners | Level model, serialization and metadata wrappers |
| Input/keybinds | Not implemented | None | Keyboard/controller bindings and Geode keybind settings |
| Level events | Not implemented | None | Start, death, checkpoint, completion and reset decorators |
| Rendering | Not implemented | Cocos node primitives only | Render hooks, shaders and render-state APIs |
| Audio | Partial | Play sound effect helper | Music channels, volume, looping, pause/resume and sound handles |

## Platform and services

| Area | Status | Remaining work |
|---|---|---|
| Filesystem | Not implemented | Safe mod data paths, read/write and serialization |
| Networking | Not implemented | HTTP, WebSocket, async lifecycle and cancellation |
| IPC | Not implemented | Inter-mod communication and message schemas |
| Notifications | Not implemented | Native notifications and user interaction |
| Browser/links | Not implemented | Cross-platform URL opening |
| Clipboard | Not implemented | Platform abstraction and permissions |
| Localization | Not implemented | Translation catalogs and runtime locale lookup |
| Platform APIs | Not implemented | Windows, Android, macOS and iOS abstraction layers |

## Toolchain and API introspection

| Area | Status | Current GeodePy surface | Remaining work |
|---|---|---|---|
| Geode CLI | Implemented | Build/test/run and command passthrough | Better structured diagnostics |
| Geode SDK scan | Partial | Regex scan and whole-SDK Clang AST scan | Compile database integration and incremental cache |
| Dependency source discovery | Partial | Index + Geode page + source repository | More hosting providers and authenticated/private source support |
| C++ symbol parsing | Partial | Clang declarations and JSON export | Full type graph, templates, overload sets and source locations |
| Python bindings | Not implemented | No universal generated binding layer yet | Wrapper generator, type conversions and ownership runtime |
| IDE integration | Not implemented | Source maps and generated C++ | Language server, completion and diagnostics |
| Debugger/live reload | Not implemented | None | Native debugger integration and safe module reload |

## Requirements for claiming a subsystem complete

A subsystem is complete only when the Python API has:
1. documented signatures and examples;
2. a defined type and ownership model;
3. compiler validation and native lowering;
4. null/error handling and callback lifetime guarantees;
5. tests for emitted code and negative cases;
6. a native build against a supported Geode SDK;
7. compatibility notes for Geode and Geometry Dash versions.

This matrix is intentionally conservative. It is better to identify a missing wrapper than to imply a C++ API is already safely callable from Python.
