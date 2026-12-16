# 5.3 Example overlay

~~~python
@geodepy.on_imgui
def draw_overlay():
    geodepy.imgui_set_next_window_size(420, 240)
    if geodepy.imgui_begin("My overlay"):
        geodepy.imgui_text("Hello from Dear ImGui")
        if geodepy.imgui_button("Show alert"):
            geodepy.alert("ImGui", "Button pressed")
        enabled = geodepy.get_setting("enabled", True)
        if geodepy.imgui_checkbox("Enabled", enabled):
            geodepy.set_setting("enabled", enabled)
    geodepy.imgui_end()
~~~

Always call imgui_end after imgui_begin, even when Begin returns false. This matches Dear ImGui's Begin/End contract.

See examples/imgui_overlay/main.py for a complete sample. GeodePy currently exposes a focused widget subset, not the full Dear ImGui API.

---

| [Prev Page](02-widgets.md) | 5.3 - Example | [Next Page](../06-dependencies-and-mod-apis/index.md) |
|:---|:---:|---:|
