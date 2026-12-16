# GeodePy documentation

GeodePy is a Python authoring layer and compiler toolchain for native Geometry Dash Geode mods. The final mod is a standard native `.geode` package and does not embed CPython.

> Project status: pre-alpha. The manual distinguishes implemented compiler features from planned SDK coverage. ImGui support is an optional integration through `gd-imgui-cocos`.

## Chapters

1. [Getting started](01-getting-started/index.md) — installation, project wizard and first mod.
2. [Python authoring](02-python-authoring/index.md) — metadata, supported syntax and lifecycle handlers.
3. [API reference](03-api-reference/index.md) — utilities, persistent data and mod integration APIs.
4. [Native UI](04-native-ui/index.md) — Cocos2d controls, layouts, node handles and actions.
5. [ImGui](05-imgui/index.md) — setup, immediate-mode widgets and state.
6. [Dependencies and mod APIs](06-dependencies-and-mod-apis/index.md) — Geode dependencies, optional integrations and API discovery.
7. [Build and tooling](07-build-and-tooling/index.md) — CLI, project wizard, build control center and diagnostics.
8. [SDK and compiler](08-sdk-and-compiler/index.md) — SDK scanning, compiler pipeline and architecture.
9. [Examples and roadmap](09-examples-and-roadmap/index.md) — working examples, coverage map and future work.

## Core design

- Python is the authoring language.
- Generated C++ is the runtime implementation.
- No Python runtime is embedded in the finished mod.
- Geode CLI remains responsible for SDK setup, native dependency resolution, linking and packaging.
- Unsupported syntax should produce source-located diagnostics, not be silently ignored.
- Third-party public APIs are discovered from advertised headers; private implementation is not treated as stable API.

The source documentation remains in GitHub Markdown and MkDocs configuration. The chapter-folder layout is intentionally portable to a future hosted documentation site.

---

|  | Documentation Home | [Next Page](01-getting-started/index.md) |
|:---|:---:|---:|
