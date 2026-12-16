# 4.2 Node handles

Inside a supported hooked callback, geodepy.node("node-id") creates a native CCNode handle. Supported methods include position, scale, visibility, rotation, opacity, tint, anchor, content size, z-order, text updates, removal and action control.

~~~python
@geodepy.on_click
def move_status():
    status = geodepy.node("status")
    status.set_position(20, 40)
    status.set_scale(1.2)
    status.set_visible(True)
    status.move_to(0.25, 100, 40)
~~~

Read-only getters are also available:

~~~python
x = status.position_x()
y = status.position_y()
width = status.content_width()
height = status.content_height()
angle = status.rotation()
scale = status.scale()
visible = status.is_visible()
depth = status.z_order()
anchor_x = status.anchor_x()
alpha = status.opacity()
~~~

content_width/content_height return the node's size in Cocos2d points. anchor_x/anchor_y return normalized anchor coordinates. opacity is for RGBA nodes. If the node ID is missing, numeric getters return safe fallback values and boolean getters return False.

Node IDs should be checked against the target game version and actual scene hierarchy. A valid ID in the catalog may still be absent from a particular runtime scene or modified by another mod.

## Creating native Geode UI nodes at runtime

~~~python
@geodepy.on_click
def build_panel():
    panel = geodepy.nine_slice("GJ_square01.png", 420, 300, 18)
    search = geodepy.text_input(320, "Search mods")
    results = geodepy.scroll_layer(420, 200)
    loading = geodepy.loading_spinner(28)

    panel.set_position(0, 0)
    panel.add_child(search)
    panel.add_child(results)
    panel.add_child(loading)

    search.set_filter("abcdefghijklmnopqrstuvwxyz0123456789-_.")
    search.set_max_char_count(80)
    search.focus()

    results.add_scroll_child(loading)
    results.scroll_to_top()
~~~

Factories: `nine_slice(frame, width, height, inset=16)`, `text_input(width, placeholder="")`, `scroll_layer(width, height)` and `loading_spinner(size=32)`. Handles support Cocos2d transforms and `add_child(child)`. TextInput handles support `set_string`, `get_string`, `set_filter`, `set_max_char_count`, `focus` and `unfocus`. ScrollLayer handles support `add_scroll_child`, `scroll_to_top`, `scroll_to_from_top` and `enable_scroll_wheel`. NineSlice handles support `set_repeat_center`.

This is an initial UI construction surface, not a complete wrapper for every TextInput event, ScrollLayer layout or NineSlice property. Use the SDK header directly for unwrapped members.


Additional TextInput methods: `set_placeholder`, `set_label`, `set_enabled`, `set_numeric_mode`, `set_multiline`, `set_wrap`, `set_password_mode`, `set_display_emojis`, `set_font_scale` and `set_placeholder_scale`.

Additional ScrollLayer methods: `enable_touch_clipping`, `enable_scroll_clipping`, `set_stealing_touches` and `set_cancel_touch_limit`.

NineSlice also supports `set_scale_multiplier`. These are thin wrappers around the corresponding Geode 6.1.0 methods; consult the SDK header for parameter semantics and platform-specific behavior.


For dynamic catalogue rows, create ordinary containers, labels and sprite nodes inside callbacks:

~~~python
row = geodepy.container()
title = geodepy.label_node("Example Mod")
icon = geodepy.sprite_node("mod-icon.png")
row.add_child(icon)
row.add_child(title)
~~~

`label_node(text, font="bigFont.fnt")` creates a bitmap-font label, `sprite_node(frame)` creates a sprite from a loaded frame, and `container()` creates a plain Cocos2d node. These are useful for building rows dynamically rather than declaring a fixed list at compile time.


ScrollLayer list helpers:

~~~python
results = geodepy.scroll_layer(420, 240)
results.set_default_list_layout(4)
results.set_scroll_content_size(420, 900)
results.add_scroll_child(row)
~~~

`add_scroll_child` adds a row to the ScrollLayer's actual content layer, rather than directly to the clipping viewport. `set_default_list_layout(gap)` uses Geode's built-in `createDefaultListLayout` helper, and `set_scroll_content_size(width, height)` sets the scrollable content extent.


## TextInput change callbacks and scene lookups

~~~python
@geodepy.on_text_change
def search_changed(value):
    results = geodepy.scene_node("search-results")
    results.remove_all_children()

@geodepy.on_click
def create_search():
    search = geodepy.text_input(300, "Search mods")
    search.set_id("search-field")
    search.set_callback(search_changed)
~~~

`set_callback(handler)` connects a TextInput to a top-level `@geodepy.on_text_change` function. The handler receives the new text as a string and runs on the main thread. `set_enter_callback(handler)` uses the same handler signature but runs when the user presses Enter. Both callbacks receive the current input string. `scene_node(id)` finds an ID in the current running scene, allowing static event callbacks to update nodes created elsewhere. Node handles also support `set_id(id)` and `remove_all_children()`.

## JSON parsing and data access

GeodePy exposes a small typed layer over Geode's `matjson::Value`. It is useful for decoding HTTP responses, mod metadata and configuration files without writing C++:

~~~python
response = geodepy.json_parse(body)
if geodepy.json_has(response, "success"):
    success = geodepy.json_get_bool(response, "success", False)
    message = geodepy.json_get_string(response, "message", "No message")
    count = geodepy.json_get_int(response, "count", 0)

items = geodepy.json_parse('["alpha", "beta", "gamma"]')
item_count = geodepy.json_size(items)
first_item = geodepy.json_string_at(items, 0, "missing")
formatted = geodepy.json_dump(response, 2)
~~~

Available helpers: `json_parse(source)`, `json_get_string(value, key, default)`, `json_get_int(...)`, `json_get_number(...)`, `json_get_bool(...)`, `json_has(value, key)`, `json_size(value)`, `json_string_at(value, index, default)` and `json_dump(value, indentation=2)`.

The getters are intentionally typed and return the supplied default when a key is absent or has the wrong type. Keys must be literal strings so the compiler can validate and safely lower the call. `json_size` works for arrays and objects; `json_string_at` reads string array entries only. This is an initial read-oriented API: nested object handles, object iteration, JSON mutation and typed serialization are still planned. Parsing errors currently produce an empty object; use `geodepy.cpp()` with `matjson::Value::parse` if your mod needs detailed parse diagnostics.

## Mod-private file storage

`read_file(path, default="")` and `write_file(path, contents)` operate relative to the mod's private Geode save directory:

~~~python
config = geodepy.read_file("settings.json", "{}")
settings = geodepy.json_parse(config)
volume = geodepy.json_get_number(settings, "volume", 0.8)

updated = geodepy.write_file(
    "settings.json",
    '{"volume": 0.8}'
)
if updated:
    geodepy.notify("Settings saved", "success")
~~~

Paths are intended to be relative filenames inside the mod's save directory. `read_file` returns the default when reading fails; `write_file` returns whether Geode's write operation succeeded. These wrappers do not create missing parent directories, provide binary I/O, or expose arbitrary filesystem access. Keep user-controlled paths validated by your own mod before passing them to file helpers.

---

| [Prev Page](01-controls-and-layout.md) | 4.2 - Node Handles | [Next Page](03-actions.md) |
|:---|:---:|---:|
