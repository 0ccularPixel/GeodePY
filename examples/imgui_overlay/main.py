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
    # Amethyst theme inspired by the Shatter menu reference.
    geodepy.imgui_push_style_color("window_bg", 0.10, 0.075, 0.15, 0.98)
    geodepy.imgui_push_style_color("title_bg", 0.16, 0.11, 0.23)
    geodepy.imgui_push_style_color("title_bg_active", 0.22, 0.14, 0.32)
    geodepy.imgui_push_style_color("button", 0.30, 0.18, 0.46)
    geodepy.imgui_push_style_color("button_hovered", 0.46, 0.28, 0.68)
    geodepy.imgui_push_style_color("frame_bg", 0.16, 0.12, 0.22)
    geodepy.imgui_push_style_var("window_rounding", 14)
    geodepy.imgui_push_style_var("frame_rounding", 7)
    geodepy.imgui_push_style_var("grab_rounding", 7)
    geodepy.imgui_set_next_window_size(440, 340)
    if geodepy.imgui_begin("GeodePy ImGui Example"):
        geodepy.imgui_text_colored("SHATTER-STYLE UI", 0.82, 0.68, 1.0)
        geodepy.imgui_text("Dear ImGui is running inside Geometry Dash.")
        geodepy.imgui_spacing()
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
    geodepy.imgui_pop_style_var(3)
    geodepy.imgui_pop_style_color(6)


@geodepy.on_load
def on_load():
    geodepy.log("ImGui Overlay Example loaded")
