# 4.1 Controls and parent selection

The current declarative controls are button, info_button, image_button, toggle, label and sprite. They lower to Geode/Cocos2d menu items, labels and sprites.

UI elements accept parent, parent_id, position, relative, page_layer_id and page_layer_class:

- center creates a centered CCMenu overlay.
- main-menu creates a separate screen-centered menu overlay.
- bottom-menu attaches to the existing bottom-menu node.
- custom resolves parent_id recursively under the selected page layer.

Use relative=True for normalized coordinates. For a main-menu overlay, (0, 0) is the screen's bottom-left and (1, 1) is the top-right. Custom clickable parents should be CCMenu nodes.

PauseLayer uses customSetup so its right-button-menu is available before insertion. page_layer_id="mainlayer" infers PauseLayer if page_layer_class is omitted.

## Lazy page layers

Use `@geodepy.page("settings")` to declare a separate native Cocos2d page. Page functions use the same declarative controls and top-level `@geodepy.on_click` callbacks as ordinary menu UI.

~~~python
@geodepy.on_menu
def menu():
    geodepy.button("Settings", on_click=open_settings)

@geodepy.page("settings")
def settings_page():
    geodepy.label("Settings", position=(0, 60))
    geodepy.button("Back", position=(0, -60), on_click=close_settings)

@geodepy.on_click
def open_settings():
    geodepy.open_page("settings")

@geodepy.on_click
def close_settings():
    geodepy.close_page("settings")
~~~

A page is compiled into its own `CCLayer` subclass. GeodePy creates the layer when `open_page` is first called, then reuses an existing page layer if it is already present. Closing removes the layer; opening it again constructs a fresh instance. Its controls are therefore not created during the parent menu's initial setup. Current page layouts support `parent="center"` and `parent="main-menu"`; page-specific `page_layer_id` and bottom-menu targeting are not applicable.

---

| [Prev Page](index.md) | 4.1 - Controls and Layout | [Next Page](02-node-handles.md) |
|:---|:---:|---:|

## Styling native Geometry Dash UI

Native controls use Cocos2d/Geode nodes, not ImGui styling. Use node IDs to update them after creation:

~~~python
geodepy.label("SHATTER", id="shatter-title", position=(0, 160), scale=1.2)
geodepy.set_color("shatter-title", 220, 190, 255)
geodepy.set_opacity("shatter-title", 255)
geodepy.set_scale("shatter-title", 1.2)
~~~

Use NineSlice backgrounds for panels that need to resize without stretching their corners, sprites for decorative artwork, and labels for headings and descriptions. Use `set_color`, `set_opacity`, `set_scale`, `set_position`, and `set_visible` to theme and update nodes at runtime. ImGui themes do not automatically style native Cocos2d controls; the two UI systems have separate style APIs.


## Shatter-style native components

GeodePy provides convenience factories for the three building blocks used by a native index window:

~~~python
panel = geodepy.panel("square.png", 700, 520, 18)
search = geodepy.search_field(420, "Search mods")
results = geodepy.list_view(650, 360)

panel.add_child(search)
panel.add_child(results)
results.set_default_list_layout(6)
results.set_scroll_content_size(650, 1200)
search.set_filter("abcdefghijklmnopqrstuvwxyz0123456789-_.")
search.set_max_char_count(80)
~~~

- `panel(texture, width, height, inset)` creates a resizable `geode::NineSlice`. The texture argument is a sprite-frame name available to the game or a dependency.
- `search_field(width, placeholder)` creates a native `geode::TextInput`. Use `set_callback` or `set_enter_callback` with an `@geodepy.on_text_change` function to receive query changes.
- `list_view(width, height)` creates a `geode::ScrollLayer`. Add row nodes with `add_scroll_child`, set its content size, and use `set_default_list_layout(gap)` for a vertical list.
- `native_list_view(items, item_height=40, width=358, height=220)` creates Geode's `geode::ListView` from an existing local list of native CCNode handles. It uses Geode's list-cell implementation rather than a plain ScrollLayer. Configure alternating row colors with `set_list_primary_color(r, g, b)` and `set_list_secondary_color(r, g, b)`, plus `set_list_cell_opacity(alpha)` and `set_list_border_color(r, g, b, a)`.

For a runtime-created Geode `Button` (rather than a Geometry Dash `CCMenuItemSpriteExtra`), use `button_node` and an `@geodepy.on_button` handler:

~~~python
@geodepy.on_button
def open_shatter():
    geodepy.log("Shatter activated")

@geodepy.on_click
def build_controls():
    parent = geodepy.container()
    button = geodepy.button_node("Open Shatter", open_shatter)
    button.set_button_animation("scale")
    button.set_scale_multiplier(0.92)
    button.set_touch_multiplier(1.2)
    button.set_button_touch_priority(-500)
    button.set_swallow_touches(False)
    button.set_drag_cancel_distance(12)
    parent.add_child(button)

    first = geodepy.container()
    second = geodepy.container()
    rows = [first, second]
    results = geodepy.native_list_view(rows, 48, 640, 360)
    results.set_list_primary_color(30, 30, 40)
    results.set_list_secondary_color(40, 40, 52)
    parent.add_child(results)
~~~

`button_node(text, callback, font="bigFont.fnt")` creates `geode::Button::createWithLabel`; its callback must be a named top-level `@geodepy.on_button` handler and receives no arguments. Button handles support `set_button_animation("none"|"scale"|"move")`, `set_scale_multiplier`, `set_touch_multiplier`, `set_button_touch_priority`, `set_move_offset(x, y)`, `set_button_selected_duration`, `set_button_unselected_duration`, `set_swallow_touches`, `set_drag_cancel_distance` and `set_button_enabled`. The legacy declarative `geodepy.button(..., on_click=...)` remains unchanged and still creates a Geometry Dash menu item.

These are native Geode controls, not ImGui widgets. You still control child positions, row contents, spacing and selection behavior. Use node handles to apply transforms, tint, opacity and Cocos2d actions. A NineSlice only looks rounded when its source sprite has suitable rounded corners; GeodePy does not invent or recolor the source texture automatically.


### Native index selector

Use Geode's native `SelectList` through `geodepy.selector`. Its callback receives the selected string and zero-based index:

~~~python
@geodepy.on_select
def index_changed(value, index):
    geodepy.set_saved("active-index", index)
    geodepy.log(f"Selected index: {value}")

@geodepy.on_click
def build_index_picker():
    indexes = ["OpenGeode", "Geode"]
    picker = geodepy.selector(260, indexes, index_changed)
    picker.set_position(0, 0)
~~~

The options argument must be an existing local list of strings. The callback must be a named function decorated with `@geodepy.on_select` and accept exactly `(value, index)`. The native selector cycles through its options and wraps at either end. It starts at the first option; store the selected index yourself if you need to restore selection between page creations.


## Selected index versus active index

A selector's highlighted option and Geode's active mod index are two different pieces of state:

- **Selected** is the option the user is currently inspecting in the Shatter interface.
- **In Use** is the index Geode Loader is actually configured to use.
- **Use** requests a switch. Only after the Loader accepts and applies that switch should the active index marker move.

Persist the active index independently from the temporary selection. Changing a combo box, radio button or selector must never silently change the Loader's source. GeodePy's `IndexClient` currently reads mod metadata from the official Index API; it is not the Loader's runtime index manager. Do not treat a saved string or a changed UI label as a successful Loader switch.
