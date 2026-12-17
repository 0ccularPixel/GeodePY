from geodepy.compiler import compile_source
from geodepy.diagnostics import GeodePyError


def _compile(body: str) -> str:
    source = """
import geodepy
geodepy.name = "Transpiler Test"
geodepy.id = "test.transpiler"

@geodepy.on_click
def pressed():
""" + "\n".join("    " + line for line in body.strip("\n").splitlines()) + """

@geodepy.on_menu
def menu():
    geodepy.button("Run", on_click=pressed)

@geodepy.on_load
def on_load():
    geodepy.log("ready")
"""
    return compile_source(source)["cpp"]


def test_local_variables_and_augmented_assignment_are_native():
    cpp = _compile("""
count = 0
count += 2
geodepy.log(f"Count: {count}")
""")
    assert "long long gpy_count{};" in cpp
    assert "gpy_count = 0;" in cpp
    assert "gpy_count += 2;" in cpp
    assert 'log::info(fmt::format("Count: {}", gpy_count));' in cpp


def test_if_else_and_boolean_conditions_are_native():
    cpp = _compile("""
enabled = True
if enabled and 3 > 2:
    geodepy.alert("Enabled", "It is enabled")
else:
    geodepy.alert("Disabled", "It is disabled")
""")
    assert "if ((gpy_enabled && (3 > 2))) {" in cpp
    assert 'FLAlertLayer::create("Enabled", "It is enabled", "OK")->show();' in cpp
    assert "} else {" in cpp
    assert 'FLAlertLayer::create("Disabled", "It is disabled", "OK")->show();' in cpp


def test_for_range_and_while_loops_are_native():
    cpp = _compile("""
total = 0
for index in range(1, 4):
    total += index
while total < 10:
    total += 1
""")
    assert "long long gpy_index{};" in cpp
    assert "for (gpy_index = 1; gpy_index < 4; gpy_index += 1) {" in cpp
    assert "while ((gpy_total < 10)) {" in cpp


def test_negative_range_step_is_supported():
    cpp = _compile("""
for index in range(3, 0, -1):
    geodepy.log(f"Index {index}")
""")
    assert "for (gpy_index = 3; gpy_index > 0; gpy_index -= 1) {" in cpp


def test_return_break_and_continue_are_native():
    cpp = _compile("""
for index in range(5):
    if index == 2:
        continue
    if index == 4:
        break
return
""")
    assert "continue;" in cpp
    assert "break;" in cpp
    assert "return;" in cpp


def test_unsupported_python_expression_has_source_diagnostic():
    source = """
import geodepy
geodepy.name = "Bad"
geodepy.id = "test.bad"
@geodepy.on_load
def on_load():
    value = [1, 2, 3]
"""
    try:
        compile_source(source, "unsupported.py")
    except Exception as error:
        assert "unsupported.py" in str(error)
        assert "Expression List" in str(error)
    else:
        raise AssertionError("Expected unsupported-expression diagnostic")


def test_multiple_geode_log_levels_are_lowered():
    cpp = _compile("""
geodepy.debug("debug")
geodepy.warn("warning")
geodepy.error("failure")
""")
    assert 'log::debug("debug");' in cpp
    assert 'log::warn("warning");' in cpp
    assert 'log::error("failure");' in cpp


def test_common_python_numeric_and_string_builtins_are_lowered():
    cpp = _compile("""
absolute = abs(-4)
largest = max(absolute, min(10, 6))
ratio = 5 / 2
whole = 5 // 2
length = len("Geode")
message = str(largest)
rounded = round(ratio)
power = pow(2, 3)
geodepy.log(f"{message}: {length}, {whole}, {rounded}, {power}")
""")
    assert "std::abs((-4))" in cpp
    assert "std::max(gpy_absolute, std::min(10, 6))" in cpp
    assert "static_cast<double>(5) / static_cast<double>(2)" in cpp
    assert "std::floor(static_cast<double>(5) / static_cast<double>(2))" in cpp
    assert 'std::string("Geode").size()' in cpp
    assert "std::to_string(gpy_largest)" in cpp
    assert "std::round(gpy_ratio)" in cpp
    assert "std::pow(2, 3)" in cpp


def test_conditional_expression_and_floating_modulo_are_lowered():
    cpp = _compile("""
ratio = 7.5
label = "fast" if ratio > 5.0 else "slow"
remainder = ratio % 2.0
geodepy.log(label)
""")
    assert '("fast" if' not in cpp
    assert 'gpy_label = ((gpy_ratio > 5.0) ? "fast" : "slow");' in cpp
    assert "std::fmod(gpy_ratio, 2.0)" in cpp


def test_f_string_format_specifiers_are_preserved():
    cpp = _compile("""
ratio = 3.14159
geodepy.log(f"Ratio: {ratio:.2f}")
""")
    assert 'fmt::format("Ratio: {:.2f}", gpy_ratio)' in cpp


def test_native_cpp_escape_fstrings_interpolate_compiled_variables():
    cpp = _compile("""
count = 7
enabled = True
geodepy.cpp(f'if ({enabled}) {{ log::info("Count: {{}}", {count}); }}')
""")
    assert "if (gpy_enabled) { log::info(\"Count: {}\", gpy_count); }" in cpp


def test_is_toggled_reports_new_state_inside_click_callback():
    source = '''
import geodepy
geodepy.name = "Toggle test"
geodepy.id = "test.toggle"
@geodepy.on_menu
def menu():
    geodepy.toggle("Enabled", id="enabled-toggle", on_click=pressed)
@geodepy.on_click
def pressed():
    if geodepy.is_toggled("enabled-toggle"):
        geodepy.log("Feature enabled")
    else:
        geodepy.log("Feature disabled")
@geodepy.on_load
def on_load():
    pass
'''
    cpp = compile_source(source)["cpp"]
    assert '!static_cast<CCMenuItemToggler*>(this->getChildByIDRecursive("enabled-toggle"))->isToggled()' in cpp



def test_geode_sdk_native_node_factories_and_methods():
    source = """
import geodepy
geodepy.name = "Native controls"
geodepy.id = "test.native-controls"
@geodepy.on_click
def create_controls():
    panel = geodepy.nine_slice("square.png", 420, 300, 18)
    search = geodepy.text_input(320, "Search mods")
    scroll = geodepy.scroll_layer(420, 200)
    spinner = geodepy.loading_spinner(28)
    panel.add_child(search)
    panel.add_child(scroll)
    panel.add_child(spinner)
    search.set_filter("abcdefghijklmnopqrstuvwxyz0123456789-_.")
    search.set_max_char_count(80)
    search.set_string("hello")
    search.set_enabled(True)
    search.set_id("search-field")
    current_query = search.get_string()
    search.focus()
    scroll.add_scroll_child(spinner)
    scroll.set_default_list_layout(4)
    scroll.set_scroll_content_size(420, 900)
    scroll.scroll_to_top()
    panel.set_repeat_center(False)
    results = geodepy.scene_node("search-results")
    results.remove_all_children()
@geodepy.on_menu
def menu():
    geodepy.button("Build", on_click=create_controls)
@geodepy.on_load
def on_load():
    pass
"""
    from geodepy.compiler import compile_source
    cpp = compile_source(source, "sdk_nodes.py")["cpp"]
    assert "geode::NineSlice::createWithSpriteFrameName" in cpp
    assert "geode::TextInput::create" in cpp
    assert "geode::ScrollLayer::create" in cpp
    assert "geode::LoadingSpinner::create" in cpp
    assert "m_contentLayer->addChild" in cpp
    assert "createDefaultListLayout" in cpp
    assert "m_contentLayer->setContentSize" in cpp
    assert "setMaxCharCount" in cpp
    assert "getString()" in cpp
    assert "gpyInput->setEnabled(true)" in cpp
    assert 'getChildByIDRecursive("search-results")' in cpp
    assert "removeAllChildrenWithCleanup(true)" in cpp


def test_native_matjson_parse_and_typed_accessors():
    cpp = _compile("""
payload = geodepy.json_parse('{"mods":[{"name":"Example"}],"enabled":true,"count":3}')
name = geodepy.json_get_string(payload, "name", "unknown")
count = geodepy.json_get_int(payload, "count", 0)
ratio = geodepy.json_get_number(payload, "ratio", 1.5)
enabled = geodepy.json_get_bool(payload, "enabled", False)
has_count = geodepy.json_has(payload, "count")
size = geodepy.json_size(payload)
first = geodepy.json_string_at(payload, 0, "missing")
encoded = geodepy.json_dump(payload)
geodepy.log(f"{name} {count} {ratio} {enabled} {has_count} {size} {first} {encoded}")
""")
    assert "#include <matjson.hpp>" in cpp
    assert "matjson::parse(" in cpp
    assert "gpyField.unwrap().as<std::string>()" in cpp
    assert "gpyField.unwrap().as<long long>()" in cpp
    assert "gpyField.unwrap().as<double>()" in cpp
    assert "gpyField.unwrap().as<bool>()" in cpp
    assert ".contains(" in cpp
    assert ".size()" in cpp
    assert ".dump(static_cast<int>(" in cpp

def test_mod_save_directory_file_helpers():
    cpp = _compile("""
contents = geodepy.read_file("cache/data.json", "{}")
saved = geodepy.write_file("cache/data.json", contents)
geodepy.log(contents)
""")
    assert "#include <Geode/utils/file.hpp>" in cpp
    assert "geode::utils::file::readString(Mod::get()->getSaveDir()" in cpp
    assert "geode::utils::file::writeString(Mod::get()->getSaveDir()" in cpp

def test_textinput_enter_callback_uses_geode_enter_callback():
    source = """
import geodepy
geodepy.name = "Text enter"
geodepy.id = "test.text-enter"
@geodepy.on_text_change
def submitted(value):
    geodepy.log(value)
@geodepy.on_click
def build():
    field = geodepy.text_input(240, "Search")
    field.set_enter_callback(submitted)
@geodepy.on_menu
def menu():
    geodepy.button("Build", on_click=build)
@geodepy.on_load
def on_load():
    pass
"""
    cpp = compile_source(source)["cpp"]
    assert "setEnterCallback" in cpp
    assert "gpy_text_change_submitted(value)" in cpp


def test_expanded_node_inspection_and_child_management():
    source = """
import geodepy
geodepy.name = "Node API expansion"
geodepy.id = "test.node-api-expansion"
@geodepy.on_click
def inspect_nodes():
    root = geodepy.node("root")
    child = root.child_by_id("child")
    recursive = root.child_by_id_recursive("deep-child")
    selected = root.query_selector("content > item")
    child.set_user_flag("geodepy-test")
    flag = child.get_user_flag("geodepy-test")
    root.insert_before(selected, child)
    root.insert_after(selected, child)
    tagged = root.child_by_tag(42)
    indexed = root.child_at(0)
    geode_indexed = root.child_by_index(1)
    ancestor = child.has_ancestor(root)
    parent = child.parent()
    ignores_anchor = root.is_ignore_anchor_point_for_position()
    vertex_z = root.vertex_z()
    count = root.children_count()
    identifier = root.get_id()
    tag = root.tag()
    running = root.is_running()
    sx = root.scale_x()
    sy = root.scale_y()
    rx = root.rotation_x()
    ry = root.rotation_y()
    skew = root.skew_x()
    cascade = root.is_cascade_opacity_enabled()
    root.add_child(child, 3, 42)
    root.reorder_child(tagged, 5)
    root.remove_child(indexed)
    root.remove_child_by_tag(42)
    root.remove_child_by_id("old-child")
    root.sort_children()
    root.set_position_x(12)
    root.set_position_y(24)
    root.set_vertex_z(2)
    root.offset_position(3, 4)
    root.apply_scale(1.1)
    root.ignore_anchor_point_for_position(True)
    root.set_scale_x(1.2)
    root.set_scale_y(0.8)
    root.set_rotation_x(10)
    root.set_rotation_y(20)
    root.set_skew_x(2)
    root.set_skew_y(3)
    root.set_tag(7)
    root.set_cascade_opacity(True)
    root.set_cascade_color(True)
    root.cleanup()
@geodepy.on_menu
def menu():
    geodepy.button("Inspect", on_click=inspect_nodes)
@geodepy.on_load
def on_load():
    pass
"""
    cpp = compile_source(source, "node_api_expansion.py")["cpp"]
    assert 'getChildByID("child")' in cpp
    assert 'getChildByIDRecursive("deep-child")' in cpp
    assert 'getChildByIndex(static_cast<int>(1))' in cpp
    assert "hasAncestor(gpy_root)" in cpp
    assert "getParent()" in cpp
    assert "isIgnoreAnchorPointForPosition()" in cpp
    assert "getVertexZ()" in cpp
    assert "setPositionX(static_cast<float>(12))" in cpp
    assert "setPositionY(static_cast<float>(24))" in cpp
    assert "setVertexZ(static_cast<float>(2))" in cpp
    assert "offsetPosition(static_cast<float>(3), static_cast<float>(4))" in cpp
    assert "applyScale(static_cast<float>(1.1))" in cpp
    assert "ignoreAnchorPointForPosition(true)" in cpp
    assert 'querySelector("content > item")' in cpp
    assert 'setUserFlag("geodepy-test", true)' in cpp
    assert 'getUserFlag("geodepy-test")' in cpp
    assert "insertBefore(gpy_selected, gpy_child)" in cpp
    assert "insertAfter(gpy_selected, gpy_child)" in cpp
    assert "getChildByTag(static_cast<int>(42))" in cpp
    assert "getChildrenCount()" in cpp
    assert "getScaleX()" in cpp
    assert "getRotationY()" in cpp
    assert "getID()" in cpp
    assert "addChild(gpy_child, static_cast<int>(3), static_cast<int>(42))" in cpp
    assert "reorderChild(gpy_tagged, static_cast<int>(5))" in cpp
    assert "removeChild(gpy_indexed, true)" in cpp
    assert "removeChildByTag(static_cast<int>(42), true)" in cpp
    assert 'removeChildByID("old-child")' in cpp
    assert "setCascadeOpacityEnabled(true)" in cpp
    assert "setCascadeColorEnabled(true)" in cpp
    assert "sortAllChildren()" in cpp
    assert "cleanup()" in cpp


def test_rgba_and_sprite_node_operations_are_type_checked():
    cpp = _compile("""
node = geodepy.node("maybe-rgba")
node.set_opacity(180)
node.set_color(255, 220, 80)
node.set_cascade_opacity(True)
node.set_cascade_color(True)
node.set_flip(True, False)
""")
    assert "typeinfo_cast<CCNodeRGBA*>" in cpp
    assert "typeinfo_cast<CCSprite*>" in cpp
    assert "static_cast<CCNodeRGBA*>" not in cpp


def test_geode_mouse_position_helpers():
    cpp = _compile("""
x = geodepy.mouse_x()
y = geodepy.mouse_y()
geodepy.set_mouse_position(x, y)
""")
    assert "geode::cocos::getMousePos().x" in cpp
    assert "geode::cocos::getMousePos().y" in cpp
    assert "geode::cocos::setMousePos(CCPointMake(gpy_x, gpy_y))" in cpp


def test_geode_clipboard_and_game_controls():
    cpp = _compile("""
contents = geodepy.clipboard_read()
written = geodepy.clipboard_write(contents)
geodepy.exit_game(False)
geodepy.restart_game()
""")
    assert "geode::utils::clipboard::read()" in cpp
    assert "geode::utils::clipboard::write(gpy_contents)" in cpp
    assert "geode::utils::game::exit(false)" in cpp
    assert "geode::utils::game::restart(true)" in cpp


def test_resource_sprites_use_geode_sprite_prefix_and_register_icon_metadata():
    source = '''
import geodepy
geodepy.name = "Resource sprites"
geodepy.id = "test.resource-sprites"
geodepy.icon = "resources/icon.png"

@geodepy.on_menu
def menu():
    geodepy.sprite("resources/icon.png", id="menu-icon")
    geodepy.image_button("button.png", on_click=pressed)

@geodepy.on_click
def pressed():
    icon = geodepy.sprite_file("resources/icon.png")
    icon.set_scale(0.8)

@geodepy.on_load
def on_load():
    pass
'''
    result = compile_source(source, "resources.py")
    assert result["metadata"]["icon"] == "resources/icon.png"
    assert 'CCSprite::create("icon.png"_spr)' in result["cpp"]
    assert 'CCSprite::create("button.png"_spr)' in result["cpp"]


def test_compile_project_registers_image_resources_and_copies_mod_icon(tmp_path):
    import json
    from geodepy.compiler import compile_project

    (tmp_path / "resources").mkdir()
    icon_bytes = b"\\x89PNG\\r\\n\\x1a\\nimage-data"
    (tmp_path / "resources" / "icon.png").write_bytes(icon_bytes)
    (tmp_path / "resources" / "button.png").write_bytes(icon_bytes)
    (tmp_path / "mod.json").write_text(json.dumps({
        "geode": "6.1.0", "gd": {"win": "2.2091"}, "id": "test.resources",
        "name": "Resources", "version": "v1.0.0", "developer": "Test",
        "dependencies": {},
    }), encoding="utf-8")
    (tmp_path / "CMakeLists.txt").write_text(
        "cmake_minimum_required(VERSION 3.21)\\nproject(Test)\\nadd_library(Test SHARED)\\nsetup_geode_mod(\u0024{PROJECT_NAME})\\n",
        encoding="utf-8",
    )
    (tmp_path / "about.md").write_text("# Resources\\n", encoding="utf-8")
    (tmp_path / "main.py").write_text('''
import geodepy
geodepy.name = "Resources"
geodepy.id = "test.resources"
geodepy.icon = "resources/icon.png"
@geodepy.on_menu
def menu():
    geodepy.sprite("resources/icon.png")
    geodepy.image_button("button.png", on_click=pressed)
@geodepy.on_click
def pressed():
    image = geodepy.sprite_file("resources/icon.png")
@geodepy.on_load
def on_load():
    pass
''', encoding="utf-8")

    compile_project(tmp_path)

    manifest = json.loads((tmp_path / "mod.json").read_text(encoding="utf-8"))
    assert manifest["resources"]["sprites"] == [
        "resources/icon.png", "resources/button.png"
    ]
    assert (tmp_path / "logo.png").read_bytes() == icon_bytes



def test_quality_of_life_math_and_random_helpers():
    cpp = _compile("""
x = geodepy.center_x()
y = geodepy.center_y()
limited = geodepy.clamp(120, 0, 100)
middle = geodepy.lerp(0, 100, 0.25)
gap = geodepy.distance(0, 0, 3, 4)
lucky = geodepy.random_chance(25)
quotes = ["one", "two", "three"]
picked = geodepy.random_choice(quotes)
geodepy.log(f"{x}, {y}, {limited}, {middle}, {gap}, {lucky}, {picked}")
""")
    assert "getWinSize().width / 2.0f" in cpp
    assert "getWinSize().height / 2.0f" in cpp
    assert "std::clamp(" in cpp
    assert "std::hypot(" in cpp
    assert "RAND_MAX" in cpp
    assert "if (gpy_quotes.empty()) return std::string{}" in cpp
    assert "gpy_quotes.size()" in cpp


def test_imgui_theming_and_layout_helpers():
    source = '''
import geodepy
geodepy.name = "ImGui Theme Test"
geodepy.id = "test.imgui-theme"
@geodepy.on_imgui
def draw():
    geodepy.imgui_push_style_color("window_bg", 0.12, 0.08, 0.2, 0.98)
    geodepy.imgui_push_style_color("button_hovered", 0.5, 0.2, 0.8)
    geodepy.imgui_push_style_var("window_rounding", 14)
    geodepy.imgui_push_style_var("frame_rounding", 8)
    geodepy.imgui_push_style_var_vec2("window_padding", 18, 14)
    geodepy.imgui_set_next_window_pos(100, 80)
    geodepy.imgui_set_next_window_bg_alpha(0.95)
    geodepy.imgui_text_colored("SHATTER", 0.8, 0.6, 1.0)
    geodepy.imgui_spacing()
    geodepy.imgui_bullet_text("BREAK BEYOND THE INDEX")
    geodepy.imgui_indent(12)
    geodepy.imgui_unindent(12)
    geodepy.imgui_set_cursor_pos(20, 30)
    geodepy.imgui_pop_style_var(3)
    geodepy.imgui_pop_style_color(2)
@geodepy.on_load
def on_load():
    pass
'''
    cpp = compile_source(source)["cpp"]
    assert "ImGui::PushStyleColor(ImGuiCol_WindowBg" in cpp
    assert "ImGui::PushStyleColor(ImGuiCol_ButtonHovered" in cpp
    assert "ImGui::PushStyleVar(ImGuiStyleVar_WindowRounding" in cpp
    assert "ImGui::PushStyleVar(ImGuiStyleVar_FrameRounding" in cpp
    assert "ImGui::PushStyleVar(ImGuiStyleVar_WindowPadding, ImVec2" in cpp
    assert "ImGui::SetNextWindowPos(ImVec2" in cpp
    assert "ImGui::TextColored(ImVec4" in cpp
    assert "ImGui::BulletText" in cpp
    assert "ImGui::PopStyleVar(static_cast<int>(3))" in cpp
    assert "ImGui::PopStyleColor(static_cast<int>(2))" in cpp



def test_native_shatter_index_factories():
    source = """
import geodepy
geodepy.name = "Native index shell"
geodepy.id = "test.native-index-shell"
@geodepy.on_click
def build():
    panel = geodepy.panel("square.png", 700, 520, 18)
    search = geodepy.search_field(420, "Search mods")
    results = geodepy.list_view(650, 360)
    panel.add_child(search)
    panel.add_child(results)
    results.set_default_list_layout(6)
    results.set_scroll_content_size(650, 1200)
    search.set_filter("abcdefghijklmnopqrstuvwxyz0123456789-_.")
@geodepy.on_menu
def menu():
    geodepy.button("Open", on_click=build)
@geodepy.on_load
def on_load():
    pass
"""
    cpp = compile_source(source, "native_index_shell.py")["cpp"]
    assert "geode::NineSlice::createWithSpriteFrameName" in cpp
    assert "geode::TextInput::create" in cpp
    assert "geode::ScrollLayer::create" in cpp
    assert "createDefaultListLayout" in cpp
    assert "setContentSize(CCSizeMake(650, 1200))" in cpp


def test_imgui_advanced_index_widgets():
    source = '''
import geodepy
geodepy.name = "Advanced ImGui"
geodepy.id = "test.advanced-imgui"
@geodepy.on_imgui
def draw():
    query = geodepy.get_saved("query", "")
    selected = 0
    indexes = ["OpenGeode", "Geode"]
    if geodepy.imgui_begin("Shatter"):
        if geodepy.imgui_begin_child("content", 0, 300, True):
            if geodepy.imgui_input_text("Search", query):
                geodepy.set_saved("query", query)
            if geodepy.imgui_combo("Index", selected, indexes):
                geodepy.log(selected)
            if geodepy.imgui_begin_tab_bar("sections"):
                if geodepy.imgui_begin_tab_item("Mods"):
                    geodepy.imgui_text("Mod list")
                    geodepy.imgui_end_tab_item()
                geodepy.imgui_end_tab_bar()
            if geodepy.imgui_begin_table("results", 2):
                geodepy.imgui_table_next_row()
                geodepy.imgui_table_next_column()
                geodepy.imgui_text("Name")
                geodepy.imgui_table_next_column()
                geodepy.imgui_text_disabled("Version")
                geodepy.imgui_end_table()
            geodepy.imgui_end_child()
        geodepy.imgui_end()
@geodepy.on_load
def on_load():
    pass
'''
    cpp = compile_source(source, "advanced_imgui.py")["cpp"]
    assert "ImGui::BeginChild" in cpp
    assert "ImGuiChildFlags_Borders" in cpp
    assert "ImGui::InputText" in cpp
    assert "std::snprintf" in cpp
    assert "ImGui::Combo" in cpp
    assert "ImGui::BeginTabBar" in cpp
    assert "ImGui::BeginTabItem" in cpp
    assert "ImGui::BeginTable" in cpp
    assert "ImGui::TableNextRow" in cpp
    assert "ImGui::TableNextColumn" in cpp
    assert "ImGui::TextDisabled" in cpp



def test_native_select_list_selector_and_callback():
    source = """
import geodepy
geodepy.name = "Native selector"
geodepy.id = "test.native-selector"
@geodepy.on_select
def selected(value, index):
    geodepy.log(f"Selected {value} at {index}")
@geodepy.on_click
def build():
    indexes = ["OpenGeode", "Geode"]
    picker = geodepy.selector(260, indexes, selected)
    picker.set_position(0, 0)
@geodepy.on_menu
def menu():
    geodepy.button("Select index", on_click=build)
@geodepy.on_load
def on_load():
    pass
"""
    cpp = compile_source(source, "native_selector.py")["cpp"]
    assert "#include <Geode/ui/SelectList.hpp>" in cpp
    assert "geode::SelectList<std::string>::create" in cpp
    assert "gpy_select_change_selected(value, index)" in cpp
    assert "static void gpy_select_change_selected(std::string const& value, size_t index)" in cpp
    assert "Selected {} at {}" in cpp



def test_shatter_index_shell_example_compiles():
    from pathlib import Path

    example = Path(__file__).resolve().parents[1] / "examples" / "shatter_index_shell" / "main.py"
    compile_source(example.read_text(encoding="utf-8"), str(example))



def test_expanded_imgui_inputs_selection_and_color_editor_compile():
    source = '''
import geodepy
geodepy.name = "ImGui Extended Controls"
geodepy.id = "test.imgui-extended"
@geodepy.on_imgui
def draw():
    query = "mods"
    selected = 1
    red = 0.4
    green = 0.5
    blue = 0.6
    geodepy.imgui_set_next_window_size_constraints(400, 300, 900, 800)
    if geodepy.imgui_begin("Controls"):
        if geodepy.imgui_input_text_hint("Search", "Search mods...", query):
            geodepy.log(query)
        if geodepy.imgui_selectable("First row", False):
            geodepy.log("selected")
        if geodepy.imgui_radio_button("OpenGeode", selected, 0):
            geodepy.log("index changed")
        if geodepy.imgui_color_edit3("Accent", red, green, blue):
            geodepy.log("color changed")
        geodepy.imgui_begin_disabled(True)
        geodepy.imgui_text("Disabled")
        geodepy.imgui_end_disabled()
        geodepy.imgui_push_id("row-1")
        if geodepy.imgui_button("Open"):
            geodepy.log("opened")
        geodepy.imgui_pop_id()
    geodepy.imgui_end()
@geodepy.on_load
def on_load():
    pass
'''
    cpp = compile_source(source)["cpp"]
    assert "ImGui::InputTextWithHint" in cpp
    assert "ImGui::Selectable" in cpp
    assert "ImGui::RadioButton" in cpp
    assert "ImGui::ColorEdit3" in cpp
    assert "ImGui::SetNextWindowSizeConstraints" in cpp
    assert "ImGui::BeginDisabled(true)" in cpp
    assert "ImGui::EndDisabled()" in cpp
    assert "ImGui::PushID" in cpp
    assert "ImGui::PopID()" in cpp



def test_native_geode_button_factory_and_flat_node_ids():
    source = '''
import geodepy
geodepy.name = "Native Button"
geodepy.id = "test.native-button"
@geodepy.on_button
def pressed():
    geodepy.log("button pressed")
@geodepy.on_click
def build():
    button = geodepy.button_node("Open Shatter", pressed)
    button.set_button_animation("scale")
    button.set_scale_multiplier(0.92)
    button.set_touch_multiplier(1.25)
    button.set_move_offset(0, -2)
    button.set_swallow_touches(False)
    button.set_drag_cancel_distance(12)
    button.set_button_touch_priority(-500)
    button.set_button_selected_duration(0.08)
    button.set_button_unselected_duration(0.12)
    button.set_button_enabled(True)
    geodepy.log(button.get_id())
@geodepy.on_menu
def menu():
    geodepy.button("Build", on_click=build)
@geodepy.on_load
def on_load():
    pass
'''
    cpp = compile_source(source, "native_button.py")["cpp"]
    assert "#include <Geode/ui/Button.hpp>" in cpp
    assert "geode::Button::createWithLabel" in cpp
    assert "gpy_button_pressed()" in cpp
    assert "setTouchMultiplier" in cpp
    assert "setMoveOffset(CCPointMake" in cpp
    assert "setDragCancelDistance" in cpp


def test_native_geode_list_view_uses_real_sdk_listview():
    source = '''
import geodepy
geodepy.name = "Native ListView"
geodepy.id = "test.native-list-view"
@geodepy.on_click
def build():
    title = geodepy.label_node("First result")
    subtitle = geodepy.label_node("Second result")
    rows = [title, subtitle]
    results = geodepy.native_list_view(rows, 48, 640, 360)
    results.set_list_primary_color(30, 30, 40)
    results.set_list_secondary_color(40, 40, 52)
    results.set_list_cell_opacity(240)
    results.set_list_border_color(100, 90, 130, 255)
@geodepy.on_menu
def menu():
    geodepy.button("Build list", on_click=build)
@geodepy.on_load
def on_load():
    pass
'''
    cpp = compile_source(source, "native_list_view.py")["cpp"]
    assert "#include <Geode/ui/ListView.hpp>" in cpp
    assert "geode::ListView::create" in cpp
    assert "CCArray::create()" in cpp
    assert "setPrimaryCellColor" in cpp
    assert "setSecondaryCellColor" in cpp
    assert "setCellBorderColor" in cpp


def test_node_ids_layers_are_available_at_geodepy_root():
    source = '''
import geodepy
geodepy.name = "Flat Node IDs"
geodepy.id = "test.flat-node-ids"
@geodepy.on_click
def inspect():
    play_button = geodepy.PauseLayer.play_button
    geodepy.log(play_button)
@geodepy.on_menu
def menu():
    geodepy.button("Inspect", on_click=inspect)
@geodepy.on_load
def on_load():
    pass
'''
    cpp = compile_source(source, "flat_node_ids.py")["cpp"]
    assert '"play-button"' in cpp


def test_direct_get_node_id_lookup_compiles_to_literal():
    source = '''
import geodepy
geodepy.name = "Node ID helper"
geodepy.id = "test.node-id-helper"
@geodepy.on_load
def on_load():
    button_id = geodepy.get_node_id("PauseLayer", "play_button")
    geodepy.log(button_id)
'''
    cpp = compile_source(source, "node_id_helper.py")["cpp"]
    assert '"play-button"' in cpp


def test_game_manager_variables_and_gameplay_state_apis_compile():
    source = '''
import geodepy
geodepy.name = "Native gameplay APIs"
geodepy.id = "test.native-gameplay-apis"
@geodepy.on_menu
def menu():
    geodepy.button("Inspect", on_click=inspect_game)
@geodepy.on_click
def inspect_game():
    enabled = geodepy.get_game_variable("0123", True)
    geodepy.set_game_variable("0123", enabled)
    amount = geodepy.get_int_game_variable("0124", 7)
    geodepy.set_int_game_variable("0124", amount)
    percent = geodepy.get_current_percent()
    percent_int = geodepy.get_current_percent_int()
    active = geodepy.is_gameplay_active()
    practice = geodepy.is_practice_mode()
    x = geodepy.get_player_x(1)
    y = geodepy.get_player_y(2)
    speed = geodepy.get_player_speed()
    dead = geodepy.is_player_dead(1)
    grounded = geodepy.is_player_on_ground(2)
    dashing = geodepy.is_player_dashing()
    flying = geodepy.is_player_flying(2)
    platformer = geodepy.is_player_platformer()
    geodepy.log(f"{enabled} {amount} {percent} {percent_int} {active} {practice} {x} {y} {speed} {dead} {grounded} {dashing} {flying} {platformer}")
@geodepy.on_load
def on_load():
    pass
'''
    cpp = compile_source(source, "native_gameplay_apis.py")["cpp"]
    assert "getGameVariableDefault" in cpp
    assert "setGameVariable" in cpp
    assert "getIntGameVariableDefault" in cpp
    assert "setIntGameVariable" in cpp
    assert "PlayLayer::get()" in cpp
    assert "getCurrentPercentInt" in cpp
    assert "m_isPracticeMode" in cpp
    assert "m_player2" in cpp
    assert "m_isDashing" in cpp
    assert "isFlying()" in cpp


def test_native_player_profile_apis_compile():
    source = '''
import geodepy
geodepy.name = "Native profile APIs"
geodepy.id = "test.native-profile-apis"
@geodepy.on_menu
def menu():
    geodepy.button("Profile", on_click=profile)
@geodepy.on_click
def profile():
    cube = geodepy.get_player_icon("cube")
    wave = geodepy.get_player_icon("wave")
    geodepy.set_player_icon("ufo", 4)
    primary = geodepy.get_player_color(1)
    secondary = geodepy.get_player_color(2)
    geodepy.set_player_color(2, 7)
    glow = geodepy.get_player_glow()
    geodepy.set_player_glow(True)
    trail = geodepy.get_player_trail()
    geodepy.set_player_trail(3)
    geodepy.set_player_ship_trail(2)
    fire = geodepy.get_player_ship_fire()
    death = geodepy.get_player_death_effect()
    geodepy.set_player_death_effect(5)
    jetpack = geodepy.get_player_jetpack()
    geodepy.set_player_jetpack(2)
    geodepy.log(f"{cube} {wave} {primary} {secondary} {glow} {trail} {fire} {death} {jetpack}")
@geodepy.on_load
def on_load():
    pass
'''
    cpp = compile_source(source, "native_profile_apis.py")["cpp"]
    assert "getPlayerFrame()" in cpp
    assert "getPlayerDart()" in cpp
    assert "setPlayerBird" in cpp
    assert "getPlayerColor2()" in cpp
    assert "setPlayerColor2" in cpp
    assert "getPlayerGlow()" in cpp
    assert "setPlayerShipStreak" in cpp
    assert "getPlayerDeathEffect()" in cpp
    assert "setPlayerJetpack" in cpp
    assert "getPlayerShipFire()" in cpp


def test_native_loader_and_mod_metadata_apis_compile():
    source = '''
import geodepy
geodepy.name = "Loader API"
geodepy.id = "test.loader-api"
@geodepy.on_load
def on_load():
    name = geodepy.get_mod_name("geode.loader")
    version = geodepy.get_mod_version("geode.loader")
    description = geodepy.get_mod_description("geode.loader")
    developers = geodepy.get_mod_developers("geode.loader")
    game = geodepy.get_game_version()
    geode = geodepy.get_geode_version()
    count = geodepy.get_all_mods_count()
    flag = geodepy.get_launch_flag("safe-mode")
    geodepy.log(f"{name} {version} {description} {game} {geode} {count} {flag}")
'''
    cpp = compile_source(source, "loader_api.py")["cpp"]
    assert "Loader::get()->getInstalledMod" in cpp
    assert "mod->getVersion().toVString()" in cpp
    assert "Loader::get()->getGameVersion()" in cpp
    assert "Loader::get()->getVersion().toVString()" in cpp
    assert "Loader::get()->getAllMods().size()" in cpp
    assert "Loader::get()->getLaunchFlag" in cpp


def test_imgui_extended_controls_example_compiles():
    from pathlib import Path
    example = Path(__file__).parents[1] / "examples" / "imgui_extended_controls" / "main.py"
    cpp = compile_source(example.read_text(encoding="utf-8"))["cpp"]
    assert "ImGui::InputTextWithHint" in cpp
    assert "ImGui::Selectable" in cpp
    assert "ImGui::RadioButton" in cpp
    assert "ImGui::ColorEdit3" in cpp
    assert "ImGui::BeginDisabled(true)" in cpp



def test_extended_node_handle_type_checks_sprite_and_label_operations():
    source = '''
import geodepy
geodepy.name = "Node Extensions"
geodepy.id = "test.node-extensions"
@geodepy.on_menu
def menu():
    geodepy.button("Run", on_click=run)
@geodepy.on_click
def run():
    item = geodepy.sprite_node("GJ_button_01.png")
    item.set_flip_x(True)
    item.set_flip_y(False)
    item.set_sprite_frame("GJ_button_02.png")
    is_sprite = item.is_sprite()
    is_label = item.is_label()
    count = item.get_child_count()
    red = item.color_red()
    geodepy.log(f"{is_sprite} {is_label} {count} {red}")
@geodepy.on_load
def on_load():
    pass
'''
    cpp = compile_source(source)["cpp"]
    assert "setFlipX(true)" in cpp
    assert "setFlipY(false)" in cpp
    assert "spriteFrameByName" in cpp
    assert "typeinfo_cast<CCSprite*>" in cpp
    assert "getChildrenCount()" in cpp
    assert "getColor().r" in cpp


def test_extended_node_handle_actions_compile():
    source = '''
import geodepy
geodepy.name = "Node Actions"
geodepy.id = "test.node-actions"
@geodepy.on_menu
def menu():
    geodepy.button("Run", on_click=run)
@geodepy.on_click
def run():
    item = geodepy.node("some-node")
    item.scale_by_eased(0.2, 1.2, 2.0)
    item.fade_in_eased(0.3, 2.0)
    item.fade_out_eased(0.3, 2.0)
@geodepy.on_load
def on_load():
    pass
'''
    cpp = compile_source(source)["cpp"]
    assert "CCScaleBy::create" in cpp
    assert "CCFadeIn::create" in cpp
    assert "CCFadeOut::create" in cpp


def test_geode_widget_specific_node_methods_are_lowered():
    source = '''
import geodepy
geodepy.name = "Widget API"
geodepy.id = "test.widget-api"
@geodepy.on_menu
def menu():
    geodepy.button("Run", on_click=run)
@geodepy.on_click
def run():
    field = geodepy.text_input(220, "Search")
    field.set_placeholder("Find mods")
    field.set_label("MOD SEARCH")
    field.set_numeric_mode(False)
    field.set_multiline(True)
    field.set_wrap(True)
    field.set_password_mode(False)
    field.set_display_emojis(True)
    field.set_placeholder_scale(0.8)
    numeric = field.is_numeric()
    font = field.font_scale()
    scroll = geodepy.scroll_layer(300, 200)
    scroll.enable_touch_clipping(True)
    scroll.enable_scroll_clipping(True)
    scroll.set_stealing_touches(True)
    scroll.set_cancel_touch_limit(8.0)
    geodepy.log(f"{numeric} {font}")
@geodepy.on_load
def on_load():
    pass
'''
    cpp = compile_source(source)["cpp"]
    for expected in ("setPlaceholder", "setLabel", "setNumericMode", "setMultiline",
                     "setWrap", "setPasswordMode", "setDisplayEmojis",
                     "setPlaceholderScale", "enableTouchClipping",
                     "enableScrollClipping", "setStealingTouches", "setCancelTouchLimit"):
        assert expected in cpp


def test_text_input_styling_and_filter_helpers_compile():
    source = '''
import geodepy
geodepy.name = "TextInput Styling"
geodepy.id = "test.textinput-styling"
@geodepy.on_menu
def menu():
    geodepy.button("Run", on_click=run)
@geodepy.on_click
def run():
    field = geodepy.text_input(240, "Search")
    field.set_text_color(240, 240, 255, 255)
    field.set_placeholder_color(150, 150, 170, 255)
    field.set_caret_color(120, 80, 220, 255)
    field.set_selection_color(90, 70, 160, 180)
    field.set_padding(8, 6)
    field.set_caret_width(2)
    field.set_alignment("center")
    field.set_common_filter("text")
    field.hide_background()
@geodepy.on_load
def on_load():
    pass
'''
    cpp = compile_source(source)["cpp"]
    for expected in ("setTextColor", "setPlaceholderColor", "setCaretColor",
                     "setSelectionColor", "setPadding", "setCaretWidth",
                     "Alignment::Center", "CommonFilter::Text", "hideBG"):
        assert expected in cpp


def test_textinput_overflow_and_scrolllayer_inspection_compile():
    source = '''
import geodepy
geodepy.name = "Widget Inspection"
geodepy.id = "test.widget-inspection"
@geodepy.on_menu
def menu():
    geodepy.button("Run", on_click=run)
@geodepy.on_click
def run():
    field = geodepy.text_input(200, "Text")
    field.set_overflow_mode("scale")
    filter_text = field.get_filter()
    alignment = field.alignment()
    scroll = geodepy.scroll_layer(200, 100)
    scroll_from_top = scroll.scroll_from_top()
    limit = scroll.cancel_touch_limit()
    stealing = scroll.is_stealing_touches()
    touch_clip = scroll.has_touch_clipping()
    scroll_clip = scroll.has_scroll_clipping()
    stencil = scroll.get_stencil()
    scroll.set_stencil(stencil)
    geodepy.log(f"{filter_text} {alignment} {scroll_from_top} {limit} {stealing} {touch_clip} {scroll_clip}")
@geodepy.on_load
def on_load():
    pass
'''
    cpp = compile_source(source)["cpp"]
    for expected in ("setOverflowMode", "getFilter", "getAlignment",
                     "getScrollFromTop", "getCancelTouchLimit",
                     "isStealingTouches", "hasTouchClipping",
                     "hasScrollClipping", "getStencil", "setStencil"):
        assert expected in cpp

 
def test_generic_web_request_interceptor_and_saved_state_compile():
    source = '''
import geodepy
geodepy.name = "Generic Request Routing"
geodepy.id = "test.generic-request-routing"
@geodepy.on_load
def on_load():
    geodepy.set_saved("api-source", geodepy.get_saved("api-source", "official"))
@geodepy.on_web_request
def route_request(url: str) -> str:
    selected = geodepy.get_saved("api-source", "official")
    if selected == "community":
        return url.replace("https://api.geode-sdk.org", "https://open-geode.ir")
    return url
'''
    cpp = compile_source(source)["cpp"]
    assert "WebRequestInterceptEvent().listen" in cpp
    assert "gpy_web_request_route_request(currentURL)" in cpp
    assert 'getSavedValue<std::string>("api-source"' in cpp
    assert 'setSavedValue<std::string>("api-source"' in cpp
    assert "gpyText.replace(" in cpp

 
def test_ccnode_sprite_and_bitmap_label_sdk_bindings_compile():
    source = '''
import geodepy
geodepy.name = "Core SDK Bindings"
geodepy.id = "test.core-sdk-bindings"
@geodepy.on_menu
def menu():
    geodepy.button("Run", on_click=run)
@geodepy.on_click
def run():
    root = geodepy.container()
    child = geodepy.sprite_node("GJ_button_01.png")
    root.set_order_of_arrival(4)
    root.set_user_object("saved-child", child)
    found = root.get_user_object("saved-child")
    label = geodepy.label_node("Hello")
    label.set_label_alignment("center")
    label.set_label_width(180)
    label.set_line_break_without_space(True)
    flipped = child.is_flip_x()
    order = root.order_of_arrival()
    width = root.scaled_content_width()
    geodepy.log(f"{found} {flipped} {order} {width}")
@geodepy.on_load
def on_load():
    pass
'''
    cpp = compile_source(source)["cpp"]
    for expected in ("setOrderOfArrival", "setUserObject", "getUserObject",
                     "setAlignment(kCCTextAlignmentCenter)", "setWidth",
                     "setLineBreakWithoutSpace", "isFlipX", "getScaledContentSize"):
        assert expected in cpp

 
 
def test_geode_slider_node_factory_callbacks_and_controls_compile():
    source = '''
import geodepy
geodepy.name = "Slider API"
geodepy.id = "test.slider-api"
@geodepy.on_menu
def menu():
    geodepy.button("Create slider", on_click=create_slider)
@geodepy.on_click
def create_slider():
    slider = geodepy.slider_node(0.0, 100.0, 25.0, changed, True)
    parent = geodepy.container()
    parent.add_child(slider)
    slider.set_slider_snap_step(5.0)
    slider.set_slider_value(40.0)
    slider.set_slider_enabled(True)
    slider.set_slider_read_only(False)
    slider.set_slider_bypass(False)
    current = slider.slider_value()
    minimum = slider.slider_min()
    maximum = slider.slider_max()
    percent = slider.slider_percent()
    step = slider.slider_snap_step()
    geodepy.log(f"{current} {minimum} {maximum} {percent} {step}")
@geodepy.on_slider_change
def changed(value):
    geodepy.log(f"Slider: {value}")
@geodepy.on_load
def on_load():
    pass
'''
    cpp = compile_source(source)["cpp"]
    for expected in ("Geode/ui/SliderNode.hpp", "SliderNode::create",
                     "gpy_slider_change_changed(value)", "setSnapStep",
                     "setValue", "setReadOnly", "setSliderBypass",
                     "getMin", "getMax", "getPercent"):
        assert expected in cpp

 
def test_cclayer_touch_keyboard_and_input_configuration_compile():
    source = '''
import geodepy
geodepy.name = "Layer Input API"
geodepy.id = "test.layer-input-api"
@geodepy.on_menu
def menu():
    geodepy.button("Run", on_click=run)
@geodepy.on_click
def run():
    layer = geodepy.scene_node("some-layer")
    layer.set_touch_enabled(True)
    layer.set_keyboard_enabled(True)
    layer.set_mouse_enabled(True)
    layer.set_keypad_enabled(True)
    layer.set_accelerometer_enabled(False)
    layer.set_touch_priority(-500)
    layer.set_accelerometer_interval(0.1)
    touch = layer.touch_enabled()
    keyboard = layer.keyboard_enabled()
    mouse = layer.mouse_enabled()
    keypad = layer.keypad_enabled()
    accelerometer = layer.accelerometer_enabled()
    priority = layer.touch_priority()
    geodepy.log(f"{touch} {keyboard} {mouse} {keypad} {accelerometer} {priority}")
@geodepy.on_load
def on_load():
    pass
'''
    cpp = compile_source(source)["cpp"]
    for expected in ("setTouchEnabled", "setKeyboardEnabled", "setMouseEnabled",
                     "setKeypadEnabled", "setAccelerometerEnabled",
                     "setTouchPriority", "setAccelerometerInterval",
                     "isTouchEnabled", "isKeyboardEnabled", "isMouseEnabled",
                     "isKeypadEnabled", "isAccelerometerEnabled", "getTouchPriority"):
        assert expected in cpp

 
def test_nineslice_insets_and_repeat_center_compile():
    source = '''
import geodepy
geodepy.name = "NineSlice API"
geodepy.id = "test.nineslice-api"
@geodepy.on_menu
def menu():
    geodepy.button("Run", on_click=run)
@geodepy.on_click
def run():
    panel = geodepy.nine_slice("GJ_square01.png", 240, 100)
    panel.set_inset_top(8)
    panel.set_inset_right(8)
    panel.set_inset_bottom(8)
    panel.set_inset_left(8)
    panel.set_nine_slice_scale_multiplier(1.2)
    panel.set_repeat_center(True)
    top = panel.inset_top()
    right = panel.inset_right()
    bottom = panel.inset_bottom()
    left = panel.inset_left()
    multiplier = panel.nine_slice_scale_multiplier()
    repeated = panel.repeat_center()
    geodepy.log(f"{top} {right} {bottom} {left} {multiplier} {repeated}")
@geodepy.on_load
def on_load():
    pass
'''
    cpp = compile_source(source)["cpp"]
    for expected in ("setInsetTop", "setInsetRight", "setInsetBottom",
                     "setInsetLeft", "setScaleMultiplier", "setRepeatCenter",
                     "getInsetTop", "getInsetRight", "getInsetBottom",
                     "getInsetLeft", "getRepeatCenter"):
        assert expected in cpp

 
def test_textinput_cursor_selection_and_focus_api_compile():
    source = '''
import geodepy
geodepy.name = "TextInput Selection"
geodepy.id = "test.textinput-selection"
@geodepy.on_menu
def menu():
    geodepy.button("Run", on_click=run)
@geodepy.on_click
def run():
    field = geodepy.text_input(240, "Search")
    field.set_string("Geometry Dash")
    field.set_cursor_pos(4)
    field.set_selection(0, 8)
    cursor = field.cursor_pos()
    selected = field.selected_text()
    focused = field.is_focused()
    geodepy.log(f"{cursor} {selected} {focused}")
@geodepy.on_load
def on_load():
    pass
'''
    cpp = compile_source(source)["cpp"]
    for expected in ("setCursorPos", "setSelection", "getCursorPos",
                     "getSelectedText", "isFocused"):
        assert expected in cpp

 
def test_slider_linked_input_label_and_touch_api_compile():
    source = '''
import geodepy
geodepy.name = "Slider Links"
geodepy.id = "test.slider-links"
@geodepy.on_menu
def menu():
    geodepy.button("Run", on_click=run)
@geodepy.on_click
def run():
    slider = geodepy.slider_node(0, 10, 5, changed)
    field = geodepy.text_input(100, "Value")
    label = geodepy.label_node("5")
    slider.link_text_input(field, 0)
    slider.link_label(label, 0)
    slider.set_text_input_precision(2)
    slider.set_label_precision(1)
    slider.set_slider_touch_priority(-200)
    input_precision = slider.text_input_precision()
    label_precision = slider.label_precision()
    priority = slider.slider_touch_priority()
    slider.unlink_text_input()
    slider.unlink_label()
    geodepy.log(f"{input_precision} {label_precision} {priority}")
@geodepy.on_slider_change
def changed(value):
    pass
@geodepy.on_load
def on_load():
    pass
'''
    cpp = compile_source(source)["cpp"]
    for expected in ("linkTextInput", "linkLabel", "setTextInputPrecision",
                     "setLabelPrecision", "setTouchPriority", "getTextInputPrecision",
                     "getLabelPrecision", "unlinkTextInput", "unlinkLabel"):
        assert expected in cpp


def test_len_supports_strings_and_native_list_types():
    source = '''
import geodepy
geodepy.name = "Length Helpers"
geodepy.id = "test.length-helpers"
@geodepy.on_load
def on_load():
    title = "GeodePy"
    names = ["Quotes", "SHATTER", "Toolkit"]
    nodes = [geodepy.container(), geodepy.container()]
    title_length = len(title)
    name_count = len(names)
    node_count = len(nodes)
    geodepy.log(f"{title_length}:{name_count}:{node_count}")
'''
    cpp = compile_source(source)["cpp"]
    assert cpp.count(".size()") >= 3
    assert "gpy_names.size()" in cpp
    assert "gpy_nodes.size()" in cpp


def test_len_rejects_unsupported_native_values_with_specific_error():
    source = '''
import geodepy
geodepy.name = "Bad Length"
geodepy.id = "test.bad-length"
@geodepy.on_load
def on_load():
    value = len(123)
'''
    from geodepy.diagnostics import GeodePyError
    try:
        compile_source(source)
    except GeodePyError as error:
        assert "len() currently supports strings and GeodePy string/node lists" in str(error)
    else:
        raise AssertionError("Expected len() on an integer to be rejected")


def test_range_supports_runtime_positive_and_negative_steps():
    source = '''
import geodepy
geodepy.name = "Dynamic Range"
geodepy.id = "test.dynamic-range"
@geodepy.on_load
def on_load():
    step = -2
    total = 0
    for index in range(10, 0, step):
        total += index
    geodepy.log(str(total))
'''
    cpp = compile_source(source)["cpp"]
    assert "const long long gpyRangeStep" in cpp
    assert "? gpy_index < 0 : gpy_index > 0" in cpp
    assert "gpy_index += gpyRangeStep" in cpp


def test_range_rejects_literal_zero_step():
    source = '''
import geodepy
geodepy.name = "Zero Range"
geodepy.id = "test.zero-range"
@geodepy.on_load
def on_load():
    for index in range(0, 10, 0):
        geodepy.log(str(index))
'''
    try:
        compile_source(source)
    except GeodePyError as error:
        assert "range() step cannot be zero" in str(error)
    else:
        raise AssertionError("Expected a zero range step to be rejected")


def test_min_max_accept_multiple_values():
    source = '''
import geodepy
geodepy.name = "Variadic Math"
geodepy.id = "test.variadic-math"
@geodepy.on_load
def on_load():
    smallest = min(8, 3, 12, -4)
    largest = max(8, 3, 12, -4)
    geodepy.log(f"{smallest}:{largest}")
'''
    cpp = compile_source(source)["cpp"]
    assert "std::min(std::min(std::min(8, 3), 12), (-4))" in cpp
    assert "std::max(std::max(std::max(8, 3), 12), (-4))" in cpp
