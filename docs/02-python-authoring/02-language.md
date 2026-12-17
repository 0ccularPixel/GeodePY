# 2.2 Supported Python syntax

The native compiler supports a documented subset:

- scalar local variables and assignments;
- numeric and string expressions;
- arithmetic, comparisons and boolean operators;
- f-strings with literal format specifications;
- if/else, while and range-based for loops;
- break, continue and return;
- selected built-ins such as abs, min, max, round, pow, int, float, bool, str and len.

Arbitrary imports, Python classes, async functions, exceptions, general collections, closures and unrestricted runtime semantics are not supported. Unsupported syntax produces a source-located GeodePy diagnostic.

The final mod runs C++, not Python. A Python helper function is not automatically a runtime function; compiled functions must use supported GeodePy decorators.

---

| [Prev Page](01-metadata.md) | 2.2 - Supported Language | [Next Page](03-lifecycle.md) |
|:---|:---:|---:|


## Built-in helpers

GeodePy supports a small set of Python-style native helpers. `len(value)` accepts strings, local string lists, and local lists of native node handles:

~~~python
name = "Quotes"
names = ["Quotes", "SHATTER", "Toolkit"]
count = len(names)
geodepy.log(f"{name} has {len(name)} characters; {count} entries are available.")
~~~

The compiler translates these into native C++ size queries. It does not provide Python's full runtime or accept arbitrary Python objects.


## Loops

GeodePy supports `for` loops over `range()`, including a step calculated at runtime. The step can count up or down; a zero step is rejected at runtime with a warning.

~~~python
@geodepy.on_load
def on_load():
    step = -1
    for number in range(5, 0, step):
        geodepy.log(str(number))
~~~

The familiar one- and two-argument forms also work: `range(stop)` and `range(start, stop)`. Use `break` and `continue` to control a loop. GeodePy compiles these loops into native C++ rather than running a Python interpreter inside the game.


The native `min()` and `max()` helpers accept two or more numeric arguments:

~~~python
lowest = min(player_x, 0, window_width())
highest = max(player_x, 0, window_width())
~~~
