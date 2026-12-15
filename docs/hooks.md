# 5. Hooks and lifecycle

## 5.1 Mod load

~~~python
@geodepy.on_load
def on_load():
    geodepy.log("Mod initialized")
~~~

The body is emitted into Geode's $on_mod(Loaded) callback.

## 5.2 Main-menu creation

~~~python
@geodepy.on_menu
def create_menu():
    geodepy.button("About", on_click=show_about, position=(0, 0), id="about")
~~~

The generated MenuLayer modification adds the controls after MenuLayer::init() succeeds.

## 5.3 Per-frame gameplay update

~~~python
@geodepy.on_update
def update(dt):
    if dt > 0.1:
        geodepy.warn(f"Frame delta: {dt}")
~~~

This is shorthand for PlayLayer::postUpdate(float dt). The original method runs first. Keep update work inexpensive; avoid expensive traversal, repeated allocations and network operations every frame.

## 5.4 Explicit typed hooks

~~~python
@geodepy.hook("PlayLayer", "postUpdate", parameters=["float"])
def after_update(dt):
    if dt > 0.2:
        geodepy.warn("Long frame")

@geodepy.hook("PlayLayer", "canPauseGame", returns="bool")
def can_pause():
    if False:
        return False
~~~

The Python function's parameter count must match parameters=[...] exactly. The C++ SDK header must declare a compatible signature.

Options:
- call_original=True (default): call the original method first.
- call_original=False: replace the original implementation.
- parameters=[...]: explicit C++ parameter types.
- returns="void": C++ return type.
- const_method=True: add a const qualifier.

Non-void hooks require call_original=True to provide a fallback result. An explicit return overrides the original result; otherwise the original result is returned.

## 5.5 Signature responsibility

GeodePy does not infer C++ signatures from method names. A hook may pass Python compilation but fail native compilation if the class, method, parameters, constness or return type do not match the target SDK. Use headers from the exact Geode SDK version and the Clang scanner when investigating a declaration.
