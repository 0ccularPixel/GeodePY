import geodepy

geodepy.name = "Layout Studio"
geodepy.id = "occularpixel.layoutstudio"
geodepy.desc = "A visual editor for Geometry Dash interface layouts."
geodepy.version = "v0.1.0"
geodepy.developer = "OccularPixel"

# Layout Studio foundation.
# This first scaffold provides the editor workspace and persistent layout data.
# Live discovery/transforming of arbitrary game nodes is deliberately isolated
# behind the object adapter and will be connected layer-by-layer.


LAYERS = [
    "Main Menu",
    "Level Select",
    "Level Info",
    "Pause Menu",
    "Gameplay HUD",
    "Loading Screen",
    "Settings",
    "Profile",
    "Icon Select",
    "Editor",
]

DEMO_OBJECTS = [
    ("logo", "Logo", "CCSprite"),
    ("play", "Play Button", "CCMenuItemSpriteExtra"),
    ("profile", "Profile Button", "CCMenuItemSpriteExtra"),
    ("bottom", "Bottom Menu", "CCMenu"),
]

ACCENT = (0.30, 0.68, 0.96)


def _key(layer, object_id, prop):
    return "ls:" + layer.lower().replace(" ", "_") + ":" + object_id + ":" + prop


def _get_number(layer, object_id, prop, default):
    return geodepy.get_saved(_key(layer, object_id, prop), default)


def _set_number(layer, object_id, prop, value):
    geodepy.set_saved(_key(layer, object_id, prop), value)


def _draw_object_row(layer, object_id, label, kind, selected):
    name = label + "  [" + kind + "]"
    if geodepy.imgui_selectable(name, selected):
        geodepy.set_saved("ls:selected_object", object_id)


def _draw_hierarchy(layer, selected):
    geodepy.imgui_text_colored("OBJECT HIERARCHY", 0.55, 0.75, 0.96)
    geodepy.imgui_text_disabled(layer)
    geodepy.imgui_separator()

    # Placeholder registry entries make the editor UI testable immediately.
    # The native scene adapter will replace this list with discovered nodes.
    for object_id, label, kind in DEMO_OBJECTS:
        _draw_object_row(layer, object_id, label, kind, selected == object_id)


def _draw_property(layer, object_id, label, prop, default, minimum, maximum):
    value = _get_number(layer, object_id, prop, default)
    if geodepy.imgui_slider_float(label, value, minimum, maximum):
        _set_number(layer, object_id, prop, value)


def _draw_inspector(layer, selected):
    geodepy.imgui_text_colored("OBJECT INSPECTOR", 0.55, 0.75, 0.96)
    geodepy.imgui_separator()

    if not selected:
        geodepy.imgui_text_disabled("Select an object from the hierarchy.")
        return

    geodepy.imgui_text(selected)
    geodepy.imgui_text_disabled("Transform")
    _draw_property(layer, selected, "Position X", "x", 0.0, -1000.0, 1000.0)
    _draw_property(layer, selected, "Position Y", "y", 0.0, -1000.0, 1000.0)
    _draw_property(layer, selected, "Scale X", "scale_x", 1.0, 0.05, 5.0)
    _draw_property(layer, selected, "Scale Y", "scale_y", 1.0, 0.05, 5.0)
    _draw_property(layer, selected, "Rotation", "rotation", 0.0, -360.0, 360.0)
    _draw_property(layer, selected, "Opacity", "opacity", 1.0, 0.0, 1.0)

    visible_key = _key(layer, selected, "visible")
    visible = geodepy.get_saved(visible_key, True)
    if geodepy.imgui_checkbox("Visible", visible):
        geodepy.set_saved(visible_key, visible)


def _save_layout(layer):
    # Save marker and metadata per layer. Object properties are already stored
    # under stable layer/object/property keys as the user edits them.
    geodepy.set_saved("ls:layout:" + layer, True)
    geodepy.set_saved("ls:last_saved_layer", layer)
    geodepy.notify("Layout saved", layer + " layout data saved locally.", "success")


def _draw_layout_controls(layer):
    geodepy.imgui_text_colored("LAYOUT", 0.55, 0.75, 0.96)
    geodepy.imgui_separator()

    if geodepy.imgui_button("Save current layout"):
        _save_layout(layer)
    geodepy.imgui_same_line()
    if geodepy.imgui_button("Reset selected object"):
        selected = geodepy.get_saved("ls:selected_object", "play")
        defaults = {
            "x": 0.0, "y": 0.0, "scale_x": 1.0,
            "scale_y": 1.0, "rotation": 0.0, "opacity": 1.0,
            "visible": True,
        }
        for prop, value in defaults.items():
            geodepy.set_saved(_key(layer, selected, prop), value)

    geodepy.imgui_separator()
    geodepy.imgui_text_disabled("Saved locally · Sharing is not included")


def _draw_workspace():
    layer_index = geodepy.get_saved("ls:active_layer_index", 0)
    layer_index = max(0, min(layer_index, len(LAYERS) - 1))
    layer = LAYERS[layer_index]

    geodepy.imgui_set_next_window_size(1040, 700)
    geodepy.imgui_set_next_window_size_constraints(760, 480, 1600, 1100)

    if geodepy.imgui_begin("LAYOUT STUDIO  |  Workspace"):
        geodepy.imgui_text_colored("LAYOUT STUDIO", ACCENT[0], ACCENT[1], ACCENT[2])
        geodepy.imgui_same_line()
        geodepy.imgui_text_disabled("Geometry Dash interface editor")
        geodepy.imgui_separator()

        geodepy.imgui_text("Layer")
        for index, name in enumerate(LAYERS):
            if index > 0:
                geodepy.imgui_same_line()
            if geodepy.imgui_button(name):
                geodepy.set_saved("ls:active_layer_index", index)
                layer = name

        geodepy.imgui_separator()

        selected = geodepy.get_saved("ls:selected_object", "play")

        # Three logical editor columns: hierarchy, viewport, inspector.
        # The viewport is currently a scene-preview placeholder. The next
        # implementation step will attach it to the live Cocos2d layer.
        if geodepy.imgui_begin_child("##hierarchy", 220, 480, True):
            _draw_hierarchy(layer, selected)
        geodepy.imgui_end_child()

        geodepy.imgui_same_line()
        if geodepy.imgui_begin_child("##viewport", 430, 480, True):
            geodepy.imgui_text_colored("LIVE VIEWPORT", ACCENT[0], ACCENT[1], ACCENT[2])
            geodepy.imgui_text_disabled("Active layer: " + layer)
            geodepy.imgui.separator()
            geodepy.imgui_text_wrapped(
                "The live game viewport will render the selected Geometry Dash "
                "layer here. Object picking and transform gizmos are the next "
                "native-scene integration step."
            )
            geodepy.imgui_spacing()
            geodepy.imgui_text_disabled("Viewport adapter not connected yet.")
        geodepy.imgui_end_child()

        geodepy.imgui_same_line()
        if geodepy.imgui_begin_child("##inspector", 300, 480, True):
            _draw_inspector(layer, selected)
            geodepy.imgui_separator()
            _draw_layout_controls(layer)
        geodepy.imgui_end_child()

        geodepy.imgui_separator()
        geodepy.imgui_text_disabled(
            "v0.1.0 foundation  •  Local layouts  •  No online sharing"
        )

    geodepy.imgui_end()


@geodepy.on_imgui
def draw_layout_studio():
    geodepy.imgui_push_style_color("window_bg", 0.075, 0.09, 0.13, 0.98)
    geodepy.imgui_push_style_color("title_bg", 0.10, 0.15, 0.22, 1.0)
    geodepy.imgui_push_style_color("title_bg_active", 0.13, 0.21, 0.31, 1.0)
    geodepy.imgui_push_style_color("text", 0.88, 0.92, 0.97, 1.0)
    geodepy.imgui_push_style_color("button", 0.13, 0.28, 0.42, 1.0)
    geodepy.imgui_push_style_color("button_hovered", 0.18, 0.40, 0.58, 1.0)
    geodepy.imgui_push_style_color("frame_bg", 0.12, 0.16, 0.22, 1.0)
    geodepy.imgui_push_style_var("window_rounding", 10)
    geodepy.imgui_push_style_var("frame_rounding", 5)
    geodepy.imgui_push_style_var_vec2("window_padding", 14, 12)
    geodepy.imgui_push_style_var_vec2("item_spacing", 7, 6)

    _draw_workspace()

    geodepy.imgui_pop_style_var(4)
    geodepy.imgui_pop_style_color(7)


@geodepy.on_load
def on_load():
    geodepy.log("Layout Studio foundation loaded")
