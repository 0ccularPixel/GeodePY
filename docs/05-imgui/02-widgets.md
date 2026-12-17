# 5.2 Widgets and persistent state

Available helpers include windows, text, buttons, checkboxes, sliders, progress bars, layout spacing, cursor positioning, colored text, and scoped style stacks.

Checkbox and slider values must be existing local variables. Slider helpers convert between the DSL's native scalar type and ImGui's float/int widget types.

The draw handler runs every frame. Ordinary local variables are recreated each invocation. Use Geode settings or saved values for persistent state, and keep expensive computation, disk access and network operations out of the draw callback.

---

| [Prev Page](01-setup.md) | 5.2 - Widgets | [Next Page](03-example.md) |
|:---|:---:|---:|

## Theming and layout

GeodePy exposes named Dear ImGui colors and style variables, so you do not need to memorise ImGui enum numbers.

~~~python
geodepy.imgui_push_style_color("window_bg", 0.10, 0.07, 0.16, 0.98)
geodepy.imgui_push_style_color("button", 0.30, 0.16, 0.48)
geodepy.imgui_push_style_color("button_hovered", 0.48, 0.28, 0.72)
geodepy.imgui_push_style_var("window_rounding", 16)
geodepy.imgui_push_style_var("frame_rounding", 9)

geodepy.imgui_set_next_window_size(520, 620)
if geodepy.imgui_begin("Shatter"):
    geodepy.imgui_text_colored("SHATTER", 0.82, 0.68, 1.0)
    geodepy.imgui_spacing()
    geodepy.imgui_bullet_text("BREAK BEYOND THE INDEX")

geodepy.imgui_end()
geodepy.imgui_pop_style_var(2)
geodepy.imgui_pop_style_color(3)
~~~

**Color names:** `text`, `text_disabled`, `window_bg`, `child_bg`, `popup_bg`, `border`, `frame_bg`, `frame_bg_hovered`, `frame_bg_active`, `title_bg`, `title_bg_active`, `button`, `button_hovered`, `button_active`, `header`, `header_hovered`, `header_active`, `check_mark`, `slider_grab`, `slider_grab_active`, `separator`, `scrollbar_bg`, `scrollbar_grab`.

**Scalar style variables:** `alpha`, `disabled_alpha`, `window_rounding`, `child_rounding`, `frame_rounding`, `popup_rounding`, `scrollbar_rounding`, `grab_rounding`, `window_border_size`, `child_border_size`, `popup_border_size`, `frame_border_size`, `indent_spacing`, `scrollbar_size`, `grab_min_size`.

Always balance each push with a corresponding pop. This keeps the theme scoped to the UI you intend to style.


## Advanced layout and navigation widgets

The extended widget set supports scrollable regions, editable search text, combo selectors, tabs, tables and item tooltips:

~~~python
query = geodepy.get_saved("search-query", "")
selected_index = 0
indexes = ["OpenGeode", "Geode"]

if geodepy.imgui_begin("Shatter"):
    if geodepy.imgui_begin_child("results", 0, 360, True):
        if geodepy.imgui_input_text("Search", query):
            geodepy.set_saved("search-query", query)

        if geodepy.imgui_combo("Index", selected_index, indexes):
            geodepy.log(f"Selected index: {selected_index}")

        if geodepy.imgui_begin_tab_bar("sections"):
            if geodepy.imgui_begin_tab_item("Mods"):
                geodepy.imgui_text("Scrollable mod results go here.")
                geodepy.imgui_end_tab_item()
            geodepy.imgui_end_tab_bar()

        if geodepy.imgui_begin_table("mod-list", 2):
            geodepy.imgui_table_next_row()
            geodepy.imgui_table_next_column()
            geodepy.imgui_text("Mod name")
            geodepy.imgui_table_next_column()
            geodepy.imgui_text_disabled("Version")
            geodepy.imgui_end_table()
        geodepy.imgui_end_child()
geodepy.imgui_end()
~~~

- `imgui_begin_child(id, width, height, border)` / `imgui_end_child()`: scrollable child region. Always end a child after beginning it, including when its contents are clipped.
- `imgui_input_text(label, local_string)`: edits an existing local string (up to 1023 bytes). Persist it with `get_saved` / `set_saved` or settings because draw-handler locals are recreated every frame.
- `imgui_combo(label, selected_index, string_list)`: updates an integer local index from a local list of strings.
- `imgui_begin_tab_bar`, `imgui_begin_tab_item`, `imgui_end_tab_item`, `imgui_end_tab_bar`: tab navigation. End a tab item only when its begin call returns true.
- `imgui_begin_table(id, columns)`, `imgui_table_next_row()`, `imgui_table_next_column()`, `imgui_end_table()`: basic bordered, alternating-row tables.
- `imgui_set_tooltip(text)`: tooltip for the last item. `imgui_text_disabled(text)`, `imgui_set_next_item_width(width)` and `imgui_dummy(width, height)` are small layout helpers.

The input helper uses a fixed 1024-byte native buffer. It is suitable for short search strings, not large text documents. Keep begin/end pairs balanced: child, tab-bar, tab-item and table scopes must be closed correctly.


Use `imgui_push_style_var_vec2(name, x, y)` for two-dimensional spacing and alignment values:

~~~python
geodepy.imgui_push_style_var_vec2("window_padding", 18, 14)
geodepy.imgui_push_style_var_vec2("frame_padding", 10, 6)
geodepy.imgui_push_style_var_vec2("item_spacing", 8, 7)
~~~

Supported vector names: `window_padding`, `frame_padding`, `item_spacing`, `item_inner_spacing`, `cell_padding`, `touch_extra_padding`, `button_text_align`, and `selectable_text_align`. Additional named palette colors include table header/borders/row backgrounds, navigation highlight and modal dim background.


## Advanced selection and color controls

The extended input API includes placeholder search fields, selectable rows, radio groups and an RGB editor:

~~~python
query = "mods"
active_index = geodepy.get_saved("selected-index", 0)
accent_red = 0.42
accent_green = 0.25
accent_blue = 0.62

if geodepy.imgui_input_text_hint("##search", "Search mods...", query):
    geodepy.set_saved("query", query)

if geodepy.imgui_selectable("Example Mod", False):
    geodepy.log("Row selected")

if geodepy.imgui_radio_button("OpenGeode", active_index, 0):
    geodepy.set_saved("selected-index", active_index)
if geodepy.imgui_radio_button("Geode", active_index, 1):
    geodepy.set_saved("selected-index", active_index)

if geodepy.imgui_color_edit3("Accent", accent_red, accent_green, accent_blue):
    geodepy.log("Accent changed")
~~~

- `imgui_input_text_hint(label, hint, local_string)` adds a placeholder without changing the fixed 1024-byte input buffer.
- `imgui_selectable(label, selected=False)` draws a full-width selectable row and returns whether it was clicked. Use persistent state to remember which row is selected.
- `imgui_radio_button(label, selected_index, value)` updates the local integer when clicked.
- `imgui_color_edit3(label, red, green, blue)` edits three existing local float variables in place.
- `imgui_set_next_window_size_constraints(min_w, min_h, max_w, max_h)` constrains a window's next size.
- `imgui_begin_disabled(condition=True)` / `imgui_end_disabled()` scopes disabled controls.
- `imgui_push_id(value)` / `imgui_pop_id()` scopes IDs when rendering repeated labels.

Always pair begin/end and push/pop calls. A selected row is only UI state; it does not automatically change a Geode Loader setting or active index. For Shatter, keep the highlighted index separate from the active index and only change the latter when the user presses **Use** and the actual Geode index-switch operation succeeds.
