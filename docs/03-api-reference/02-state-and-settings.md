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