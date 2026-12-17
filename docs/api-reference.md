# 3. Python API reference

All public authoring names are exported from import geodepy. Calls are compile-time DSL operations, not normal runtime Python functions.

## 3.1 Metadata fields

name, id, desc, version, developer, developers, geode, gd, repository, links, issues, incompatibilities, tags, settings, resources, early_load and api map to mod metadata. Assign literal values at module scope.

## 3.2 Lifecycle decorators

- @geodepy.on_load: exactly one required; no parameters; emitted into $on_mod(Loaded).
- @geodepy.on_menu: declares UI for one target layer. Multiple handlers are supported when they target different layer classes or page-layer IDs; declarations targeting the same target are combined.
- @geodepy.on_click: zero-argument native button/toggle callback.
- @geodepy.on_update: per-frame PlayLayer::postUpdate callback; must accept one parameter named dt.
- @geodepy.hook(class_name, method_name, ...): explicit typed C++ method hook.

## 3.3 Logging and alerts

~~~python
geodepy.log("Information")
geodepy.debug("Diagnostic detail")
geodepy.warn("Potential problem")
geodepy.error("Failure")
geodepy.alert("Title", "Message")
geodepy.alert("Title", "Message", "Close")
~~~

Messages may be literals or supported string expressions.

## 3.4 Settings and saved values

~~~python
enabled = geodepy.get_saved("enabled", False)
geodepy.set_saved("enabled", True)
volume = geodepy.get_setting("volume", 0.5)
geodepy.set_setting("volume", 0.75)
~~~

Supported values are bool, integer, float and string. Declare user-facing settings in mod metadata. Reading a setting does not create a settings UI automatically.

## 3.5 Native utility calls

~~~python
width = geodepy.window_width()
height = geodepy.window_height()
roll = geodepy.random_int(1, 100)
chance = geodepy.random_float(0.0, 1.0)
geodepy.play_sound("click")
geodepy.notify("Settings saved!", "success")
geodepy.notify("Loading...", icon="loading", duration=0)
~~~

window_width and window_height return Cocos2d view dimensions in points. mouse_x() and mouse_y() return Geode's current mouse position in Cocos2d points; set_mouse_position(x, y) updates it through the platform-aware Geode utility. random_int is inclusive at both ends. random_float returns a pseudo-random floating-point value in the requested interval. play_sound requires a literal resource name and calls the native FMOD audio engine. notify() creates a Geode toast using the SDK Notification API. Supported icons are "none", "loading", "success", "warning", "error" and "info"; duration is in seconds, and 0 keeps the notification visible until dismissed or hidden by native code.

The random helpers use the C standard pseudo-random generator. They are not cryptographically secure and do not promise reproducible sequences.

Geode utility bindings also include:

~~~python
contents = geodepy.clipboard_read()
copied = geodepy.clipboard_write("Copied from my mod")
geodepy.exit_game(save=True)
geodepy.restart_game(save=True)
~~~

Clipboard reads return an empty string when unavailable; writes return success. Game exit/restart use Geode's platform-aware game utility and save game data by default. Only call exit/restart in response to an intentional user action.

## 3.6 UI state operations

~~~python
geodepy.set_visible("status", True)
geodepy.set_scale("status", 1.2)
geodepy.set_text("status", "Ready")
geodepy.set_position("status", 0, 40)
geodepy.set_rotation("status", 15)
geodepy.set_opacity("status", 200)
geodepy.set_color("status", 255, 220, 80)
geodepy.set_enabled("launch", False)
geodepy.set_toggled("feature", True)
active = geodepy.is_toggled("feature")
geodepy.set_anchor("status", 0.5, 0.5)
geodepy.set_scale_xy("status", 1.2, 0.8)
geodepy.set_content_size("status", 120, 30)
geodepy.set_z_order("status", 4)
geodepy.set_cascade_opacity("status", True)
geodepy.remove_node("status")
~~~

The ID must be a literal string and refer to a declared UI node in the menu layer.

## 3.7 Image buttons

~~~python
geodepy.image_button("icons/action.png", on_click=callback, position=(0, 0), id="action")
~~~

The image path must be a literal relative resource path. The callback must be a top-level on_click handler.

## 3.8 Dependencies and native declarations

- Deps groups lazy dependency declarations.
- dependency.load("author.mod-id") declares any Geode mod by ID.
- include("Header.hpp") adds a native C++ include.
- cpp("...") inserts native C++ as an advanced escape hatch.

See the dependency, compiler and UI chapters for validation rules and examples.

## 3.9 Node handles

Inside a hooked layer callback, obtain a node with geodepy.node("node-id") and call its supported methods using Python attribute syntax. For example, node.set_position(x, y), node.set_visible(flag), node.set_scale(scale), node.set_text(text), and node.remove(). See the native UI chapter for the complete method list and type requirements.
Node handle getter methods include is_visible(), is_toggled(), position_x(), position_y(), scale(), rotation(), content_width(), content_height(), anchor_x(), anchor_y(), z_order() and opacity(). These return safe fallback values when the target node is missing; opacity is intended for RGBA nodes.

Node handles also support move_to/move_by, scale_to/scale_by, rotate_to/rotate_by, fade_to/fade_in/fade_out and stop_actions. Durations are expressed in seconds.
The Cocos2d action surface also includes tint_to(), blink(), jump_to() and jump_by().

Node handles also expose Cocos2d hierarchy and state operations: child_by_id(id) (direct child), child_by_id_recursive(id), child_by_tag(tag), child_at(index), child_by_index(index), query_selector(query), children_count(), get_id(), tag(), is_running(), has_ancestor(node), scale/rotation/skew component getters, cascade-state getters, add_child(child[, z_order[, tag]]), remove_child(child), remove_child_by_tag(tag), remove_child_by_id(id), insert_before(child, sibling), insert_after(child, sibling), reorder_child(child, z_order), sort_children(), cleanup(), set_user_flag(id[, enabled]) and get_user_flag(id). Transform setters include set_position_x/y, set_scale_x/y, set_rotation_x/y, set_skew_x/y, set_vertex_z, offset_position, apply_scale and ignore_anchor_point_for_position. parent() returns the parent node handle; is_ignore_anchor_point_for_position() and vertex_z() expose additional node state. RGBA and sprite-specific methods use native runtime type checks. child_by_id(id), child_by_tag(tag), child_at(index), children_count(), get_id(), tag(), is_running(), scale/rotation/skew component getters, cascade-state getters, add_child(child[, z_order[, tag]]), remove_child(child), remove_child_by_tag(tag), reorder_child(child, z_order), sort_children() and cleanup(). Transform setters include set_scale_x/y, set_rotation_x/y and set_skew_x/y. RGBA and sprite-specific methods use native runtime type checks.

## 3.10 Legacy Mod declaration

The compatibility form is still supported:

~~~python
mod = geodepy.Mod(id="author.example", name="Example", version="v1.0.0")

@mod.on_load
def on_load():
    geodepy.log("Loaded")
~~~

For new projects, prefer module-level geodepy metadata fields and @geodepy.on_load.

## 3.11 Direct dependency shorthand

~~~python
geodepy.use("author.mod-id")
geodepy.use("author.public-api", headers=["include/API.hpp"])
~~~

use() declares a required dependency and can add explicit public header includes. For version constraints and optional dependencies, prefer Deps with dependency.load declarations.

## 3.12 NodeIDs catalog

~~~python
geodepy.node_ids.PauseLayer.play_button
geodepy.node_ids.get("PauseLayer", "play-button")
geodepy.node_ids.find("checkpoint")
geodepy.node_ids.layers()
~~~

NodeIDs values are versioned data. Check the catalog version/source when targeting a different Geometry Dash or NodeIDs release.


## 3.13 Geode and Cocos2d API discovery catalog

Run geodepy apis to list GeodePy's built-in API catalog. It now includes reference entries for commonly encountered SDK types such as geode::Mod, geode::Loader, geode::EventListener, geode::CCMenuItemSpriteExtra, cocos2d::CCDirector, cocos2d::CCScene, cocos2d::CCMenu, cocos2d::CCMenuItem, cocos2d::CCMenuItemToggler, cocos2d::CCAction and cocos2d::CCScheduler.

These entries are API discovery/reference metadata, not automatically generated Python bindings. To call an SDK method that does not have a dedicated GeodePy wrapper, include its public header and use geodepy.cpp(...) with valid native C++.


### Bottom-menu circular button

The quote example template creates two circular quote buttons that share one callback: one is appended to the main menu's existing `bottom-menu`; the other is appended to PauseLayer's existing `right-button-menu`. The PauseLayer target is hooked through `customSetup()`, after its button menus have been created, and its menu layout is refreshed after insertion. The callback must be a top-level `@geodepy.on_click` handler.


## 3.14 UI parents and positioning

All declarative UI elements accept `parent`, `parent_id`, and `relative`.

- `parent="center"` (default for ordinary UI) preserves the existing centered menu and center-relative pixel coordinates.
- `parent="main-menu"` uses a dedicated interactive CCMenu overlay centered on MenuLayer. Pixel positions are center-relative; normalized positions use screen fractions from the bottom-left corner.
- `parent="bottom-menu"` attaches to the existing bottom menu. The default parent for `info_button` remains `bottom-menu`.
- `parent="custom"` attaches to a node found by `parent_id="node-id"`. For clickable elements, the custom node should be a CCMenu so it can handle menu-item touches.

Set `relative=True` to interpret position components as fractions from 0.0 to 1.0 of the selected parent's content dimensions. For `main-menu`, (0, 0) is the bottom-left and (1, 1) is the top-right of the screen.

~~~python
@geodepy.on_menu
def menu():
    geodepy.button("Settings", parent="main-menu",
                   position=(0.96, 0.94), relative=True,
                   on_click=open_settings)
    geodepy.label("Corner label", parent="main-menu",
                  position=(0.04, 0.94), relative=True)
    geodepy.info_button(text="Quote", parent="bottom-menu",
                        on_click=show_quote)
    geodepy.button("Custom", parent="custom", parent_id="my-container",
                   position=(20, 20), on_click=custom_action)
~~~

For backwards compatibility, ordinary UI elements default to `parent="center"` and `relative=False`.


## 3.15 Targeting a page layer

Every declarative UI element accepts `page_layer_id` and `page_layer_class`. `page_layer_class` selects the C++ layer class GeodePy hooks. If omitted, it defaults to `"PauseLayer"` when `page_layer_id="mainlayer"` and otherwise `"MenuLayer"`. `page_layer_id` optionally locates a page node by its Geode node ID inside that layer; if it is not found, GeodePy warns and falls back to the hooked layer instance. Existing `parent` and `parent_id` selection is then resolved inside the selected page layer.

~~~python
@geodepy.on_menu
def main_menu():
    geodepy.info_button(text="Quote", parent="bottom-menu",
                        on_click=show_quote)

@geodepy.on_menu
def pause_menu():
    geodepy.info_button(text="Quote", parent="custom",
                        parent_id="right-button-menu", page_layer_id="mainlayer",
                        on_click=show_quote)
~~~

All UI declarations in one `@geodepy.on_menu` function must use the same page-layer target because they share one generated C++ hook. Separate handlers can target separate layers. `MenuLayer` is injected from `init()`; `PauseLayer` is injected from `customSetup()` so its `right-button-menu` is already available. Other layer classes currently use an `init()` hook and must expose a compatible signature and Geode modify header in the SDK.

## 3.16 Optional mod integration

```python
deps = geodepy.Deps(optional=["author.optional-mod"])

if geodepy.is_mod_loaded("author.optional-mod"):
    geodepy.log("Optional integration is available")
```

`is_mod_loaded(mod_id)` returns a native runtime boolean from Geode's Loader. It accepts one literal Geode mod ID. This only checks whether the mod is loaded; it does not guarantee a particular node, event, or API exists.

## 3.17 ImGui immediate-mode UI

ImGui declarations are placed in a parameterless `@geodepy.on_imgui` handler. The callback is registered with `gd-imgui-cocos` and runs every frame.

| API | Native operation |
|---|---|
| `imgui_begin(title)` | `ImGui::Begin`, returns visibility/open state |
| `imgui_end()` | `ImGui::End` |
| `imgui_text(text)` | `ImGui::TextUnformatted` |
| `imgui_text_wrapped(text)` | `ImGui::TextWrapped` |
| `imgui_button(label)` | `ImGui::Button`, returns pressed state |
| `imgui_checkbox(label, local_bool)` | Checkbox editing an existing bool local |
| `imgui_slider_float(label, local_float, min, max)` | Float slider editing a numeric local |
| `imgui_slider_int(label, local_int, min, max)` | Integer slider editing an integer local |
| `imgui_separator()` | Horizontal separator |
| `imgui_same_line()` | Continue layout on the same row |
| `imgui_collapsing_header(label)` | Collapsible section header |
| `imgui_set_next_window_size(width, height)` | Set next window size |
| `imgui_progress_bar(fraction[, width, height])` | Draw a progress bar |

```python
@geodepy.on_imgui
def draw():
    if geodepy.imgui_begin("Settings"):
        geodepy.imgui_text("Runtime settings")
        enabled = geodepy.get_setting("enabled", True)
        if geodepy.imgui_checkbox("Enabled", enabled):
            geodepy.set_setting("enabled", enabled)
    geodepy.imgui_end()
```

Widget value arguments for checkboxes and sliders must be existing local variables. The compiler creates a temporary native scalar for sliders and writes a changed value back to the local. For state that must survive the next frame, read/write a Geode setting or saved value.

The first ImGui build injects the `gd-imgui-cocos` CMake dependency and includes `imgui-cocos.hpp`. The CMake cache variable `GEODEPY_IMGUI_COCOS_REF` defaults to `main`; pin it to a tested commit for reproducible release builds. ImGui is an external CMake dependency, not part of the base Geode SDK.


`is_mod_installed(mod_id)` checks `Loader::isModInstalled`, while `is_mod_loaded(mod_id)` checks `Loader::isModLoaded`. An installed mod may be disabled or fail to load, so use the loaded check before accessing runtime APIs.


## 3.18 Keybind settings

Declare a Geode keybind setting and attach a callback:

~~~python
geodepy.settings = [
    {"id": "toggle-panel", "type": "keybind", "name": "Toggle panel",
     "default": "Ctrl+Shift+P", "category": "universal"}
]

@geodepy.on_keybind("toggle-panel")
def toggle_panel():
    geodepy.log("Shortcut pressed")
~~~

The setting appears in Geode's mod settings and is user-rebindable. The callback runs on key-down and ignores repeat events. It requires a matching keybind setting declaration.

## 3.19 Lazy pages

~~~python
@geodepy.page("settings")
def settings_page():
    geodepy.label("Settings", position=(0, 60))
    geodepy.button("Close", position=(0, -60), on_click=close_settings)

@geodepy.on_click
def open_settings():
    geodepy.open_page("settings")

@geodepy.on_click
def close_settings():
    geodepy.close_page("settings")
~~~

Each page is compiled as a separate Cocos2d `CCLayer`. It is instantiated only when `open_page` is called. Repeated opens reuse the existing instance; `close_page` removes it, so a later open builds a fresh instance. Page functions support declarative UI controls and `center` or `main-menu` parents.


## Native Geode UI construction

```python
panel = geodepy.nine_slice("GJ_square01.png", 420, 300, 18)
search = geodepy.text_input(320, "Search")
results = geodepy.scroll_layer(420, 200)
spinner = geodepy.loading_spinner()
panel.add_child(search)
panel.add_child(results)
results.add_scroll_child(spinner)
search.set_filter("abcdefghijklmnopqrstuvwxyz0123456789-_.")
search.set_max_char_count(80)
search.focus()
geodepy.open_url("https://docs.geode-sdk.org/")
```

These helpers generate native Geode SDK UI objects. They do not introduce a Python runtime into the built mod.


## Asynchronous web requests

```python
@geodepy.on_web_response
def received(body, status):
    if status == 200:
        geodepy.log(body)

@geodepy.on_click
def refresh():
    geodepy.web_get("https://example.com/data.json", received)
```

The callback runs on Geode's main thread after the asynchronous request completes. Check the HTTP status and validate the body before using it.


## 3.17 Configured asynchronous HTTP

Use `web_request_ex` when a request needs headers, URL query parameters, a timeout, progress updates, or cancellation.

```python
@geodepy.on_web_response
def received(body, status):
    if status == 200:
        geodepy.log(body)

@geodepy.on_web_progress
def progress(download_percent, upload_percent):
    # -1 means that the transfer total is not known.
    geodepy.log(download_percent)

@geodepy.on_click
def refresh():
    geodepy.web_request_ex(
        "profile-fetch", "GET", "https://example.com/profile", "",
        {"Accept": "application/json"},
        {"page": "1", "sort": "recent"},
        15.0, received, progress
    )

@geodepy.on_click
def cancel_refresh():
    geodepy.cancel_web_request("profile-fetch")
```

The request ID must be a non-empty literal string and is the cancellation key. HTTP method, header names, parameter names, and dictionary keys are compile-time literals. Header values must be strings. Query parameter values may be strings or supported numeric values. Timeout is in seconds. A progress callback receives download and upload percentages; either value is -1 when the transfer total is unknown. The progress callback may be omitted or passed as `None` to disable progress notifications. Cancelling a completed or unknown request ID is a no-op. Reusing an ID replaces and cancels the previous task with that ID.


## 3.18 Confirmation popups

`confirm` opens a native Geode quick popup. Its callback receives `True` when the confirm button is selected and `False` for cancel.

```python
@geodepy.on_confirm
def delete_choice(accepted):
    if accepted:
        geodepy.log("User confirmed deletion")

@geodepy.on_click
def ask_to_delete():
    geodepy.confirm(
        "Delete save?",
        "This action cannot be undone.",
        delete_choice,
        "Delete",
        "Keep"
    )
```

The two button labels are optional literal strings. GeodePy uses Geode's `createQuickPopup`; it does not yet expose custom `geode::Popup` subclasses or every specialized Geode popup.

## 3.19 Native file picker

```python
@geodepy.on_file_picked
def selected(path, did_select):
    if did_select:
        geodepy.log("Selected: " + path)
    else:
        geodepy.log("Picker cancelled or failed")

@geodepy.on_click
def browse():
    geodepy.pick_file(selected, "open")  # open, save, or folder
```

The callback receives the selected path and a boolean. Cancelling the dialog or a picker error produces an empty path and `False`. The current API exposes one selection per picker invocation and does not yet provide extension filters or multi-select.


## 3.20 Layout helpers and extended Cocos actions

Node handles expose layout helpers that use Geode's layout system. The node must be a container with children.

```python
panel = geodepy.container()
panel.set_row_layout(10, True)       # gap, grow cross-axis
panel.update_layout()
panel.set_column_layout(8, False)
```

`set_row_layout(gap, grow_cross_axis)` and `set_column_layout(gap, grow_cross_axis)` create a Geode RowLayout or ColumnLayout, apply it to the node, and update child positions. `update_layout()` reapplies the current layout after adding or removing children.

Node handles also support `set_skew(x, y)` and `set_tag(tag)`. Eased actions are available as `move_to_eased(duration, x, y, rate)`, `scale_to_eased(duration, scale, rate)`, `fade_to_eased(duration, opacity, rate)`, and `rotate_to_eased(duration, degrees, rate)`. These use Cocos2d's CCEaseInOut wrapper around the corresponding interval action. Existing non-eased actions remain available.


## 3.21 Keyboard and focus events

Use `@geodepy.on_keyboard` for Geode's global keyboard input event. It receives the Cocos key code, an action value, and modifier bits.

```python
@geodepy.on_keyboard
def keyboard(key, action, modifiers):
    # action: 0 = press, 1 = release, 2 = repeat
    geodepy.log(key)
```

The callback is registered for the mod lifetime and returns `ListenerResult::Propagate`, so Geode and the game continue processing the event. It observes global keyboard input; it does not consume keys or filter them by focused node. For TextInput focus changes, attach a dedicated callback:

```python
@geodepy.on_text_focus
def search_focus_changed(focused):
    if focused:
        geodepy.log("Search field focused")

@geodepy.on_click
def create_search():
    field = geodepy.text_input(240, "Search")
    field.set_focus_callback(search_focus_changed)
```

Controller input can currently be configured through Geode keybind settings and handled with `@geodepy.on_keybind`; a separate raw controller-event callback is not exposed yet. The keyboard callback reports the SDK's key/action/modifier values as integers rather than converting them into Python enums.


## 3.22 Mutable JSON objects and arrays

GeodePy uses Geode's `matjson::Value` type for native JSON values.

```python
data = geodepy.json_object()
items = geodepy.json_array()

geodepy.json_set_string(data, "name", "GeodePy")
geodepy.json_set_int(data, "version", 2)
geodepy.json_set_number(data, "progress", 0.75)
geodepy.json_set_bool(data, "enabled", True)
geodepy.json_set(data, "items", items)

geodepy.json_push(items, "first")
geodepy.json_push(items, 2)

nested = geodepy.json_get_value(data, "items")
first = geodepy.json_value_at(nested, 0)
text = geodepy.json_dump(data)
```

The setter functions mutate the native object in place. Object keys must be literal strings. `json_get_value` returns a nested object value, and `json_value_at` returns a nested array value or a null JSON value when the index is out of range. Existing typed getters and `json_size` remain available. Full Python-style iteration over object keys and arbitrary JSON arrays is not implemented yet; use `range(geodepy.json_size(array))` with `json_value_at` for array traversal.

## 3.23 Audio and resource loading

```python
geodepy.preload_sound("click.ogg")
geodepy.preload_music("menu.mp3")
geodepy.play_music("menu.mp3", True, 0.5, 0)
geodepy.stop_music(0)
geodepy.set_music_volume(0.6)
geodepy.set_sound_volume(0.8)

geodepy.load_sprite_sheet("sprites.plist")
icon = geodepy.sprite_file("icons/tool.png")
```

Audio calls use Geometry Dash's FMODAudioEngine. Resource paths must be literal strings so the compiler can validate the generated calls. `load_sprite_sheet` loads a Cocos2d plist and its associated texture into the sprite-frame cache; `sprite_file` creates a sprite directly from an image path. These APIs do not package assets automatically: include the files in your mod resources and reference their runtime paths.


## 3.24 Geode game and scene event listeners

Register for the built-in Geode game lifecycle events with `@geodepy.on_game_event`.

```python
@geodepy.on_game_event("ModsLoaded")
def all_mods_loaded():
    geodepy.log("All mods have finished loading")

@geodepy.on_game_event("Exiting")
def game_exiting():
    geodepy.log("Game is shutting down")
```

Supported event names are `Loaded`, `Exiting`, `ModsLoaded`, `TexturesUnloaded`, and `TexturesLoaded`. These use Geode's native `$on_game` event mechanism.

Use `@geodepy.on_scene_change` for Geode's `SceneEvent`, which fires immediately before the game switches scenes:

```python
@geodepy.on_scene_change
def before_scene_switch():
    geodepy.log("Scene transition requested")
```

The current scene-change callback is a notification-only callback; it does not yet expose the incoming `CCScene*` as a Python value. All listeners are retained for the mod lifetime and return `ListenerResult::Propagate`, so they do not block normal game processing.


### Markdown popup variant

For longer formatted content, use `markdown_popup`. It uses Geode's native `MDPopup` and supports Markdown rendering:

```python
@geodepy.on_confirm
def choice(accepted):
    geodepy.log(accepted)

@geodepy.on_click
def show_help():
    geodepy.markdown_popup(
        "Help",
        "## Controls\nUse **WASD** to move.",
        choice,
        "Got it",
        "Close"
    )
```

## 3.25 More Cocos2d actions and node controls

Additional node methods include:

- `fade_in(duration)` and `fade_out(duration)`.
- `move_by_eased(duration, dx, dy, rate)`.
- `rotate_by_eased(duration, degrees, rate)`.
- `tint_to_eased(duration, red, green, blue, rate)`.
- `set_flip(horizontal, vertical)` for sprite nodes.
- `set_cascade_color(enabled)` for RGBA nodes.

The eased actions wrap Cocos2d interval actions in `CCEaseInOut`. Sprite and RGBA-specific controls use runtime type checks; they safely do nothing when the target node is not the required type.

---

| [Prev Page](03-api-reference/03-mod-integrations.md) | 3.4 - Complete API Catalog | [Next Page](04-native-ui/index.md) |
|:---|:---:|---:|


## Mod icons and image assets

Put PNG images in your project's `resources/` folder. Set the mod's in-game icon at the top of `main.py`:

```python
geodepy.icon = "resources/icon.png"
```

GeodePy copies that image to the Geode-standard `logo.png` when you build. Images used by your code are registered in `mod.json` automatically, so you do not need to edit the resources list manually. Both paths below work:

```python
@geodepy.on_menu
def menu():
    geodepy.sprite("resources/icon.png", position=(0, 40))
    geodepy.image_button("resources/button.png", on_click=pressed)

@geodepy.on_click
def pressed():
    icon = geodepy.sprite_file("resources/icon.png")
    icon.set_scale(0.8)
```

Use PNG files for sprite assets. Paths may include the `resources/` prefix or be relative to that folder. GeodePy adds Geode's mod-specific sprite prefix when generating native C++.
