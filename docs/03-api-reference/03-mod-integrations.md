# 3.3 Optional mod integrations

Declare optional dependencies when an integration should not prevent your mod from loading:

~~~python
deps = geodepy.Deps(optional=["geode.node-ids"])

@geodepy.on_click
def check_dependency():
    if geodepy.is_mod_loaded("geode.node-ids"):
        geodepy.log("NodeIDs is loaded")
~~~

is_mod_loaded performs a runtime Geode Loader check for one literal mod ID. It does not guarantee a particular button, node ID, event or API is present. Check the actual feature before using it, because another mod can be installed but still not have created the expected UI element.

Use dependency.load for version constraints and required dependencies. Geode CLI remains responsible for installing and linking dependency packages.

## Installed versus loaded

~~~python
if geodepy.is_mod_installed("geode.custom-keybinds"):
    geodepy.log("Custom Keybinds is installed")

if geodepy.is_mod_loaded("geode.custom-keybinds"):
    geodepy.log("Custom Keybinds is currently loaded")
~~~

is_mod_installed lowers to Loader::isModInstalled; is_mod_loaded lowers to Loader::isModLoaded. A mod can be installed but disabled or unable to load. Check the loaded state before accessing its runtime API.

## Direct Geode Loader and Mod APIs

Common Loader and Mod metadata operations are exposed directly on `geodepy`, without importing a helper namespace or adding a dependency:

~~~python
name = geodepy.get_mod_name("geode.loader")
version = geodepy.get_mod_version("geode.loader")
description = geodepy.get_mod_description("geode.loader")
developers = geodepy.get_mod_developers("geode.loader")
game_version = geodepy.get_game_version()
geode_version = geodepy.get_geode_version()
installed_count = geodepy.get_all_mods_count()
safe_mode = geodepy.get_launch_flag("safe-mode")
~~~

The metadata getters accept literal mod IDs. Missing mods return an empty string or empty developer list. `get_launch_flag` accepts a literal flag name. These are native calls to Geode's `Loader` and `Mod` APIs; they do not load another mod or grant access to private APIs.

## Native player profile APIs

Common icon/profile-management operations are exposed directly through `GameManager`, with no icon-kit dependency:

~~~python
cube = geodepy.get_player_icon("cube")
wave = geodepy.get_player_icon("wave")
geodepy.set_player_icon("ufo", 4)

primary_color = geodepy.get_player_color(1)
geodepy.set_player_color(2, 7)
geodepy.set_player_glow(True)
geodepy.set_player_trail(3)
geodepy.set_player_ship_trail(2)
geodepy.set_player_ship_fire(1)
geodepy.set_player_death_effect(5)
geodepy.set_player_jetpack(2)
~~~

Supported icon types are `cube`, `ship`, `ball`, `ufo`, `wave`, `robot`, `spider`, and `swing`. Color slots must be literal `1` or `2`. These methods change the local player profile through the game's own manager; they do not unlock items or bypass unlock requirements.

## Native game and player state APIs

Several common game-state and gameplay-query operations are now direct native GeodePy APIs. They use `GameManager`, `PlayLayer`, and `PlayerObject` rather than requiring a helper mod:

~~~python
# Geometry Dash game variables
practice_indicator = geodepy.get_game_variable("0123", False)
geodepy.set_game_variable("0123", True)
quality_setting = geodepy.get_int_game_variable("0124", 0)
geodepy.set_int_game_variable("0124", 2)

# Current gameplay state
percent = geodepy.get_current_percent()
percent_int = geodepy.get_current_percent_int()
active = geodepy.is_gameplay_active()
practice = geodepy.is_practice_mode()

# Player state (player index is 1 or 2)
x = geodepy.get_player_x(1)
y = geodepy.get_player_y(2)
speed = geodepy.get_player_speed(1)
dead = geodepy.is_player_dead(1)
grounded = geodepy.is_player_on_ground(1)
dashing = geodepy.is_player_dashing(1)
flying = geodepy.is_player_flying(1)
platformer = geodepy.is_player_platformer(1)
~~~

Gameplay queries are null-safe: they return `0`, `0.0`, or `False` when there is no active PlayLayer/player. Player index arguments must be literal `1` or `2`. Game-variable keys can be strings; use the Geometry Dash variable key expected by the game. These are low-level native reads/writes, so only change game variables whose meaning you understand.

## NodeIDs at the GeodePy root

The NodeIDs catalog is also available directly as layer attributes or through a literal lookup helper:

~~~python
play_button_id = geodepy.PauseLayer.play_button
main_menu_bottom = geodepy.MenuLayer.bottom_menu
play_button_id = geodepy.get_node_id("PauseLayer", "play_button")
~~~

This is shorthand for the existing `geodepy.node_ids` catalog. `get_node_id(layer, key)` accepts either the attribute-style catalog key (`play_button`) or the raw ID (`play-button`). Both forms resolve at compile time to a string literal; they do not check whether the node exists in the current scene. Check the scene node before using it, and keep the target GD version in mind.

---

| [Prev Page](02-state-and-settings.md) | 3.3 - Mod Integrations | [Next Page](../api-reference.md) |
|:---|:---:|---:|

 
## Generic outgoing request interception

GeodePy exposes request interception as a general-purpose event hook rather than a Geode Index-specific API:

- Decorate one function with @geodepy.on_web_request.
- The handler must accept one URL string and declare -> str.
- Return the original URL to leave it unchanged, or return a modified URL to rewrite the outgoing request.
- Use geodepy.get_saved(key, default) and geodepy.set_saved(key, value) for persistent user preferences.

This can implement API routing, mirrors, compatibility shims, or other URL transformations. The callback runs for Geode web requests, so keep it fast and avoid performing network requests from inside it. Only one request-interception handler is currently supported per mod.
