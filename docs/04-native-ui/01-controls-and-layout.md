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
geodepy.nine_slice("GJ_button_04.png", 520, 620, 16)
geodepy.set_color("shatter-title", 220, 190, 255)
geodepy.set_opacity("shatter-title", 255)
geodepy.set_scale("shatter-title", 1.2)
~~~

Use NineSlice backgrounds for panels that need to resize without stretching their corners, sprites for decorative artwork, and labels for headings and descriptions. Use `set_color`, `set_opacity`, `set_scale`, `set_position`, and `set_visible` to theme and update nodes at runtime. ImGui themes do not automatically style native Cocos2d controls; the two UI systems have separate style APIs.
