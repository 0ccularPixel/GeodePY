import geodepy

geodepy.name = "ImGui Overlay Example"
geodepy.id = "example.imgui-overlay"
geodepy.desc = "A native Dear ImGui overlay using gd-imgui-cocos."
geodepy.version = "v1.0.0"
geodepy.developer = "GeodePy Examples"
geodepy.settings = [
    {"id": "overlay-enabled", "type": "bool", "name": "Overlay feature", "default": True},
    {"id": "overlay-scale", "type": "float", "name": "Overlay scale", "default": 1.0},
]


@geodepy.on_imgui
def draw_overlay():
    geodepy.imgui_set_next_window_size(440, 300)
    if geodepy.imgui_begin("GeodePy ImGui Example"):
        geodepy.imgui_text("Dear ImGui is running inside Geometry Dash.")
        geodepy.imgui_separator()

        if geodepy.imgui_button("Show native Geode alert"):
            geodepy.alert("ImGui", "This action came from an ImGui button.")

        enabled = geodepy.get_setting("overlay-enabled", True)
        if geodepy.imgui_checkbox("Enable feature", enabled):
            geodepy.set_setting("overlay-enabled", enabled)

        scale = geodepy.get_setting("overlay-scale", 1.0)
        if geodepy.imgui_slider_float("Scale", scale, 0.5, 2.0):
            geodepy.set_setting("overlay-scale", scale)

        geodepy.imgui_text_wrapped(
            "The draw callback runs every frame. Keep expensive work out of it."
        )
    geodepy.imgui_end()


@geodepy.on_load
def on_load():
    geodepy.log("ImGui Overlay Example loaded")
