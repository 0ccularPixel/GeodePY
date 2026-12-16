# 3.1 Logging, alerts and utilities

Logging helpers map to Geode logging levels: log, debug, warn and error. alert creates a native FLAlertLayer popup.

Utility helpers include window_width, window_height, random_int, random_float, play_sound and notify. Random helpers use the C standard pseudo-random generator and are not cryptographically secure. play_sound accepts a literal Geometry Dash sound/effect resource name.

## Toast notifications

Use notify() for a small message that appears in the game without opening a popup:

~~~python
geodepy.notify("Settings saved!", "success")
geodepy.notify("Could not connect", icon="error")
geodepy.notify("Loading...", icon="loading", duration=0)
~~~

The icon can be "none", "loading", "success", "warning", "error" or "info". The default is "info". Duration is measured in seconds; the default is 1.8 seconds. A duration of 0 leaves the notification visible until it is hidden by native code or otherwise removed by the notification system. This wraps Geode 6.1.0's Notification API.

Use native logging for diagnostics rather than printing to Python stdout; the finished mod has no Python interpreter.

## Opening external links

~~~python
geodepy.open_url("https://docs.geode-sdk.org/")
~~~

This uses Geode's safe browser utility, which accepts supported URL schemes such as HTTP, HTTPS and mailto.
