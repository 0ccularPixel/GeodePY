# 4.2 Node handles

Inside a supported hooked callback, geodepy.node("node-id") creates a native CCNode handle. The handle exposes Cocos2d transforms, state getters, child lookup and management, actions, layout, and type-checked Geode UI operations. geodepy.scene_node("node-id") returns a handle found in the currently running scene.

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
tag = status.tag()
identifier = status.get_id()
child_count = status.children_count()
running = status.is_running()
scale_x = status.scale_x()
scale_y = status.scale_y()
rotation_x = status.rotation_x()
rotation_y = status.rotation_y()
skew_x = status.skew_x()
cascade_opacity = status.is_cascade_opacity_enabled()
~~~

content_width/content_height return the node's size in Cocos2d points. anchor_x/anchor_y return normalized anchor coordinates. opacity() and cascade-state getters safely check whether the target supports CCNodeRGBA. If the node ID is missing, numeric getters return safe fallback values and boolean getters return False. get_id() returns an empty string when the node is missing.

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

## Child lookup and hierarchy operations

Node handles can query and modify the Cocos2d node tree:

~~~python
parent = geodepy.node("content-root")
first = parent.child_at(0)
named = parent.child_by_id("result-row")
tagged = parent.child_by_tag(42)

parent.add_child(named, 3, 42)
parent.reorder_child(first, 5)
parent.remove_child(tagged)
parent.remove_child_by_tag(42)
parent.sort_children()
parent.remove_all_children()
~~~

child_at(index), child_by_index(index), child_by_id(id), child_by_id_recursive(id), child_by_tag(tag) and query_selector(query) return another node handle, so the result can be inspected or modified using the same API. child_by_id checks direct children; child_by_id_recursive searches descendants. child_by_index uses Geode's bounds-checked index helper. add_child(child[, z_order[, tag]]) accepts one to three arguments. remove_child and remove_child_by_tag remove with cleanup enabled. children_count, tag, get_id and is_running expose common node state. has_ancestor(node) checks whether the supplied node is an ancestor. remove_child_by_id(id) removes a child by Geode string ID. insert_before(child, sibling) and insert_after(child, sibling) use Geode's child-order helpers. set_user_flag(id[, enabled]) and get_user_flag(id) expose CCNode user flags.

Additional transform methods include set_position_x, set_position_y, set_scale_x, set_scale_y, set_rotation_x, set_rotation_y, set_skew_x, set_skew_y, set_vertex_z, offset_position, apply_scale and ignore_anchor_point_for_position. The parent() getter returns the parent node as another handle; vertex_z() and is_ignore_anchor_point_for_position() expose related state. RGBA-only operations (set_opacity, set_color, set_cascade_opacity, set_cascade_color) and sprite flipping use runtime type checks; unsupported node types are left unchanged.

This remains a deliberately selected subset of Cocos2d/Geode SDK methods, not a complete wrapper for every SDK member. Use the SDK header directly for unwrapped members.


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


## Extended node inspection and controls

Node handles also provide type-safe checks and convenience operations:

- Type checks: `is_sprite()`, `is_label()`, `is_text_input()`, `is_scroll_layer()`, `is_menu_item()`, and `is_nine_slice()`.
- State: `is_enabled()`, `get_child_count()`, and RGB channel getters `color_red()`, `color_green()`, and `color_blue()`.
- Sprite and label operations: `set_flip_x(bool)`, `set_flip_y(bool)`, `set_sprite_frame(frame)`, and `set_label_text(text)`.
- Toggle and text input: `set_toggled(bool)` and `set_font_scale(scale)`.
- Eased actions: `scale_by_eased(duration, factor, rate)`, `fade_in_eased(duration, rate)`, and `fade_out_eased(duration, rate)`.

Type-specific methods safely check the native node type before calling the Geode/Cocos2d API. A method on the wrong node type becomes a no-op or returns a safe default rather than blindly casting the node.


### TextInput and ScrollLayer configuration

The node handle also exposes the remaining common Geode widget configuration methods:

- TextInput: `set_placeholder(text)`, `set_label(text)`, `set_numeric_mode(enabled)`, `set_multiline(enabled)`, `set_wrap(enabled)`, `set_password_mode(enabled)`, `set_display_emojis(enabled)`, `set_placeholder_scale(scale)`, and the matching inspection methods `is_numeric()`, `is_multiline()`, `is_wrap()`, `is_password_mode()`, `font_scale()`, `placeholder_scale()`, and `max_char_count()`.
- Geode Button: `set_scale_multiplier(multiplier)`.
- ScrollLayer: `enable_touch_clipping(enabled)`, `enable_scroll_clipping(enabled)`, `set_stealing_touches(enabled)`, and `set_cancel_touch_limit(limit)`.

Each operation checks the concrete native type at runtime. Calling a TextInput method on a sprite, for example, does nothing safely.


TextInput styling is also exposed through `set_text_color(r, g, b, a)`, `set_placeholder_color(r, g, b, a)`, `set_caret_color(r, g, b, a)`, `set_selection_color(r, g, b, a)`, `set_padding(x, y)`, `set_caret_width(width)`, `set_alignment("left" | "center" | "right" | "justify")`, `set_common_filter(name)`, and `hide_background()`. Common filter names cover the full Geode `CommonFilter` enum: `none`, `uint`, `lowercase`, `uppercase`, `latin`, `cyrillic`, `greek`, `emoji`, `hex`, `hyphen`, `dot`, `underscore`, `space`, `plus`, `slash`, `equals`, `printable`, `printable_ext`, `int`, `ufloat`, `float`, `alphabetic`, `alphanumeric`, `id`, `name`, `base64_normal`, `base64_url`, `text`, `text_emojis`, and `any`.


Additional ScrollLayer inspection is available with `scroll_from_top()`, `cancel_touch_limit()`, `is_stealing_touches()`, `has_touch_clipping()`, `has_scroll_clipping()`, and `get_stencil()`; `set_stencil(node)` assigns a clipping stencil. TextInput overflow behaviour can be set with `set_overflow_mode("clip" | "scale")`, and the active character filter can be read with `get_filter()`.

 
### Additional core Cocos2d bindings

The node handle also exposes:

- Ordering and geometry inspection: `order_of_arrival()`, `scaled_content_width()`, `scaled_content_height()`, `anchor_point_in_points_x()`, and `anchor_point_in_points_y()`.
- Ordering mutation: `set_order_of_arrival(value)`.
- Sprite state: `is_flip_x()` and `is_flip_y()`.
- Menu item state: `is_selected()`.
- Bitmap-font label layout: `set_label_alignment("left" | "center" | "right")`, `set_label_width(width)`, and `set_line_break_without_space(enabled)`.
- Keyed node user objects: `set_user_object(key, node)` and `get_user_object(key)`.

These methods are runtime-type-checked where they depend on a specific node subclass. The keyed user-object helpers are intended for storing other Cocos2d nodes, not arbitrary Python values.

 
### Native Geode SliderNode

Create a native Geometry Dash-style slider with:

- `geodepy.slider_node(minimum, maximum, value, callback, alt=False)`
- The callback must be decorated with `@geodepy.on_slider_change` and accept one numeric value.
- Read values with `slider_min()`, `slider_max()`, `slider_value()`, `slider_percent()`, and `slider_snap_step()`.
- Configure values with `set_slider_min(value)`, `set_slider_max(value)`, `set_slider_value(value)`, `set_slider_percent(value)`, and `set_slider_snap_step(value)`.
- Configure interaction with `set_slider_enabled(enabled)`, `set_slider_read_only(enabled)`, and `set_slider_bypass(enabled)`.
- Inspect interaction with `slider_is_enabled()`, `slider_is_read_only()`, and `slider_has_bypass()`.

The factory uses Geode's built-in slider visual style. The optional `alt` flag selects the alternative style.

 
### CCLayer input configuration

When a node handle refers to a CCLayer-derived object, these layer-specific helpers are available:

- Enable/disable input: `set_touch_enabled(bool)`, `set_keyboard_enabled(bool)`, `set_mouse_enabled(bool)`, `set_keypad_enabled(bool)`, and `set_accelerometer_enabled(bool)`.
- Inspect input state: `touch_enabled()`, `keyboard_enabled()`, `mouse_enabled()`, `keypad_enabled()`, and `accelerometer_enabled()`.
- Configure dispatch: `set_touch_priority(priority)` and `set_accelerometer_interval(seconds)`.
- Read dispatch priority: `touch_priority()`.

All calls dynamically check for CCLayer before invoking the native method.

 
### NineSlice theme controls

For nodes created with geodepy.nine_slice(), use:

- `set_inset_top(value)`, `set_inset_right(value)`, `set_inset_bottom(value)`, and `set_inset_left(value)`.
- `inset_top()`, `inset_right()`, `inset_bottom()`, and `inset_left()`.
- `set_nine_slice_scale_multiplier(value)` and `nine_slice_scale_multiplier()`.
- `set_repeat_center(enabled)` and `repeat_center()`.

These map to Geode's NineSlice methods and are runtime-type-checked.

 
TextInput cursor and selection helpers:

- `set_cursor_pos(position)` and `cursor_pos()` control and inspect the caret position.
- `set_selection(start, end)` selects a text range.
- `selected_text()` returns the currently selected text as a Python string.
- `is_focused()` reports whether the TextInput currently has keyboard focus.

 
SliderNode can also synchronise its displayed value with existing controls:

- `link_text_input(text_input, precision)` and `unlink_text_input()`.
- `link_label(label, precision)` and `unlink_label()`.
- `set_text_input_precision(value)`, `text_input_precision()`.
- `set_label_precision(value)`, `label_precision()`.
- `set_slider_touch_priority(value)`, `slider_touch_priority()`.

The link methods accept node handles created by GeodePy. Linking a field replaces its existing input callback, matching Geode's native SliderNode behaviour.
