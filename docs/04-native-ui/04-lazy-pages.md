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

## Keybind event handling

A keybind handler can keep the original zero-argument form, or receive event context:

~~~python
@geodepy.on_keybind("open-tools", trigger="both", allow_repeat=True)
def tools_keybind(down, repeat, timestamp):
    if down:
        geodepy.open_page("tools")
    else:
        geodepy.close_page("tools")
~~~

- `trigger="press"` runs on key-down (the default).
- `trigger="release"` runs on key-up.
- `trigger="both"` runs for either transition.
- `allow_repeat=True` also delivers operating-system key-repeat events. It defaults to `False`.
- The optional parameters are exactly `(down, repeat, timestamp)`: `down` and `repeat` are booleans, and `timestamp` is the event timestamp in seconds.

The callback must still reference a declared setting with `type="keybind"`. Existing no-argument handlers retain their original press-only behavior.

## Opening menus and nodes with one command

Use `geodepy.open_game_menu(target)` for all three built-in-menu/node-opening cases. It accepts one literal string:

~~~python
@geodepy.on_click
def open_settings():
    geodepy.open_game_menu("settings")

@geodepy.on_click
def open_video_settings():
    geodepy.open_game_menu("video_settings")

@geodepy.on_click
def open_existing_menu():
    geodepy.open_game_menu("settings-button")
~~~

- `"settings"` opens the vanilla Settings dropdown.
- `"video_settings"` opens Settings with the Video Settings panel.
- Any other non-empty string is treated as a Cocos2d node ID and searched recursively from the running scene. If it identifies a `CCMenuItem`, GeodePy activates it; otherwise, it makes the node visible.

The Settings targets call Geometry Dash's `MenuLayer::openOptions(bool)` and require the main-menu `MenuLayer` to be active. Node-ID targets require that the node already exists in the running scene. A missing scene or node produces a warning. This command does not create arbitrary game menus or instantiate hidden nodes that have not been created.

`open_page()` remains the separate API for constructing GeodePy-declared lazy page layers.

## Switching between game menus and existing pages

Use `geodepy.change_page(target)` for either a known Geometry Dash menu class or an existing Cocos2d node ID. The class-name routes construct or open menus that are not already present in the running scene:

~~~python
@geodepy.on_imgui
def draw_overlay():
    if geodepy.imgui_begin("Quick controls"):
        if geodepy.imgui_button("Geode"):
            geodepy.change_page("ModsLayer")
        if geodepy.imgui_button("Garage"):
            geodepy.change_page("GJGarageLayer")
        if geodepy.imgui_button("Chests"):
            geodepy.change_page("RewardsPage")
    geodepy.imgui_end()
~~~

### Built-in class routes

The current native factory registry supports:

| Target | Behavior |
| --- | --- |
| `ModsLayer` | Opens Geode's mod browser using the public `geode::openModsList()` API. |
| `GJGarageLayer` | Creates the garage scene and transitions to it. |
| `RewardsPage` | Creates and displays the rewards/chests popup. |
| `CreatorLayer` | Creates the Create menu scene and transitions to it. |
| `SecretLayer` | Creates and transitions to the Vault scene. |
| `SecretRewardsLayer` | Creates and transitions to the Treasure Room scene. |
| `GauntletSelectLayer` | Opens the gauntlet selector (initial page). |
| `LevelSelectLayer` | Opens the level selector (initial page). |
| `LevelSearchLayer` | Opens the level search screen (default search mode). |
| `ChallengesPage` | Creates and displays the quests/challenges popup. |
| `MoreOptionsLayer` | Creates and displays the More Options popup. |
| `OptionsLayer` | Creates and attaches the Options dropdown layer. |
| `AccountLayer` | Creates and attaches the Account dropdown layer. |
| `AchievementsLayer` | Creates and attaches the Achievements dropdown layer. |

Scene-based routes use a fade transition. Popup routes call the popup's native `show()` method; dropdown routes attach their created layer to the current scene. The factory list is deliberately explicit: different GD layers have different constructor arguments and display lifecycles, so GeodePy does not guess a constructor for arbitrary C++ class names.

### Existing node IDs

If `target` is not a registered class name, GeodePy treats it as a Cocos2d node ID in the running scene. If the node is a `CCMenuItem`, it activates it so the game's own navigation callback runs. Otherwise it makes the target visible and hides sibling nodes under the same parent.

Node-ID routes require the node to have already been constructed. This fallback cannot instantiate a lazy game layer from its class name. For a new menu class that is not in the built-in registry, use its actual navigation button/node ID or add a verified native route using `geodepy.cpp()`. Use `@geodepy.page` and `open_page()` for GeodePy-owned lazy pages.

The class registry targets the Geometry Dash 2.2091 bindings and is not a universal runtime reflection system. A menu with required runtime data (for example, a specific level object or player account ID) needs that data supplied by a dedicated API rather than a guessed default.

---

| [Prev Page](03-actions.md) | 4.4 - Lazy Pages | [Next Page](../05-imgui/index.md) |
|:---|:---:|---:|
