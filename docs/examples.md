# Examples gallery

The examples directory contains complete Python authoring source files. Each example should be compiled inside a Geode project created by GeodePy or the official Geode CLI.

## Minimal mod

Path: examples/hello/main.py

Shows the required metadata and on_load lifecycle.

## Menu buttons

Path: examples/menu_buttons/main.py

Shows a main-menu label, text button, toggle, popup and UI state changes.

## Gameplay hooks

Path: examples/gameplay_hook/main.py

Shows explicitly typed hooks against PlayLayer.

## Gameplay basics

Path: examples/gameplay_basics/main.py

Shows the per-frame update callback, delta time, saved values, window dimensions and logging.

## Pythonic node handles

Path: examples/node_handles/main.py

Shows geodepy.node() and Cocos2d-style methods expressed as Python calls.

## Compile an example

Copy an example main.py into a valid Geode project, or use it as the entrypoint:

~~~powershell
geodepy compile . --file main.py
geodepy build . --file main.py
~~~

Some examples use only compiler features and do not require extra assets. Examples that use resource sprites must include those files in the project's resources directory.
