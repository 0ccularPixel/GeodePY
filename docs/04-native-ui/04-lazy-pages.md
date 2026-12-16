# 4.4 Lazy page layers

GeodePy pages are separate native Cocos2d layers declared in Python. A page is compiled into a dedicated `CCLayer` subclass and instantiated on the first call to `geodepy.open_page`.

~~~python
@geodepy.on_menu
def menu():
    geodepy.button("Open settings", on_click=open_settings)

@geodepy.page("settings")
def settings_page():
    geodepy.label("Settings", position=(0, 70))
    geodepy.button("Back", on_click=close_settings, position=(0, -70))

@geodepy.on_click
def open_settings():
    geodepy.open_page("settings")

@geodepy.on_click
def close_settings():
    geodepy.close_page("settings")
~~~

## Runtime behavior

- The page class is compiled into the mod, but no page layer or page controls are created during the initial menu setup.
- The first `open_page` call constructs the page layer and all its declared controls.
- Opening an already-open page reuses the existing layer rather than adding a duplicate.
- `close_page` removes the page layer. Opening it again constructs a fresh layer.
- Page controls use the same button, label, sprite, toggle and image-button declaration syntax as ordinary menu UI.

## Current constraints

Page layouts currently support `parent="center"` and `parent="main-menu"`. They do not use `page_layer_id`, `page_layer_class`, or the existing game's `bottom-menu`. Use `@geodepy.on_menu` for controls attached to existing Geometry Dash layers and `@geodepy.page` for GeodePy-owned screens.

Pages are native Cocos2d layers, not full scene transitions. They are attached to the current running scene at a high z-order; use your own close/back controls to dismiss them.


## Opening Geometry Dash's built-in menus

Use `geodepy.open_game_menu()` for supported menus that already belong to Geometry Dash. These are not GeodePy pages and do not need an `@geodepy.page` declaration:

~~~python
@geodepy.on_click
def open_settings():
    geodepy.open_game_menu("settings")

@geodepy.on_click
def open_video_settings():
    geodepy.open_game_menu("video_settings")
~~~

Currently supported targets:

- `"settings"` — opens the vanilla Settings dropdown.
- `"video_settings"` — opens Settings with the Video Settings panel.

These calls use Geometry Dash's `MenuLayer::openOptions(bool)` method. They require the main-menu `MenuLayer` to be active. If the main menu is not active, GeodePy logs a warning instead of trying to construct a replacement menu. This API is separate from `open_page()`, which remains for custom GeodePy page layers.
