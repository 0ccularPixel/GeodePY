# GeodePy examples

Every example is Python-authored source that GeodePy compiles into a native Geode mod. The examples are reference projects, not standalone .geode packages: compile them inside a Geode project containing `mod.json` and `CMakeLists.txt`.

| Example | Demonstrates |
|---|---|
| `hello` | Mod metadata, load callback and logging |
| `menu_buttons` | Main-menu controls, toggles, callbacks and UI state |
| `gameplay_basics` | Per-frame update, delta time and persistent values |
| `gameplay_hook` | Typed native PlayLayer hooks |
| `node_handles` | Python-style Cocos2d node handles and actions |
| `qol_toolkit` | User settings, saved data, toggles and alerts |
| `mod_integrations` | Optional dependencies and runtime loaded-mod checks |
| `imgui_overlay` | Dear ImGui windows, widgets and persistent settings |
| `imgui_extended_controls` | Search hints, selectable rows, radio groups, color editing and scoped UI states |
| `index_switcher` | Register multiple Geode API origins and switch the active request source |
| `shatter_index_shell` | White rounded, list-first Shatter-style UI with search, index selector and scrollable results |
| `pages_and_keybinds` | Lazy Cocos2d page layers and user-rebindable Geode keybinds |

## ImGui example requirements

The `imgui_overlay` example uses the `@geodepy.on_imgui` lifecycle and the `gd-imgui-cocos` CMake integration. GeodePy adds the package to the project's CMake configuration when it compiles an ImGui callback. The first native configure/build downloads the dependency, so it requires network access.

The ImGui draw callback runs every frame. Keep it lightweight; use Geode settings or saved values for persistent state rather than relying on ordinary local variables to persist between frames.

## Build an example

1. Create a project with `geodepy new` and choose the matching template, or create a standard Geode project.
2. Copy the example's `main.py` into that project.
3. Run `geodepy build .`.

For the ImGui example, use the `imgui` project template or copy the ImGui-specific CMake integration from the generated project.


The `shatter_index_shell` example is a UI scaffold: its rows and reload/link actions are placeholders. Connect it to your chosen index API and replace the demonstration rows with parsed results. It uses the expanded ImGui input, combo, child-region, vector-style and palette APIs.
