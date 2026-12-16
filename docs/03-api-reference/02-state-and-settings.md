# 3.2 Settings and persistent data

User-facing settings are declared in mod.json or module-level geodepy.settings. get_setting(key, default) and set_setting(key, value) access Geode's setting storage. Supported values are bool, integer, float and string.

get_saved(key, default) and set_saved(key, value) store scalar values in the mod's persistent save container. Saved values are distinct from user-facing settings.

~~~python
enabled = geodepy.get_setting("enabled", True)
geodepy.set_setting("enabled", not enabled)
launches = geodepy.get_saved("launches", 0)
geodepy.set_saved("launches", launches + 1)
~~~

The default value determines the native value type. Complex serialization and schema migrations are not currently part of the high-level API.

## Keybind settings

Declare keybinds as ordinary Geode settings. Geode displays them in the mod's settings page and lets the player customize the key or key combination.

~~~python
geodepy.settings = [
    {
        "id": "open-panel",
        "type": "keybind",
        "name": "Open panel",
        "default": "Ctrl+Shift+P",
        "category": "universal",
        "allow-in-text-inputs": False,
    }
]

@geodepy.on_keybind("open-panel")
def open_panel():
    geodepy.log("Panel shortcut pressed")
~~~

`@geodepy.on_keybind(setting_id)` connects a parameterless Python callback to that setting. Geode dispatches the event globally; GeodePy only runs the callback on key-down and ignores key-repeat events. The setting ID must exist in `geodepy.settings` and have `type="keybind"`. Modifier names include Ctrl/Control, Shift, Alt/Option and Super/Windows. Geode also supports controller keys and multiple default bindings.

Keybind settings use Geode's built-in keybind system; they do not require the legacy Custom Keybinds mod. See the [Geode keybind settings documentation](https://github.com/geode-sdk/docs/blob/main/mods/settings.md#keybind).

---

| [Prev Page](01-utilities.md) | 3.2 - Settings and State | [Next Page](03-mod-integrations.md) |
|:---|:---:|---:|
