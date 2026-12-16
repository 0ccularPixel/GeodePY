# 1.2 Project wizard and templates

Run the interactive project creator:

~~~powershell
geodepy new
~~~

Use the arrow keys to select a starter and Enter to confirm. The wizard asks for the project path, mod name, Geode ID, developer, description and target versions.

Templates include:

- **empty** — minimum Python entrypoint.
- **structured** — organised metadata and lifecycle skeleton.
- **button** — quote buttons on the main menu and pause menu.
- **qol** — settings, saved values, toggles and alerts.
- **integration** — optional dependency and loaded-mod checks.
- **gameplay** — per-frame callback and typed PlayLayer hook.
- **imgui** — Dear ImGui overlay using gd-imgui-cocos.
- **pages** — lazy native Cocos2d pages and user-rebindable Geode keybinds.

The same templates are available through init with --template. Existing project files are never overwritten.

---

| [Prev Page](01-installation.md) | 1.2 - Project Wizard | [Next Page](03-first-mod.md) |
|:---|:---:|---:|
