import json
import pytest
from geodepy.compiler import compile_project, compile_source
from geodepy.diagnostics import GeodePyError

VALID_SOURCE = '''
import geodepy

geodepy.name = "Mod Name"
geodepy.id = "username.mod_name"
geodepy.desc = "Example Desc"
geodepy.version = "1.0.0"
geodepy.gd = {"win": "2.2091", "android": "2.2091"}
geodepy.early_load = True
geodepy.incompatibilities = {"old.broken-mod": ">=v1.0.0"}
deps = geodepy.Deps(loaddep="geode.node_ids", optional="someone.cool-api")

@geodepy.on_load
def on_load():
    geodepy.log("hello")
'''


def test_compile_source_reads_package_metadata_and_dependencies():
    result = compile_source(VALID_SOURCE, "example.py")
    assert result["metadata"]["id"] == "username.mod_name"
    assert result["metadata"]["name"] == "Mod Name"
    assert result["metadata"]["description"] == "Example Desc"
    assert result["metadata"]["gd"] == {"win": "2.2091", "android": "2.2091"}
    assert result["metadata"]["early-load"] is True
    assert result["metadata"]["incompatibilities"] == {"old.broken-mod": ">=v1.0.0"}
    assert "Geode/utils/NodeIDs.hpp" in result["includes"]
    assert '#include "geodepy_node_ids.hpp"' in result["cpp"]
    assert result["dependencies"] == [
        {"id": "geode.node-ids", "version": ">=v1.25.1", "required": True},
        {"id": "someone.cool-api", "version": "any", "required": False},
    ]
    assert 'log::info("hello");' in result["cpp"]



def test_notify_uses_geode_notification_api_and_supports_named_options():
    source = VALID_SOURCE.replace(
        '    geodepy.log("hello")',
        '    geodepy.notify("Saved!", icon="success", duration=2.5)',
    )
    result = compile_source(source, "notify.py")
    assert "#include <Geode/ui/Notification.hpp>" in result["cpp"]
    assert 'geode::Notification::create("Saved!", geode::NotificationIcon::Success, static_cast<float>(2.5))' in result["cpp"]
    assert "gpyNotification->show();" in result["cpp"]


def test_notify_rejects_unknown_icon_names():
    source = VALID_SOURCE.replace(
        '    geodepy.log("hello")',
        '    geodepy.notify("Oops", "sparkles")',
    )
    with pytest.raises(GeodePyError, match="Notification icon must be"):
        compile_source(source, "bad_notify.py")


def test_node_handles_expose_more_simple_ccnode_getters():
    source = VALID_SOURCE + '''
@geodepy.on_menu
def menu():
    geodepy.button("Inspect", on_click=inspect_node)
@geodepy.on_click
def inspect_node():
    item = geodepy.node("my-node")
    width = item.content_width()
    height = item.content_height()
    anchor = item.anchor_x()
    depth = item.z_order()
    opacity = item.opacity()
    geodepy.log(f"Node {width}x{height}, anchor={anchor}, z={depth}, alpha={opacity}")
'''
    cpp = compile_source(source, "node_getters.py")["cpp"]
    assert "getContentSize().width" in cpp
    assert "getContentSize().height" in cpp
    assert "getAnchorPoint().x" in cpp
    assert "getZOrder()" in cpp
    assert "getOpacity()" in cpp


def test_syntax_error_keeps_python_location():
    try:
        compile_source("def broken(:\n    pass", "broken.py")
    except GeodePyError as error:
        assert error.filename == "broken.py"
        assert error.line == 1
    else:
        raise AssertionError("Expected GeodePyError")


def test_unsupported_statement_is_reported():
    source = VALID_SOURCE.replace('    geodepy.log("hello")', "    print('not supported')")
    try:
        compile_source(source, "unsupported.py")
    except GeodePyError as error:
        assert error.code == "GPY1004"
        assert error.line is not None
    else:
        raise AssertionError("Expected GeodePyError")



def test_compile_project_converts_python_settings_list_to_geode_manifest_object(tmp_path):
    (tmp_path / "mod.json").write_text(json.dumps({
        "id": "old.id", "name": "Old", "version": "v1.0.0", "dependencies": {}
    }), encoding="utf-8")
    (tmp_path / "CMakeLists.txt").write_text("project(Test)\nadd_library(${PROJECT_NAME} SHARED src/main.cpp)\nsetup_geode_mod(${PROJECT_NAME})", encoding="utf-8")
    (tmp_path / "main.py").write_text('''
import geodepy
geodepy.name = "Keybind test"
geodepy.id = "test.keybind"
geodepy.settings = [
    {"id": "open-panel", "type": "keybind", "name": "Open panel",
     "default": "Ctrl+Shift+P", "category": "universal"},
]
@geodepy.on_keybind("open-panel")
def open_panel():
    geodepy.log("Pressed")
@geodepy.on_load
def on_load():
    pass
''', encoding="utf-8")

    compile_project(tmp_path)
    manifest = json.loads((tmp_path / "mod.json").read_text(encoding="utf-8"))
    assert manifest["settings"] == {
        "open-panel": {
            "type": "keybind",
            "name": "Open panel",
            "default": "Ctrl+Shift+P",
            "category": "universal",
        }
    }


def test_compile_project_updates_manifest_and_generates_cpp(tmp_path):
    (tmp_path / "mod.json").write_text(json.dumps({
        "id": "old.id", "name": "Old", "version": "v1.0.0", "dependencies": {}
    }), encoding="utf-8")
    (tmp_path / "CMakeLists.txt").write_text("project(Test)\nadd_library(${PROJECT_NAME} SHARED src/main.cpp)\nsetup_geode_mod(${PROJECT_NAME})", encoding="utf-8")
    (tmp_path / "main.py").write_text(VALID_SOURCE, encoding="utf-8")
    output = compile_project(tmp_path)
    manifest = json.loads((tmp_path / "mod.json").read_text(encoding="utf-8"))
    assert output.is_file()
    assert output == tmp_path / "compiled" / "main.cpp"
    cmake = (tmp_path / "CMakeLists.txt").read_text(encoding="utf-8")
    assert "GEODEPY_COMPILED_SOURCES" in cmake
    assert "compiled/*.cpp" in cmake
    generated_ids = tmp_path / "compiled" / "geodepy_node_ids.hpp"
    assert generated_ids.is_file()
    assert 'inline constexpr char play_button[] = "play-button";' in generated_ids.read_text(encoding="utf-8")
    assert manifest["id"] == "username.mod_name"
    assert isinstance(manifest.get("settings", {}), dict)
    assert manifest["description"] == "Example Desc"
    assert manifest["early-load"] is True
    assert manifest["incompatibilities"] == {"old.broken-mod": ">=v1.0.0"}
    assert manifest["dependencies"]["geode.node-ids"] == ">=v1.25.1"
    assert manifest["dependencies"]["someone.cool-api"] == {
        "version": "any", "required": False
    }


def test_use_activates_index_api_and_includes_public_header():
    source = VALID_SOURCE.replace(
        'deps = geodepy.Deps',
        'geodepy.use("geode.gmd_api")\ndeps = geodepy.Deps',
    )
    result = compile_source(source, "api.py")
    assert "hjfod.gmd-api" in [dep["id"] for dep in result["dependencies"]]
    assert "hjfod.gmd-api/include/GMD.hpp" in result["includes"]
    assert "#include <hjfod.gmd-api/include/GMD.hpp>" in result["cpp"]


def test_cpp_escape_block_is_inserted_with_source_mapping():
    source = VALID_SOURCE.replace(
        '    geodepy.log("hello")',
        "    geodepy.cpp('log::info(\"native C++\");')",
    )
    result = compile_source(source, "native.py")
    assert 'log::info("native C++");' in result["cpp"]
    assert result["source_map"][0]["python_file"] == "native.py"


def test_dependency_spec_positional_syntax_is_compiled():
    source = VALID_SOURCE.replace(
        'loaddep="geode.node_ids"',
        'loaddep=geodepy.DependencySpec("geode.node_ids", ">=v1.25.0")',
    )
    result = compile_source(source, "spec.py")
    assert result["dependencies"][0]["id"] == "geode.node-ids"
    assert result["dependencies"][0]["version"] == ">=v1.25.0"


def test_custom_include_is_added_to_generated_cpp():
    source = VALID_SOURCE.replace(
        "deps = geodepy.Deps",
        'geodepy.include("my_api/Custom.hpp")\ndeps = geodepy.Deps',
    )
    result = compile_source(source, "include.py")
    assert "my_api/Custom.hpp" in result["includes"]
    assert "#include <my_api/Custom.hpp>" in result["cpp"]


def test_optional_api_dependency_does_not_include_unlinked_header():
    source = VALID_SOURCE.replace(
        'optional="someone.cool-api"',
        'optional="geode.gmd_api"',
    )
    result = compile_source(source, "optional.py")
    assert result["dependencies"][-1]["required"] is False
    assert "hjfod.gmd-api/include/GMD.hpp" not in result["includes"]


def test_file_scope_cpp_can_define_native_hooks():
    source = VALID_SOURCE.replace(
        "deps = geodepy.Deps",
        'geodepy.cpp("class $modify(MyMenuLayer, MenuLayer) {};")\ndeps = geodepy.Deps',
    )
    result = compile_source(source, "hook.py")
    assert "class $modify(MyMenuLayer, MenuLayer) {};" in result["cpp"]
    assert any(entry["python_file"] == "hook.py" for entry in result["source_map"])


def test_use_supports_public_headers_for_unregistered_index_mods():
    source = VALID_SOURCE.replace(
        "deps = geodepy.Deps",
        'geodepy.use("author.some-api", headers=["include/SomeAPI.hpp"])\ndeps = geodepy.Deps',
    )
    result = compile_source(source, "custom_api.py")
    assert any(dep["id"] == "author.some-api" for dep in result["dependencies"])
    assert "include/SomeAPI.hpp" in result["includes"]
    assert "#include <include/SomeAPI.hpp>" in result["cpp"]


def test_use_activates_texture_loader_public_api_header():
    source = VALID_SOURCE.replace(
        "deps = geodepy.Deps",
        'geodepy.use("geode.texture_loader")\ndeps = geodepy.Deps',
    )
    result = compile_source(source, "texture_api.py")
    assert "geode.texture-loader" in [dep["id"] for dep in result["dependencies"]]
    assert "geode.texture-loader/include/TextureLoader.hpp" in result["includes"]


def test_unsupported_imports_are_reported_instead_of_silently_ignored():
    source = '''
import geodepy
import random
geodepy.name = "Unsupported Import"
geodepy.id = "test.unsupported-import"
@geodepy.on_load
def on_load():
    pass
'''
    with pytest.raises(GeodePyError) as error:
        compile_source(source)
    assert error.value.code == "GPY1009"


def test_undecorated_helper_functions_require_annotated_parameters():
    source = '''
import geodepy
geodepy.name = "Helper"
geodepy.id = "test.helper"
def helper(value):
    return value
@geodepy.on_load
def on_load():
    pass
'''
    with pytest.raises(GeodePyError) as error:
        compile_source(source)
    assert error.value.code == "GPY1012"


def test_menu_ui_positions_are_relative_to_screen_center():
    source = '''
import geodepy
geodepy.name = "Centered UI"
geodepy.id = "test.centered-ui"
@geodepy.on_menu
def menu():
    geodepy.label("Centered label", position=(0, 90))
    geodepy.button("Centered button", on_click=clicked, position=(0, 0))
    geodepy.toggle("Centered toggle", on_click=clicked, position=(0, -55))
@geodepy.on_click
def clicked():
    pass
@geodepy.on_load
def on_load():
    pass
'''
    cpp = compile_source(source, "centered.py")["cpp"]
    assert "auto gpyWinSize = CCDirector::sharedDirector()->getWinSize();" in cpp
    assert "gpyMenu->setPosition(CCPointMake(gpyWinSize.width / 2.f, gpyWinSize.height / 2.f));" in cpp
    assert 'gpyLabel0->setPosition(gpyPosition0);' in cpp
    assert 'gpyButton1->setPosition(gpyPosition1);' in cpp
    assert 'auto gpyToggleGroupWidth2 = gpyToggleWidth2 + gpyToggleGap2 + gpyToggleLabelWidth2;' in cpp
    assert 'gpyToggle2->setPosition(CCPointMake(gpyPosition2.x - gpyToggleGroupWidth2 / 2.f + gpyToggleWidth2 / 2.f, gpyPosition2.y));' in cpp
    assert 'gpyToggleLabel2->setPosition(CCPointMake(gpyPosition2.x - gpyToggleGroupWidth2 / 2.f + gpyToggleWidth2 + gpyToggleGap2, gpyPosition2.y));' in cpp
    assert 'gpyParent2->addChild(gpyToggleLabel2);' in cpp


def test_ui_parent_selects_main_menu_and_relative_corner_coordinates():
    source = '''
import geodepy
geodepy.name = "Parented UI"
geodepy.id = "test.parented-ui"
@geodepy.on_menu
def menu():
    geodepy.button("Settings", parent="main-menu",
                    position=(0.96, 0.94), relative=True,
                    on_click=clicked)
    geodepy.label("Corner", parent="main-menu",
                  position=(0.04, 0.94), relative=True)
    geodepy.button("Custom", parent="custom", parent_id="my-container",
                   position=(20, 30), on_click=clicked)
@geodepy.on_click
def clicked():
    pass
@geodepy.on_load
def on_load():
    pass
'''
    cpp = compile_source(source, "parents.py")["cpp"]
    assert 'gpyMainMenu->setID("geodepy-main-menu")' in cpp
    assert 'getChildByIDRecursive("my-container")' in cpp
    assert "0.96f * gpyWinSize.width - gpyWinSize.width / 2.f" in cpp
    assert "0.94f * gpyWinSize.height - gpyWinSize.height / 2.f" in cpp


def test_custom_parent_requires_parent_id():
    source = '''
import geodepy
geodepy.name = "Missing Parent ID"
geodepy.id = "test.missing-parent-id"
@geodepy.on_menu
def menu():
    geodepy.label("Oops", parent="custom")
@geodepy.on_load
def on_load():
    pass
'''
    with pytest.raises(GeodePyError, match="parent_id is required"):
        compile_source(source, "missing_parent.py")



def test_ui_can_target_page_layer_node_and_custom_parent():
    source = '''
import geodepy
geodepy.name = "Page target"
geodepy.id = "test.page-target"
@geodepy.on_menu
def menu():
    geodepy.button("Open", page_layer_id="settings-page", page_layer_class="MenuLayer", parent="custom", parent_id="settings-buttons", on_click=clicked)
@geodepy.on_click
def clicked():
    pass
@geodepy.on_load
def on_load():
    pass
'''
    cpp = compile_source(source, "page_target.py")["cpp"]
    assert "class $modify(GeodePyMenuLayer, MenuLayer)" in cpp
    assert 'this->getChildByIDRecursive("settings-page")' in cpp
    assert "if (!gpyPageLayer) { log::warn(" in cpp
    assert 'gpyPageLayer->getChildByIDRecursive("settings-buttons")' in cpp


def test_ui_can_hook_a_different_page_layer_class():
    source = '''
import geodepy
geodepy.name = "Other layer"
geodepy.id = "test.other-layer"
@geodepy.on_menu
def menu():
    geodepy.label("Status", page_layer_class="PauseLayer")
@geodepy.on_load
def on_load():
    pass
'''
    cpp = compile_source(source, "other_layer.py")["cpp"]
    assert "#include <Geode/modify/PauseLayer.hpp>" in cpp
    assert "class $modify(GeodePyPauseLayer, PauseLayer)" in cpp
    assert "void customSetup()" in cpp
    assert "PauseLayer::customSetup();" in cpp


def test_ui_rejects_different_page_layer_targets_in_one_menu():
    source = '''
import geodepy
geodepy.name = "Mixed layers"
geodepy.id = "test.mixed-layers"
@geodepy.on_menu
def menu():
    geodepy.label("One", page_layer_class="MenuLayer")
    geodepy.label("Two", page_layer_class="PauseLayer")
@geodepy.on_load
def on_load():
    pass
'''
    with pytest.raises(GeodePyError, match="same page_layer_id and page_layer_class"):
        compile_source(source, "mixed_layers.py")



def test_multiple_menu_handlers_target_main_menu_and_pause_layer():
    source = '''
import geodepy
geodepy.name = "Quote example"
geodepy.id = "test.quote-example"

@geodepy.on_menu
def main_menu():
    geodepy.info_button(text="Quote", id="quotes-main-menu-button",
                         parent="bottom-menu", on_click=show_quote)

@geodepy.on_menu
def pause_menu():
    geodepy.info_button(text="Quote", id="quotes-pause-menu-button",
                         parent="custom", parent_id="right-button-menu",
                         page_layer_id="mainlayer", page_layer_class="PauseLayer", on_click=show_quote)

@geodepy.on_click
def show_quote():
    geodepy.alert("Quote", "Hello!")

@geodepy.on_load
def on_load():
    pass
'''
    cpp = compile_source(source, "quotes.py")["cpp"]
    assert cpp.count("class $modify(") == 2
    assert "class $modify(GeodePyMenuLayer, MenuLayer)" in cpp
    assert "class $modify(GeodePyPauseLayer, PauseLayer)" in cpp
    assert "bool init()" in cpp
    assert "void customSetup()" in cpp
    assert "PauseLayer::customSetup();" in cpp
    assert 'gpyPageLayer->getChildByIDRecursive("right-button-menu")' in cpp
    assert "if (!gpyParent0) { log::error(" in cpp
    assert "gpyButtonMenu->updateLayout();" in cpp
    assert cpp.index("gpyInfoButton->setPosition(gpyPosition0);") < cpp.index("gpyButtonMenu->updateLayout();")
    assert "menu_selector(GeodePyPauseLayer::gpy_click_show_quote)" in cpp


def test_mainlayer_infers_pause_layer_and_falls_back_to_hooked_layer():
    source = '''
import geodepy
geodepy.name = "Pause fallback"
geodepy.id = "test.pause-fallback"
@geodepy.on_menu
def pause_menu():
    geodepy.info_button(text="Quote", parent="custom",
                        parent_id="right-button-menu", page_layer_id="mainlayer",
                        on_click=clicked)
@geodepy.on_click
def clicked():
    pass
@geodepy.on_load
def on_load():
    pass
'''
    cpp = compile_source(source, "pause_fallback.py")["cpp"]
    assert "class $modify(GeodePyPauseLayer, PauseLayer)" in cpp
    assert 'this->getChildByIDRecursive("mainlayer")' in cpp
    assert 'gpyPageLayer = this;' in cpp
    assert 'gpyPageLayer->getChildByIDRecursive("right-button-menu")' in cpp
    assert "using the hooked layer" in cpp


def test_pause_layer_can_be_selected_explicitly_without_page_node_id():
    source = '''
import geodepy
geodepy.name = "Pause layer"
geodepy.id = "test.pause-layer"
@geodepy.on_menu
def pause_menu():
    geodepy.label("Pause", page_layer_class="PauseLayer")
@geodepy.on_load
def on_load():
    pass
'''
    cpp = compile_source(source, "pause_layer.py")["cpp"]
    assert "class $modify(GeodePyPauseLayer, PauseLayer)" in cpp
    assert "void customSetup()" in cpp


def test_imgui_callback_generates_native_draw_loop_and_scalar_widgets():
    source = '''
import geodepy
geodepy.name = "ImGui"
geodepy.id = "test.imgui"
geodepy.settings = [
    {"id": "enabled", "type": "bool", "name": "Enabled", "default": True},
    {"id": "amount", "type": "float", "name": "Amount", "default": 1.0},
]
@geodepy.on_imgui
def draw():
    geodepy.imgui_set_next_window_size(420, 240)
    if geodepy.imgui_begin("Test window"):
        geodepy.imgui_text("Hello ImGui")
        if geodepy.imgui_button("Click"):
            geodepy.log("Clicked")
        enabled = geodepy.get_setting("enabled", True)
        if geodepy.imgui_checkbox("Enabled", enabled):
            geodepy.set_setting("enabled", enabled)
        amount = geodepy.get_setting("amount", 1.0)
        if geodepy.imgui_slider_float("Amount", amount, 0.0, 2.0):
            geodepy.set_setting("amount", amount)
    geodepy.imgui_end()
@geodepy.on_load
def on_load():
    pass
'''
    result = compile_source(source, "imgui.py")
    cpp = result["cpp"]
    assert result["imgui"] is True
    assert '#include <imgui-cocos.hpp>' in cpp
    assert 'ImGuiCocos::get().setup([] {}).draw([] {' in cpp
    assert 'ImGui::Begin("Test window")' in cpp
    assert 'ImGui::Checkbox("Enabled", &gpy_enabled)' in cpp
    assert 'ImGui::SliderFloat("Amount"' in cpp
    assert 'ImGui::End();' in cpp


def test_imgui_requires_a_parameterless_draw_callback():
    source = VALID_SOURCE + '''
@geodepy.on_imgui
def draw(dt):
    geodepy.imgui_text("Invalid")
'''
    with pytest.raises(GeodePyError, match="cannot declare Python parameters"):
        compile_source(source, "imgui_params.py")


def test_is_mod_loaded_generates_native_loader_check():
    source = VALID_SOURCE.replace(
        '    geodepy.log("hello")',
        '    if geodepy.is_mod_loaded("author.optional-mod"):\n        geodepy.log("optional integration active")',
    )
    cpp = compile_source(source, "integration.py")["cpp"]
    assert 'Loader::get()->isModLoaded("author.optional-mod")' in cpp


def test_imgui_project_adds_cmake_dependency_once(tmp_path):
    (tmp_path / "mod.json").write_text(json.dumps({
        "id": "old.id", "name": "Old", "version": "v1.0.0", "dependencies": {}
    }), encoding="utf-8")
    (tmp_path / "CMakeLists.txt").write_text(
        "project(Test)\nadd_library(Test SHARED src/main.cpp)\n"
        "add_subdirectory($ENV{GEODE_SDK} ${CMAKE_CURRENT_BINARY_DIR}/geode)\n"
        "# GeodePy ImGui integration (gd-imgui-cocos)\n"
        'set(IMGUI_VERSION "v1.92.3" CACHE STRING "Dear ImGui version used by GeodePy")\n'
        'set(GEODEPY_IMGUI_COCOS_REF "main" CACHE STRING "gd-imgui-cocos Git ref")\n'
        'CPMAddPackage("gh:matcool/gd-imgui-cocos#${GEODEPY_IMGUI_COCOS_REF}")\n'
        "target_link_libraries(${PROJECT_NAME} imgui-cocos)\n\n"
        "setup_geode_mod(${PROJECT_NAME})\n",
        encoding="utf-8",
    )
    source = '''
import geodepy
geodepy.name = "ImGui project"
geodepy.id = "test.imgui-project"
@geodepy.on_imgui
def draw():
    if geodepy.imgui_begin("Window"):
        geodepy.imgui_text("Ready")
    geodepy.imgui_end()
@geodepy.on_load
def on_load():
    pass
'''
    (tmp_path / "main.py").write_text(source, encoding="utf-8")
    compile_project(tmp_path)
    cmake = (tmp_path / "CMakeLists.txt").read_text(encoding="utf-8")
    assert cmake.count("GeodePy ImGui integration") == 1
    assert "934958c68b1f050a8976d893584fa71368c1df1f" in cmake
    assert 'set(GEODEPY_IMGUI_VERSION "v1.92.4"' in cmake
    assert 'set(IMGUI_VERSION "${GEODEPY_IMGUI_VERSION}")' in cmake
    assert "GEODEPY_IMGUI_COCOS_REF" not in cmake
    compile_project(tmp_path)
    cmake = (tmp_path / "CMakeLists.txt").read_text(encoding="utf-8")
    assert cmake.count("GeodePy ImGui integration") == 1
    assert cmake.count("934958c68b1f050a8976d893584fa71368c1df1f") == 1


def test_is_mod_installed_generates_native_loader_check():
    source = VALID_SOURCE.replace(
        '    geodepy.log("hello")',
        '    if geodepy.is_mod_installed("author.optional-mod"):\n        geodepy.log("optional mod is installed")',
    )
    cpp = compile_source(source, "integration.py")["cpp"]
    assert 'Loader::get()->isModInstalled("author.optional-mod")' in cpp


def test_keybind_setting_generates_native_geode_listener():
    source = '''
import geodepy
geodepy.name = "Keybind test"
geodepy.id = "test.keybind"
geodepy.settings = [
    {"id": "open-panel", "type": "keybind", "name": "Open panel", "default": "Ctrl+Shift+P"}
]
@geodepy.on_keybind("open-panel")
def open_panel():
    geodepy.log("Keybind pressed")
@geodepy.on_load
def on_load():
    geodepy.log("Loaded")
'''
    result = compile_source(source, "keybind.py")
    cpp = result["cpp"]
    assert '#include <Geode/loader/GameEvent.hpp>' in cpp
    assert '#include <Geode/loader/SettingV3.hpp>' in cpp
    assert "$on_game(Loaded)" in cpp
    assert 'listenForKeybindSettingPresses("open-panel"' in cpp
    assert 'if (down && !repeat)' in cpp
    assert 'log::info("Keybind pressed");' in cpp


def test_keybind_handler_requires_keybind_setting_declaration():
    source = '''
import geodepy
geodepy.name = "Missing keybind"
geodepy.id = "test.missing-keybind"
@geodepy.on_keybind("missing")
def pressed():
    pass
@geodepy.on_load
def on_load():
    pass
'''
    with pytest.raises(GeodePyError, match="matching geodepy.settings entry"):
        compile_source(source, "missing_keybind.py")


def test_keybind_handler_rejects_parameters():
    source = '''
import geodepy
geodepy.name = "Invalid keybind"
geodepy.id = "test.invalid-keybind"
geodepy.settings = [{"id": "action", "type": "keybind", "name": "Action", "default": "K"}]
@geodepy.on_keybind("action")
def pressed(timestamp):
    pass
@geodepy.on_load
def on_load():
    pass
'''
    with pytest.raises(GeodePyError, match="cannot declare Python parameters"):
        compile_source(source, "invalid_keybind.py")


def test_pages_generate_separate_layers_that_are_created_on_demand():
    source = '''
import geodepy
geodepy.name = "Page system"
geodepy.id = "test.page-system"

@geodepy.on_menu
def menu():
    geodepy.button("Open settings", on_click=open_settings)

@geodepy.page("settings")
def settings_page():
    geodepy.label("Settings page", position=(0, 70), id="settings-title")
    geodepy.button("Back", on_click=close_settings, position=(0, -70))

@geodepy.on_click
def open_settings():
    geodepy.open_page("settings")

@geodepy.on_click
def close_settings():
    geodepy.close_page("settings")

@geodepy.on_load
def on_load():
    pass
'''
    result = compile_source(source, "pages.py")
    cpp = result["cpp"]
    assert result["pages"] == ["settings"]
    assert "class GeodePyPage_settings : public CCLayer" in cpp
    assert "CREATE_FUNC(GeodePyPage_settings)" in cpp
    assert 'gpy_open_page("settings");' in cpp
    assert 'gpy_close_page("settings");' in cpp
    assert 'if (auto page = GeodePyPage_settings::create()) scene->addChild(page, 1000);' in cpp
    assert 'if (auto existing = scene->getChildByIDRecursive("geodepy-test-page-system-page-settings"))' in cpp
    assert cpp.index("class GeodePyPage_settings") < cpp.index("static void gpy_open_page(const std::string& id) {")


def test_page_ids_must_be_unique_and_valid():
    source = '''
import geodepy
geodepy.name = "Duplicate pages"
geodepy.id = "test.duplicate-pages"
@geodepy.page("Settings")
def first():
    pass
@geodepy.page("Settings")
def second():
    pass
@geodepy.on_load
def on_load():
    pass
'''
    with pytest.raises(GeodePyError, match="Page IDs must start"):
        compile_source(source, "duplicate_pages.py")


def test_open_page_must_reference_a_declared_page():
    source = '''
import geodepy
geodepy.name = "Unknown page"
geodepy.id = "test.unknown-page"
@geodepy.on_click
def clicked():
    geodepy.open_page("missing")
@geodepy.on_load
def on_load():
    pass
'''
    with pytest.raises(GeodePyError, match="must reference a declared page ID"):
        compile_source(source, "unknown_page.py")


def test_change_page_uses_node_id_and_hides_sibling_pages():
    source = VALID_SOURCE.replace(
        '    geodepy.log("hello")',
        '    geodepy.change_page("tools-page")',
    )
    cpp = compile_source(source, "change_page.py")["cpp"]
    assert 'getChildByIDRecursive("tools-page")' in cpp
    assert "gpyTargetItem->activate();" in cpp
    assert "gpySibling->setVisible(gpySibling == gpyTargetNode);" in cpp
    assert "gpyTargetNode->setVisible(true);" in cpp


@pytest.mark.parametrize(("target", "expected"), [
    ("ModsLayer", "geode::openModsList();"),
    ("GJGarageLayer", "GJGarageLayer::scene()"),
    ("RewardsPage", "RewardsPage::create()"),
    ("CreatorLayer", "CreatorLayer::scene()"),
    ("SecretLayer", "SecretLayer::scene()"),
    ("SecretRewardsLayer", "SecretRewardsLayer::scene(false)"),
    ("GauntletSelectLayer", "GauntletSelectLayer::scene(0)"),
    ("LevelSelectLayer", "LevelSelectLayer::scene(0)"),
    ("LevelSearchLayer", "LevelSearchLayer::scene(0)"),
    ("ChallengesPage", "ChallengesPage::create()"),
    ("MoreOptionsLayer", "MoreOptionsLayer::create()"),
    ("OptionsLayer", "OptionsLayer::create()"),
    ("AccountLayer", "AccountLayer::create()"),
    ("AchievementsLayer", "AchievementsLayer::create()"),
])
def test_change_page_opens_known_game_menu_classes(target, expected):
    source = VALID_SOURCE.replace(
        '    geodepy.log("hello")',
        f'    geodepy.change_page("{target}")',
    )
    cpp = compile_source(source, "known_menu.py")["cpp"]
    assert expected in cpp
    if target not in {"ModsLayer", "RewardsPage", "ChallengesPage", "MoreOptionsLayer",
                      "OptionsLayer", "AccountLayer", "AchievementsLayer"}:
        assert "CCDirector::sharedDirector()->replaceScene(" in cpp
    if target == "ModsLayer":
        assert "#include <Geode/ui/GeodeUI.hpp>" in cpp
    else:
        assert f"#include <Geode/binding/{target}.hpp>" in cpp


def test_change_page_rejects_empty_node_id():
    source = VALID_SOURCE.replace(
        '    geodepy.log("hello")',
        '    geodepy.change_page("")',
    )
    with pytest.raises(GeodePyError, match="target cannot be empty"):
        compile_source(source, "empty_change_page.py")


def test_open_game_menu_targets_vanilla_settings_layer():
    source = VALID_SOURCE.replace(
        '    geodepy.log("hello")',
        '    geodepy.open_game_menu("settings")',
    )
    cpp = compile_source(source, "game_menu.py")["cpp"]
    assert "#include <Geode/binding/MenuLayer.hpp>" in cpp
    assert "gpyMenuLayer->openOptions(false);" in cpp
    assert "getChildByType<MenuLayer>(0)" in cpp


def test_open_game_menu_can_open_video_settings():
    source = VALID_SOURCE.replace(
        '    geodepy.log("hello")',
        '    geodepy.open_game_menu("video_settings")',
    )
    cpp = compile_source(source, "video_settings.py")["cpp"]
    assert "gpyMenuLayer->openOptions(true);" in cpp


def test_open_game_menu_accepts_arbitrary_node_ids_and_activates_menu_items():
    source = VALID_SOURCE.replace(
        '    geodepy.log("hello")',
        '    geodepy.open_game_menu("settings-button")',
    )
    cpp = compile_source(source, "node_menu.py")["cpp"]
    assert 'getChildByIDRecursive("settings-button")' in cpp
    assert "typeinfo_cast<CCMenuItem*>(gpyTargetNode)" in cpp
    assert "gpyTargetItem->activate();" in cpp
    assert "gpyTargetNode->setVisible(true);" in cpp


def test_open_game_menu_rejects_empty_target():
    source = VALID_SOURCE.replace(
        '    geodepy.log("hello")',
        '    geodepy.open_game_menu("")',
    )
    with pytest.raises(GeodePyError, match="target cannot be empty"):
        compile_source(source, "empty_game_menu.py")



def test_geode_ui_sdk_factories_add_only_required_headers():
    source = """
import geodepy
geodepy.name = "Native UI"
geodepy.id = "test.native-ui"
@geodepy.on_click
def build_ui():
    panel = geodepy.nine_slice("square.png", 300, 200)
    field = geodepy.text_input(240, "Search")
    scroll = geodepy.scroll_layer(300, 120)
    spinner = geodepy.loading_spinner()
    panel.add_child(field)
    panel.add_child(scroll)
    panel.add_child(spinner)
@geodepy.on_load
def on_load():
    pass
"""
    cpp = compile_source(source, "native_ui.py")["cpp"]
    for header in ("NineSlice.hpp", "TextInput.hpp", "ScrollLayer.hpp", "LoadingSpinner.hpp"):
        assert f"#include <Geode/ui/{header}>" in cpp



def test_async_web_get_uses_geode_webrequest_and_main_thread_callback():
    source = """
import geodepy
geodepy.name = "Web request"
geodepy.id = "test.web-request"
@geodepy.on_web_response
def received(body, status):
    if status == 200:
        geodepy.log(body)
@geodepy.on_click
def refresh():
    geodepy.web_get("https://api.example.test/mods", received)
@geodepy.on_menu
def menu():
    geodepy.button("Refresh", on_click=refresh)
@geodepy.on_load
def on_load():
    pass
"""
    cpp = compile_source(source, "web_request.py")["cpp"]
    assert "#include <Geode/utils/web.hpp>" in cpp
    assert "#include <Geode/utils/async.hpp>" in cpp
    assert "geode::async::spawn(geode::utils::web::WebRequest().get(" in cpp
    assert "gpy_web_response_received(std::move(gpyBody), gpyResponse.code())" in cpp
    assert "static void gpy_web_response_received(std::string body, int status)" in cpp



def test_web_request_supports_post_and_validates_response_callback():
    source = """
import geodepy
geodepy.name = "Web POST"
geodepy.id = "test.web-post"
@geodepy.on_web_response
def received(body, status):
    geodepy.log(status)
@geodepy.on_click
def send():
    geodepy.web_request("POST", "https://example.test/api", "{\\"query\\":\\"x\\"}", received)
@geodepy.on_menu
def menu():
    geodepy.button("Send", on_click=send)
@geodepy.on_load
def on_load():
    pass
"""
    cpp = compile_source(source, "web_post.py")["cpp"]
    assert "bodyString(" in cpp
    assert '.send("POST"' in cpp


def test_web_get_rejects_unregistered_response_callback():
    source = """
import geodepy
geodepy.name = "Bad web callback"
geodepy.id = "test.bad-web-callback"
@geodepy.on_load
def send():
    geodepy.web_get("https://example.test", missing)
"""
    with pytest.raises(GeodePyError, match="on_web_response"):
        compile_source(source, "bad_web_callback.py")



def test_textinput_set_callback_dispatches_to_native_python_handler():
    source = """
import geodepy
geodepy.name = "Text callback"
geodepy.id = "test.text-callback"
@geodepy.on_text_change
def changed(value):
    geodepy.log(value)
@geodepy.on_click
def create():
    field = geodepy.text_input(260, "Search")
    field.set_callback(changed)
@geodepy.on_menu
def menu():
    geodepy.button("Create", on_click=create)
@geodepy.on_load
def on_load():
    pass
"""
    cpp = compile_source(source, "text_callback.py")["cpp"]
    assert "setCallback([](std::string const& value)" in cpp
    assert "gpy_text_change_changed(value)" in cpp
    assert "static void gpy_text_change_changed(std::string const& value)" in cpp

def test_compile_project_keeps_native_cpp_sources_in_src_and_links_compiled_output(tmp_path):
    (tmp_path / "mod.json").write_text(json.dumps({
        "id": "test.native-sources", "name": "Native sources",
        "version": "v1.0.0", "dependencies": {}
    }), encoding="utf-8")
    (tmp_path / "CMakeLists.txt").write_text(
        "project(Test)\nadd_library(${PROJECT_NAME} SHARED src/main.cpp)\nsetup_geode_mod(${PROJECT_NAME})",
        encoding="utf-8",
    )
    (tmp_path / "main.py").write_text(VALID_SOURCE, encoding="utf-8")
    native = tmp_path / "src" / "systems"
    native.mkdir(parents=True)
    (native / "network.cpp").write_text("void network_init() {}\n", encoding="utf-8")

    output = compile_project(tmp_path)

    assert output == tmp_path / "compiled" / "main.cpp"
    assert (native / "network.cpp").is_file()
    cmake = (tmp_path / "CMakeLists.txt").read_text(encoding="utf-8")
    assert 'src" "${CMAKE_CURRENT_SOURCE_DIR}/compiled' in cmake
    assert "target_sources(${PROJECT_NAME} PRIVATE ${GEODEPY_COMPILED_SOURCES})" in cmake

def test_compile_source_supports_imported_annotated_helper_functions():
    source = """
import geodepy
from src.utils import add_score
geodepy.name = "Mod"
geodepy.id = "test.mod"
@geodepy.on_load
def on_load():
    result = add_score(4, 5)
    geodepy.log(str(result))
"""
    modules = {
        "src.utils": """
def add_score(left: int, right: int) -> int:
    return left + right
"""
    }
    cpp = compile_source(source, "main.py", additional_sources=modules)["cpp"]
    assert "static long long add_score(long long left, long long right);" in cpp
    assert "static long long add_score(long long left, long long right) {" in cpp
    assert "left + right" in cpp
    assert "add_score(4, 5)" in cpp


def test_compile_project_loads_optional_src_python_modules(tmp_path):
    (tmp_path / "mod.json").write_text(json.dumps({
        "id": "test.modules", "name": "Modules", "version": "v1.0.0", "dependencies": {}
    }), encoding="utf-8")
    (tmp_path / "CMakeLists.txt").write_text(
        "project(Test)\nadd_library(${PROJECT_NAME} SHARED src/main.cpp)\nsetup_geode_mod(${PROJECT_NAME})",
        encoding="utf-8",
    )
    (tmp_path / "main.py").write_text(
        "import geodepy\nfrom src.utils import greet\ngeodepy.name = 'Modules'\ngeodepy.id = 'test.modules'\n"
        "@geodepy.on_load\ndef on_load():\n    greet('GeodePy')\n",
        encoding="utf-8",
    )
    src = tmp_path / "src"
    src.mkdir()
    (src / "utils.py").write_text(
        "def greet(name: str) -> None:\n    geodepy.log('Hello ' + name)\n",
        encoding="utf-8",
    )

    output = compile_project(tmp_path)

    cpp = output.read_text(encoding="utf-8")
    assert "static void greet(std::string name);" in cpp
    assert 'log::info("{}", (std::string("Hello ") + name));' in cpp


def test_configured_web_request_supports_headers_params_timeout_cancellation_and_progress():
    source = """
import geodepy
geodepy.name = "Configured HTTP"
geodepy.id = "test.configured-http"
@geodepy.on_web_response
def received(body, status):
    geodepy.log(status)
@geodepy.on_web_progress
def progress(download, upload):
    geodepy.log(download)
@geodepy.on_load
def send_request():
    geodepy.web_request_ex(
        "profile-fetch", "GET", "https://example.test/profile", "",
        {"Accept": "application/json", "X-Client": "GeodePy"},
        {"user": "guest", "page": "2"}, 12.5, received, progress
    )
    geodepy.cancel_web_request("profile-fetch")
"""
    cpp = compile_source(source, "configured_http.py")["cpp"]
    assert "static std::unordered_map<std::string, geode::async::TaskHolder<geode::utils::web::WebResponse>> gpyWebTasks;" in cpp
    assert '.header("Accept", "application/json")' in cpp
    assert '.header("X-Client", "GeodePy")' in cpp
    assert '.param("user", "guest")' in cpp
    assert '.param("page", "2")' in cpp
    assert "asp::Duration::fromSecs(static_cast<double>(12.5))" in cpp
    assert ".onProgress([](geode::utils::web::WebProgress const& p)" in cpp
    assert "gpy_web_progress_progress(p.downloadProgress().value_or(-1.f), p.uploadProgress().value_or(-1.f))" in cpp
    assert 'gpyWebTasks.find("profile-fetch")' in cpp
    assert "gpyTask->second.cancel()" in cpp


def test_configured_web_request_rejects_non_literal_header_keys():
    source = """
import geodepy
geodepy.name = "Bad HTTP"
geodepy.id = "test.bad-http"
@geodepy.on_web_response
def received(body, status):
    pass
@geodepy.on_load
def send():
    key = "Accept"
    geodepy.web_request_ex("req", "GET", "https://example.test", "", {key: "application/json"}, {}, 5, received, None)
"""
    with pytest.raises(GeodePyError, match="header names must be literal strings"):
        compile_source(source, "bad_http.py")


def test_web_progress_handler_requires_two_parameters():
    source = """
import geodepy
geodepy.name = "Bad progress"
geodepy.id = "test.bad-progress"
@geodepy.on_web_progress
def progress(value):
    pass
@geodepy.on_load
def on_load():
    pass
"""
    with pytest.raises(GeodePyError, match="exactly"):
        compile_source(source, "bad_progress.py")


def test_confirmation_popup_dispatches_to_native_confirm_handler():
    source = """
import geodepy
geodepy.name = "Confirm popup"
geodepy.id = "test.confirm-popup"
@geodepy.on_confirm
def confirmed(accepted):
    if accepted:
        geodepy.log("Accepted")
@geodepy.on_load
def ask():
    geodepy.confirm("Delete save?", "This cannot be undone.", confirmed, "Delete", "Keep")
"""
    cpp = compile_source(source, "confirm_popup.py")["cpp"]
    assert "#include <Geode/ui/Popup.hpp>" in cpp
    assert 'geode::createQuickPopup("Delete save?", "This cannot be undone.", "Keep", "Delete"' in cpp
    assert "gpy_confirm_confirmed(confirmed)" in cpp
    assert "static void gpy_confirm_confirmed(bool accepted)" in cpp


def test_file_picker_dispatches_native_path_and_cancel_state():
    source = """
import geodepy
geodepy.name = "File picker"
geodepy.id = "test.file-picker"
@geodepy.on_file_picked
def selected(path, did_select):
    if did_select:
        geodepy.log(path)
@geodepy.on_load
def browse():
    geodepy.pick_file(selected, "open")
"""
    cpp = compile_source(source, "file_picker.py")["cpp"]
    assert "#include <Geode/utils/file.hpp>" in cpp
    assert "geode::utils::file::PickMode::OpenFile" in cpp
    assert "gpyFilePickerTask.spawn(geode::utils::file::pick(" in cpp
    assert "gpy_file_picked_selected(gpyPicked->string(), true)" in cpp
    assert 'gpy_file_picked_selected(std::string(), false)' in cpp


def test_file_picker_rejects_undecorated_callback():
    source = """
import geodepy
geodepy.name = "Bad picker"
geodepy.id = "test.bad-picker"
@geodepy.on_load
def browse():
    geodepy.pick_file(missing)
"""
    with pytest.raises(GeodePyError, match="on_file_picked"):
        compile_source(source, "bad_picker.py")


def test_node_handles_support_geode_layouts_and_eased_cocos_actions():
    source = """
import geodepy
geodepy.name = "Layout and actions"
geodepy.id = "test.layout-actions"
@geodepy.on_load
def build():
    panel = geodepy.container()
    panel.set_row_layout(12, True)
    panel.update_layout()
    panel.set_column_layout(8, False)
    panel.set_skew(4, -2)
    panel.set_tag(42)
    panel.move_to_eased(0.5, 100, 80, 2)
    panel.scale_to_eased(0.3, 1.2, 2)
    panel.fade_to_eased(0.2, 128, 2)
    panel.rotate_to_eased(0.4, 90, 2)
"""
    cpp = compile_source(source, "layout_actions.py")["cpp"]
    assert "#include <Geode/ui/Layout.hpp>" in cpp
    assert "#include <Geode/cocos/actions/CCActionEase.h>" in cpp
    assert "geode::RowLayout::create()->setGap(static_cast<float>(12))->setGrowCrossAxis(true)" in cpp
    assert "geode::ColumnLayout::create()->setGap(static_cast<float>(8))->setGrowCrossAxis(false)" in cpp
    assert "setSkewX(static_cast<float>(4))" in cpp
    assert "setTag(static_cast<int>(42))" in cpp
    assert "CCEaseInOut::create(CCMoveTo::create" in cpp
    assert "CCEaseInOut::create(CCScaleTo::create" in cpp
    assert "CCEaseInOut::create(CCFadeTo::create" in cpp
    assert "CCEaseInOut::create(CCRotateTo::create" in cpp


def test_global_keyboard_event_listener_dispatches_key_action_and_modifiers():
    source = """
import geodepy
geodepy.name = "Keyboard events"
geodepy.id = "test.keyboard-events"
@geodepy.on_keyboard
def keyboard(key, action, modifiers):
    geodepy.log(key)
@geodepy.on_load
def on_load():
    pass
"""
    cpp = compile_source(source, "keyboard_events.py")["cpp"]
    assert "#include <Geode/utils/Keyboard.hpp>" in cpp
    assert "static geode::ListenerHandle gpyKeyboardListener;" in cpp
    assert "$on_mod(Loaded)" in cpp
    assert "geode::KeyboardInputEvent().listen(" in cpp
    assert "static_cast<int>(data.key)" in cpp
    assert "static_cast<int>(data.action)" in cpp
    assert "static_cast<int>(data.modifiers)" in cpp
    assert "return geode::ListenerResult::Propagate;" in cpp
    assert "gpy_keyboard_keyboard(static_cast<int>(data.key), static_cast<int>(data.action), static_cast<int>(data.modifiers))" in cpp


def test_textinput_focus_callback_dispatches_focus_state():
    source = """
import geodepy
geodepy.name = "Text focus"
geodepy.id = "test.text-focus"
@geodepy.on_text_focus
def focus_changed(focused):
    if focused:
        geodepy.log("Focused")
@geodepy.on_load
def create_input():
    field = geodepy.text_input(240, "Search")
    field.set_focus_callback(focus_changed)
"""
    cpp = compile_source(source, "text_focus.py")["cpp"]
    assert "setFocusCallback([](geode::TextInput::FocusState state)" in cpp
    assert "gpy_text_focus_focus_changed(state == geode::TextInput::FocusState::Focused)" in cpp
    assert "static void gpy_text_focus_focus_changed(bool focused)" in cpp


def test_json_objects_arrays_mutation_and_nested_access():
    source = """
import geodepy
geodepy.name = "JSON helpers"
geodepy.id = "test.json-helpers"
@geodepy.on_load
def update_json():
    data = geodepy.json_object()
    values = geodepy.json_array()
    geodepy.json_set_string(data, "name", "GeodePy")
    geodepy.json_set_int(data, "version", 2)
    geodepy.json_set_number(data, "progress", 0.75)
    geodepy.json_set_bool(data, "enabled", True)
    geodepy.json_set(data, "items", values)
    geodepy.json_push(values, "first")
    geodepy.json_push(values, 2)
    child = geodepy.json_get_value(data, "items")
    first = geodepy.json_value_at(child, 0)
    geodepy.log(geodepy.json_dump(data))
"""
    cpp = compile_source(source, "json_helpers.py")["cpp"]
    assert "matjson::Value::object()" in cpp
    assert "matjson::Value::array()" in cpp
    assert 'gpy_data["name"] = "GeodePy"' in cpp
    assert 'gpy_data["version"] = 2' in cpp
    assert 'gpy_data["progress"] = 0.75' in cpp
    assert 'gpy_data["enabled"] = true' in cpp
    assert 'gpy_data["items"] = gpy_values' in cpp
    assert 'gpy_values.push("first")' in cpp
    assert 'gpy_values.push(2)' in cpp
    assert 'gpy_data["items"]' in cpp
    assert ".get(static_cast<std::size_t>(0))" in cpp


def test_audio_and_resource_helpers_generate_native_calls():
    source = """
import geodepy
geodepy.name = "Audio and resources"
geodepy.id = "test.audio-resources"
@geodepy.on_load
def load():
    geodepy.preload_sound("click.ogg")
    geodepy.preload_music("menu.mp3")
    geodepy.play_music("menu.mp3")
    geodepy.stop_music()
    geodepy.set_music_volume(0.5)
    geodepy.set_sound_volume(0.75)
    geodepy.load_sprite_sheet("sprites.plist")
    icon = geodepy.sprite_file("icon.png")
"""
    cpp = compile_source(source, "audio_resources.py")["cpp"]
    assert 'preloadEffect("click.ogg")' in cpp
    assert 'preloadMusic("menu.mp3", false, 0)' in cpp
    assert 'playMusic("menu.mp3", true, 0.0f, 0)' in cpp
    assert "stopMusic(static_cast<int>(0))" in cpp
    assert "setBackgroundMusicVolume(static_cast<float>(0.5))" in cpp
    assert "setEffectsVolume(static_cast<float>(0.75))" in cpp
    assert 'addSpriteFramesWithFile("sprites.plist")' in cpp
    assert 'CCSprite::create("icon.png"_spr)' in cpp


def test_geode_game_event_decorator_generates_native_game_event_listener():
    source = """
import geodepy
geodepy.name = "Game events"
geodepy.id = "test.game-events"
@geodepy.on_game_event("ModsLoaded")
def mods_loaded():
    geodepy.log("All mods loaded")
@geodepy.on_game_event("Exiting")
def exiting():
    geodepy.log("Game exiting")
@geodepy.on_load
def on_load():
    pass
"""
    cpp = compile_source(source, "game_events.py")["cpp"]
    assert "#include <Geode/loader/GameEvent.hpp>" in cpp
    assert "$on_game(ModsLoaded) {" in cpp
    assert "$on_game(Exiting) {" in cpp
    assert 'log::info("All mods loaded")' in cpp


def test_scene_change_event_uses_a_persistent_geode_listener():
    source = """
import geodepy
geodepy.name = "Scene events"
geodepy.id = "test.scene-events"
@geodepy.on_scene_change
def scene_changed():
    geodepy.log("Scene is changing")
@geodepy.on_load
def on_load():
    pass
"""
    cpp = compile_source(source, "scene_events.py")["cpp"]
    assert "#include <Geode/ui/SceneEvent.hpp>" in cpp
    assert "static geode::ListenerHandle gpySceneChangeListener;" in cpp
    assert "geode::SceneEvent().listen([](cocos2d::CCScene* scene)" in cpp
    assert "gpy_scene_change_scene_changed();" in cpp
    assert "return geode::ListenerResult::Propagate;" in cpp


def test_game_event_rejects_unknown_event_types():
    source = """
import geodepy
geodepy.name = "Bad game event"
geodepy.id = "test.bad-game-event"
@geodepy.on_game_event("Unknown")
def unknown():
    pass
@geodepy.on_load
def on_load():
    pass
"""
    with pytest.raises(GeodePyError, match="Unknown GameEvent type"):
        compile_source(source, "bad_game_event.py")


def test_markdown_popup_uses_geode_mdpopup_and_confirm_callback():
    source = """
import geodepy
geodepy.name = "Markdown popup"
geodepy.id = "test.markdown-popup"
@geodepy.on_confirm
def clicked(accepted):
    geodepy.log(accepted)
@geodepy.on_load
def show():
    geodepy.markdown_popup("Info", "**Hello**", clicked, "Continue", "Close")
"""
    cpp = compile_source(source, "markdown_popup.py")["cpp"]
    assert "#include <Geode/ui/MDPopup.hpp>" in cpp
    assert 'geode::MDPopup::create("Info", "**Hello**", "Close", "Continue"' in cpp
    assert "gpy_confirm_clicked(confirmed)" in cpp


def test_additional_cocos_actions_and_sprite_controls():
    source = """
import geodepy
geodepy.name = "More actions"
geodepy.id = "test.more-actions"
@geodepy.on_load
def animate():
    sprite = geodepy.sprite_file("icon.png")
    sprite.fade_in(0.2)
    sprite.fade_out(0.4)
    sprite.move_by_eased(0.5, 20, 30, 2)
    sprite.rotate_by_eased(0.3, 90, 2)
    sprite.tint_to_eased(0.5, 255, 128, 64, 2)
    sprite.set_flip(True, False)
    sprite.set_cascade_color(True)
"""
    cpp = compile_source(source, "more_actions.py")["cpp"]
    assert "CCFadeIn::create(0.2)" in cpp
    assert "CCFadeOut::create(0.4)" in cpp
    assert "CCMoveBy::create" in cpp
    assert "CCRotateBy::create" in cpp
    assert "CCTintTo::create" in cpp
    assert "setFlipX(true)" in cpp
    assert "setCascadeColorEnabled(true)" in cpp


def test_configured_http_request_allows_omitting_progress_callback():
    source = """
import geodepy
geodepy.name = "HTTP without progress"
geodepy.id = "test.http-no-progress"
@geodepy.on_web_response
def received(body, status):
    geodepy.log(status)
@geodepy.on_load
def on_load():
    geodepy.web_request_ex("head-check", "HEAD", "https://example.test", "", {}, {}, 5, received)
"""
    cpp = compile_source(source, "http_no_progress.py")["cpp"]
    assert '.send("HEAD"' in cpp
    assert ".onProgress(" not in cpp


def test_native_server_api_compiles_registry_routing_and_save_hooks():
    source = """
import geodepy
geodepy.name = "Server API"
geodepy.id = "test.server-api"
@geodepy.on_click
def add_server():
    server_id = geodepy.servers.register("Example", "https://example.test/", "example")
    geodepy.servers.switch_to(server_id)
    geodepy.log(geodepy.servers.name(server_id))
    geodepy.log(geodepy.servers.url(server_id))
    geodepy.log(geodepy.servers.save_dir(server_id))
    geodepy.log(geodepy.servers.count())
    geodepy.log(geodepy.servers.id_at(0))
    geodepy.log(geodepy.servers.current_id())
    if geodepy.servers.audio_fix():
        geodepy.servers.set_audio_fix(False)
@geodepy.on_menu
def menu():
    geodepy.button("Open", on_click=add_server)
@geodepy.on_load
def on_load():
    pass
"""
    cpp = compile_source(source, "server_api.py")["cpp"]
    assert "gpy_servers::registerServer(" in cpp
    assert "gpy_servers::switchTo(" in cpp
    assert "gpy_servers::field(" in cpp
    assert "gpy_servers::currentID()" in cpp
    assert "gpy_servers::audioFix()" in cpp
    assert "gpy_servers::setAudioFix(false)" in cpp
    assert "class $modify(GeodePyServerHttpClient, CCHttpClient)" in cpp
    assert "class $modify(GeodePyServerGManager, GManager)" in cpp
    assert "class $modify(GeodePyServerMusicDownloadManager, MusicDownloadManager)" in cpp
    assert "class $modify(GeodePyServerMenuLayer, MenuLayer)" in cpp
    assert "class GPYServerListPopup : public Popup" in cpp
    assert "class GPYServerEditorPopup : public Popup" in cpp
    assert 'fmt::format("gdpses/{}/", saveDir)' in cpp
    assert "www.boomlings.com/database/" in cpp
    assert "cocos2d::CCUserDefault::sharedUserDefault()" in cpp
    assert "geodepy-servers-count" in cpp
    assert "sessionMatches()" in cpp
    assert "DONT_CHANGE_DIR" in cpp
    assert "std::filesystem::rename(std::filesystem::path(oldPath.string()), std::filesystem::path(newPath.string()), pathError)" in cpp
    assert "sameSaveDir" in cpp
    assert "bool save(bool async)" in cpp
    assert "pathToString" not in cpp
    assert 'm_urlInput->setFilter("ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-._~:/?#[]@!    assert "sameSaveDir" in cpp
    assert "bool save(bool async)" in cpp\'()*+,;=%")' in cpp


def test_native_server_api_rejects_unknown_methods_and_wrong_arity():
    source = """
import geodepy
geodepy.name = "Bad Server API"
geodepy.id = "test.bad-server-api"
@geodepy.on_click
def pressed():
    geodepy.servers.register("Only two args", "https://example.test/")
@geodepy.on_menu
def menu():
    geodepy.button("Open", on_click=pressed)
@geodepy.on_load
def on_load():
    pass
"""
    with pytest.raises(GeodePyError, match="expects 3 positional arguments"):
        compile_source(source, "bad_server_api.py")


def test_native_server_api_rejects_non_integer_server_ids():
    source = """
import geodepy
geodepy.name = "Bad Server ID"
geodepy.id = "test.bad-server-id"
@geodepy.on_click
def pressed():
    geodepy.servers.switch_to("not-an-id")
@geodepy.on_menu
def menu():
    geodepy.button("Open", on_click=pressed)
@geodepy.on_load
def on_load():
    pass
"""
    with pytest.raises(GeodePyError, match="ID/index must be an integer"):
        compile_source(source, "bad_server_id.py")
