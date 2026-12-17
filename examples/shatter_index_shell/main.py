import geodepy

geodepy.name = "Shatter Index Shell"
geodepy.id = "example.shatter-index-shell"
geodepy.desc = "A list-first Shatter-style index interface scaffold."
geodepy.version = "v1.0.0"
geodepy.developer = "GeodePy Examples"
geodepy.settings = [
    {"id": "shatter-search", "type": "string", "name": "Search query", "default": ""},
]


@geodepy.on_imgui
def draw_shatter():
    # White rounded surface with restrained amethyst accents.
    geodepy.imgui_push_style_color("window_bg", 0.98, 0.975, 0.99, 1.0)
    geodepy.imgui_push_style_color("child_bg", 1.0, 1.0, 1.0, 1.0)
    geodepy.imgui_push_style_color("popup_bg", 1.0, 1.0, 1.0, 1.0)
    geodepy.imgui_push_style_color("border", 0.86, 0.83, 0.90, 1.0)
    geodepy.imgui_push_style_color("text", 0.16, 0.13, 0.20, 1.0)
    geodepy.imgui_push_style_color("text_disabled", 0.48, 0.44, 0.52, 1.0)
    geodepy.imgui_push_style_color("button", 0.39, 0.25, 0.58, 1.0)
    geodepy.imgui_push_style_color("button_hovered", 0.49, 0.32, 0.70, 1.0)
    geodepy.imgui_push_style_color("button_active", 0.31, 0.19, 0.48, 1.0)
    geodepy.imgui_push_style_color("frame_bg", 0.94, 0.92, 0.96, 1.0)
    geodepy.imgui_push_style_color("frame_bg_hovered", 0.90, 0.87, 0.94, 1.0)
    geodepy.imgui_push_style_color("frame_bg_active", 0.86, 0.81, 0.92, 1.0)

    geodepy.imgui_push_style_var("window_rounding", 18)
    geodepy.imgui_push_style_var("child_rounding", 12)
    geodepy.imgui_push_style_var("frame_rounding", 9)
    geodepy.imgui_push_style_var("popup_rounding", 10)
    geodepy.imgui_push_style_var("window_border_size", 1)
    geodepy.imgui_push_style_var("frame_border_size", 1)
    geodepy.imgui_push_style_var_vec2("window_padding", 22, 18)
    geodepy.imgui_push_style_var_vec2("frame_padding", 11, 8)
    geodepy.imgui_push_style_var_vec2("item_spacing", 9, 8)

    geodepy.imgui_set_next_window_size(760, 720)
    if geodepy.imgui_begin("SHATTER"):
        geodepy.imgui_text_colored("SHATTER", 0.35, 0.22, 0.52, 1.0)
        geodepy.imgui_text_disabled("BREAK BEYOND THE INDEX")
        geodepy.imgui_spacing()

        query = geodepy.get_saved("shatter-search", "")
        if geodepy.imgui_input_text("##search", query):
            geodepy.set_saved("shatter-search", query)

        selected_index = geodepy.get_saved("shatter-index", 0)
        indexes = ["OpenGeode", "Geode"]
        if geodepy.imgui_combo("Index", selected_index, indexes):
            geodepy.set_saved("shatter-index", selected_index)
        geodepy.imgui_same_line()
        if geodepy.imgui_button("Reload"):
            geodepy.log("Connect the selected index refresh operation here.")

        geodepy.imgui_separator()
        if geodepy.imgui_begin_child("index-results", 0, 470, True):
            # Demonstration rows; replace with parsed index data.
            geodepy.imgui_text_colored("Example mod entry", 0.27, 0.17, 0.39)
            geodepy.imgui_text_disabled("A short description for the first result.")
            if geodepy.imgui_button("Open##example-one"):
                geodepy.log("Open the selected mod page here.")
            geodepy.imgui_separator()

            geodepy.imgui_text_colored("Another example", 0.27, 0.17, 0.39)
            geodepy.imgui_text_disabled("A second row in the scrollable results list.")
            if geodepy.imgui_button("Open##example-two"):
                geodepy.log("Open the selected mod page here.")
            geodepy.imgui_separator()

            geodepy.imgui_text_colored("Third example", 0.27, 0.17, 0.39)
            geodepy.imgui_text_disabled("Compact rows keep the interface list-first.")
            if geodepy.imgui_button("Open##example-three"):
                geodepy.log("Open the selected mod page here.")
        geodepy.imgui_end_child()

        geodepy.imgui_spacing()
        if geodepy.imgui_button("Discord"):
            geodepy.log("Set the selected index Discord URL here.")
        geodepy.imgui_same_line()
        if geodepy.imgui_button("Website"):
            geodepy.log("Set the selected index website URL here.")
        geodepy.imgui_same_line()
        if geodepy.imgui_button("GitHub"):
            geodepy.log("Set the selected index repository URL here.")
    geodepy.imgui_end()

    geodepy.imgui_pop_style_var(9)
    geodepy.imgui_pop_style_color(12)


@geodepy.on_load
def on_load():
    geodepy.log("Shatter Index Shell loaded")
