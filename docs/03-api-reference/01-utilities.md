# 3.1 Logging, alerts and utilities

Logging helpers map to Geode logging levels: log, debug, warn and error. alert creates a native FLAlertLayer popup.

Utility helpers include window_width, window_height, random_int, random_float and play_sound. Random helpers use the C standard pseudo-random generator and are not cryptographically secure. play_sound accepts a literal Geometry Dash sound/effect resource name.

Use native logging for diagnostics rather than printing to Python stdout; the finished mod has no Python interpreter.