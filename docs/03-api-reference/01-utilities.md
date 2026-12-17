# 3.1 Logging, alerts and utilities

Logging helpers map to Geode logging levels: log, debug, warn and error. alert creates a native FLAlertLayer popup.

Utility helpers include window_width, window_height, center_x, center_y, random_int, random_float, random_chance, random_choice, clamp, lerp, distance, play_sound and notify. Random helpers use the C standard pseudo-random generator and are not cryptographically secure. play_sound accepts a literal Geometry Dash sound/effect resource name.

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


## Asynchronous HTTP GET

~~~python
@geodepy.on_web_response
def received(body, status):
    if status == 200:
        geodepy.log(body)

@geodepy.on_click
def refresh():
    geodepy.web_get("https://example.com/data.json", received)
~~~

`web_get` uses Geode's asynchronous WebRequest and dispatches the callback on the main thread. The callback must be a top-level `@geodepy.on_web_response` function with exactly two parameters: response body text and HTTP status code. Network errors produce an empty body and the response's status value; always validate status and content before parsing. This API does not block the game thread.


For other HTTP verbs or a text request body, use `web_request(method, url, body, callback)`. Supported methods are GET, POST, PUT, PATCH and DELETE. It uses the same asynchronous response callback contract as `web_get`. Prefer GET for public index catalogue retrieval.

---

| [Prev Page](index.md) | 3.1 - Utilities | [Next Page](02-state-and-settings.md) |
|:---|:---:|---:|

## Handy geometry, math and random helpers

These helpers cover common operations without requiring C++ or manual formulas:

~~~python
center = (geodepy.center_x(), geodepy.center_y())
x = geodepy.clamp(mouse_x, 0, geodepy.window_width())
progress = geodepy.lerp(0, 100, 0.5)
gap = geodepy.distance(0, 0, 3, 4)

if geodepy.random_chance(25):  # 25% chance
    geodepy.notify("Lucky!", "success")

quotes = ["Keep going", "One more attempt", "You got this"]
quote = geodepy.random_choice(quotes)
~~~

- `center_x()` and `center_y()` return the center of the current game window.
- `clamp(value, minimum, maximum)` keeps a value inside a range.
- `lerp(start, end, amount)` interpolates between two numbers.
- `distance(x1, y1, x2, y2)` measures the distance between two points.
- `random_chance(percent)` accepts a percentage from 0 to 100.
- `random_choice(values)` selects from a local list of strings. An empty list safely returns an empty string.
