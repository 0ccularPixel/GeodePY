# 2.3 Lifecycle handlers and callbacks

- on_load emits the native Geode Loaded callback. Exactly one is required.
- on_menu declares Cocos2d UI for a hooked layer. Multiple handlers may target different layers.
- on_click marks a native menu-item callback.
- on_update maps to PlayLayer postUpdate and receives dt.
- on_imgui registers a frame-driven Dear ImGui draw callback.
- hook(class_name, method_name, ...) creates a typed native $modify hook.

Lifecycle and click handlers have no Python parameters, except on_update's single dt parameter. Generic hook signatures must be supplied explicitly and checked against the target SDK/bindings. GeodePy does not guess C++ signatures.

- page("page-id") declares a separate Cocos2d page layer. Its controls are constructed only when the page is first opened.
- on_keybind("setting-id") connects a parameterless callback to a Geode keybind setting.

Pages are opened and closed from callbacks with `geodepy.open_page("page-id")` and `geodepy.close_page("page-id")`. The page ID must match a declared page.

---

| [Prev Page](02-language.md) | 2.3 - Lifecycle | [Next Page](../03-api-reference/index.md) |
|:---|:---:|---:|
