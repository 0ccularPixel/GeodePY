import geodepy

geodepy.name = "ImGui Extended Controls"
geodepy.id = "example.imgui-extended-controls"
geodepy.desc = "Demonstrates GeodePy's extended Dear ImGui controls."
geodepy.version = "v1.0.0"
geodepy.developer = "GeodePy Examples"


@geodepy.on_imgui
def draw_controls():
    # Scope IDs and colors so repeated controls do not collide or leak styling.
    geodepy.imgui_push_style_color("window_bg", 0.97, 0.96, 0.99, 1.0)
    geodepy.imgui_push_style_color("text", 0.16, 0.13, 0.20, 1.0)
    geodepy.imgui_push_style_color("button", 0.39, 0.25, 0.58, 1.0)
    geodepy.imgui_push_style_color("button_hovered", 0.49, 0.32, 0.70, 1.0)
    geodepy.imgui_push_style_var("window_rounding", 14)
    geodepy.imgui_push_style_var("frame_rounding", 8)
    geodepy.imgui_push_style_var_vec2("window_padding", 18, 16)
    geodepy.imgui_push_style_var_vec2("item_spacing", 8, 7)

    geodepy.imgui_set_next_window_size(540, 620)
    geodepy.imgui_set_next_window_size_constraints(360, 300, 900, 900)

    if geodepy.imgui_begin("Extended controls"):
        geodepy.imgui_text_colored("GEODEPY UI TOOLKIT", 0.39, 0.25, 0.58)
        geodepy.imgui_text_disabled("Inputs, selection, scoped states and color editing")
        geodepy.imgui_separator()

        query = geodepy.get_saved("extended-query", "")
        if geodepy.imgui_input_text_hint("##search", "Search something...", query):
            geodepy.set_saved("extended-query", query)

        geodepy.imgui_spacing()
        geodepy.imgui_text("Selectable rows")
        chosen = geodepy.get_saved("chosen-row", 0)
        if geodepy.imgui_selectable("First option", chosen == 0):
            geodepy.set_saved("chosen-row", 0)
        if geodepy.imgui_selectable("Second option", chosen == 1):
            geodepy.set_saved("chosen-row", 1)
        if geodepy.imgui_selectable("Third option", chosen == 2):
            geodepy.set_saved("chosen-row", 2)

        geodepy.imgui_separator()
        geodepy.imgui_text("Radio group")
        mode = geodepy.get_saved("mode", 0)
        if geodepy.imgui_radio_button("Compact", mode, 0):
            geodepy.set_saved("mode", mode)
        geodepy.imgui_same_line()
        if geodepy.imgui_radio_button("Comfortable", mode, 1):
            geodepy.set_saved("mode", mode)

        geodepy.imgui_separator()
        geodepy.imgui_text("Theme accent")
        red = geodepy.get_saved("accent-red", 0.39)
        green = geodepy.get_saved("accent-green", 0.25)
        blue = geodepy.get_saved("accent-blue", 0.58)
        if geodepy.imgui_color_edit3("Accent", red, green, blue):
            geodepy.set_saved("accent-red", red)
            geodepy.set_saved("accent-green", green)
            geodepy.set_saved("accent-blue", blue)

        geodepy.imgui_separator()
        geodepy.imgui_text("Disabled state")
        geodepy.imgui_begin_disabled(True)
        if geodepy.imgui_button("Unavailable action"):
            geodepy.log("unavailable action pressed")
        geodepy.imgui_end_disabled()

        geodepy.imgui_spacing()
        geodepy.imgui_push_id("repeated-row")
        if geodepy.imgui_button("Scoped ID button"):
            geodepy.notify("Button pressed", "success")
        geodepy.imgui_set_tooltip("This button is inside its own ID scope.")
        geodepy.imgui_pop_id()

    geodepy.imgui_end()

    geodepy.imgui_pop_style_var(4)
    geodepy.imgui_pop_style_color(4)


@geodepy.on_load
def on_load():
    geodepy.log("ImGui Extended Controls loaded")
