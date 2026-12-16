# 5.2 Widgets and persistent state

Available helpers include imgui_begin, imgui_end, imgui_text, imgui_text_wrapped, imgui_button, imgui_checkbox, imgui_slider_float, imgui_slider_int, imgui_separator, imgui_same_line, imgui_collapsing_header, imgui_set_next_window_size and imgui_progress_bar.

Checkbox and slider values must be existing local variables. Slider helpers convert between the DSL's native scalar type and ImGui's float/int widget types.

The draw handler runs every frame. Ordinary local variables are recreated each invocation. Use Geode settings or saved values for persistent state, and keep expensive computation, disk access and network operations out of the draw callback.

---

| [Prev Page](01-setup.md) | 5.2 - Widgets | [Next Page](03-example.md) |
|:---|:---:|---:|
