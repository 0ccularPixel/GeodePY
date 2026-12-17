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

**Style variables:** `alpha`, `disabled_alpha`, `window_rounding`, `child_rounding`, `frame_rounding`, `popup_rounding`, `scrollbar_rounding`, `grab_rounding`, `window_border_size`, `child_border_size`, `popup_border_size`, `frame_border_size`, `indent_spacing`, `scrollbar_size`, `grab_min_size`.

Always balance each push with a corresponding pop. This keeps the theme scoped to the UI you intend to style.
