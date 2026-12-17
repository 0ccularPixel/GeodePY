import json

from geodepy.compiler import compile_project, compile_source
from geodepy.diagnostics import GeodePyError


def test_sprite_declaration_and_dynamic_ui_state_compile():
    source = '''
import geodepy
geodepy.name = "UI State"
geodepy.id = "test.ui-state"

@geodepy.on_menu
def menu():
    geodepy.sprite("icons/logo.png", position=(10, 20), id="logo", scale=0.5)
    geodepy.label("Initial", position=(0, 0), id="status")
    geodepy.button("Hide", on_click=pressed, id="hide")

@geodepy.on_click
def pressed():
    geodepy.set_visible("logo", False)
    geodepy.set_scale("logo", 1.5)
    geodepy.set_text("status", "Updated")
    geodepy.set_position("logo", 5, 6)
    geodepy.set_rotation("logo", 90)
    geodepy.set_opacity("logo", 128)
    geodepy.set_color("logo", 255, 100, 50)
    geodepy.set_enabled("hide", False)

@geodepy.on_load
def on_load():
    geodepy.log("loaded")
'''
    result = compile_source(source)
    assert [item["kind"] for item in result["ui"]] == ["sprite", "label", "button"]
    assert 'CCSprite::create("icons/logo.png"_spr)' in result["cpp"]
    assert 'gpySprite0->setID("logo")' in result["cpp"]
    assert 'gpyNode->setVisible(false)' in result["cpp"]
    assert 'gpyNode->setScale(1.5)' in result["cpp"]
    assert 'gpyLabel->setString("Updated")' in result["cpp"]


def test_sprite_path_rejects_directory_traversal():
    source = '''
import geodepy
geodepy.name = "Unsafe"
geodepy.id = "test.unsafe"
@geodepy.on_menu
def menu():
    geodepy.sprite("../outside.png")
@geodepy.on_load
def on_load():
    pass
'''
    try:
        compile_source(source)
    except GeodePyError as error:
        assert error.code == "GPY1106"
    else:
        raise AssertionError("Expected unsafe sprite path to be rejected")


def test_compile_project_requires_sprite_asset_inside_resources(tmp_path):
    (tmp_path / "mod.json").write_text(json.dumps({
        "id": "test.sprite", "name": "Sprite", "version": "v1.0.0", "dependencies": {}
    }), encoding="utf-8")
    (tmp_path / "CMakeLists.txt").write_text("project(Sprite)", encoding="utf-8")
    (tmp_path / "main.py").write_text('''
import geodepy
geodepy.name = "Sprite"
geodepy.id = "test.sprite"
@geodepy.on_menu
def menu():
    geodepy.sprite("logo.png")
@geodepy.on_load
def on_load():
    pass
''', encoding="utf-8")
    try:
        compile_project(tmp_path)
    except GeodePyError as error:
        assert error.code == "GPY1107"
    else:
        raise AssertionError("Expected missing sprite asset to be rejected")


def test_ui_state_operations_require_a_matching_declared_node():
    source = '''
import geodepy
geodepy.name = "Invalid UI State"
geodepy.id = "test.invalid-ui-state"
@geodepy.on_menu
def menu():
    geodepy.label("Status", id="status")
    geodepy.button("Press", on_click=pressed)
@geodepy.on_click
def pressed():
    geodepy.set_text("missing", "Oops")
@geodepy.on_load
def on_load():
    pass
'''
    try:
        compile_source(source)
    except GeodePyError as error:
        assert error.code == "GPY1108"
        assert "not declared" in str(error)
    else:
        raise AssertionError("Expected missing UI node to be rejected")


def test_set_text_cannot_target_a_button():
    source = '''
import geodepy
geodepy.name = "Wrong UI Type"
geodepy.id = "test.wrong-ui-type"
@geodepy.on_menu
def menu():
    geodepy.button("Press", on_click=pressed, id="button")
@geodepy.on_click
def pressed():
    geodepy.set_text("button", "Oops")
@geodepy.on_load
def on_load():
    pass
'''
    try:
        compile_source(source)
    except GeodePyError as error:
        assert error.code == "GPY1108"
        assert "only target a label" in str(error)
    else:
        raise AssertionError("Expected set_text button target to be rejected")


def test_native_toggle_generation_and_state_queries():
    source = '''
import geodepy
geodepy.name = "Toggle Test"
geodepy.id = "test.toggle"
@geodepy.on_menu
def menu():
    geodepy.toggle("Enable feature", on_click=changed, id="feature-toggle", default=True)
@geodepy.on_click
def changed():
    if geodepy.is_toggled("feature-toggle"):
        geodepy.log("enabled")
    else:
        geodepy.log("disabled")
        geodepy.set_toggled("feature-toggle", True)
@geodepy.on_load
def on_load():
    pass
'''
    result = compile_source(source)
    cpp = result["cpp"]
    assert 'CCMenuItemToggler::create' in cpp
    assert 'gpyToggle0->toggle(true);' in cpp
    assert '->isToggled()' in cpp
    assert 'gpyToggle->toggle(true)' in cpp
    assert 'log::info("enabled");' in cpp
    assert result["ui"][0]["kind"] == "toggle"


def test_toggle_state_api_rejects_non_toggle_node_ids():
    source = '''
import geodepy
geodepy.name = "Wrong Toggle"
geodepy.id = "test.wrong-toggle"
@geodepy.on_menu
def menu():
    geodepy.label("Not a toggle", id="status")
    geodepy.button("Run", on_click=pressed)
@geodepy.on_click
def pressed():
    if geodepy.is_toggled("status"):
        geodepy.log("bad")
@geodepy.on_load
def on_load():
    pass
'''
    try:
        compile_source(source)
    except GeodePyError as error:
        assert error.code == "GPY1108"
        assert "only target a toggle" in str(error)
    else:
        raise AssertionError("Expected non-toggle state query to be rejected")


def test_extended_cocos_node_operations_compile_to_native_calls():
    source = '''
import geodepy
geodepy.name = "Node Operations"
geodepy.id = "test.node-operations"
@geodepy.on_menu
def menu():
    geodepy.label("Status", position=(0, 0), id="status")
@geodepy.on_click
def pressed():
    geodepy.set_anchor("status", 0.5, 0.5)
    geodepy.set_scale_xy("status", 1.2, 0.8)
    geodepy.set_content_size("status", 120, 30)
    geodepy.set_z_order("status", 4)
    geodepy.set_cascade_opacity("status", True)
    geodepy.remove_node("status")
@geodepy.on_load
def on_load():
    pass
'''
    cpp = compile_source(source)["cpp"]
    assert "setAnchorPoint(CCPointMake(0.5, 0.5))" in cpp
    assert "setScaleX(1.2); gpyNode->setScaleY(0.8)" in cpp
    assert "setContentSize(CCSizeMake(120, 30))" in cpp
    assert "setZOrder(4)" in cpp
    assert "setCascadeOpacityEnabled(true)" in cpp
    assert "removeFromParentAndCleanup(true)" in cpp


def test_pythonic_node_handle_methods_compile_to_cocos2d_calls():
    source = '''
import geodepy
geodepy.name = "Node Handle"
geodepy.id = "test.node-handle"
@geodepy.on_click
def pressed():
    status = geodepy.node("status")
    status.set_position(10, 20)
    status.set_scale(1.25)
    status.set_scale_xy(1.0, 0.8)
    status.set_visible(False)
    status.set_rotation(15)
    status.set_anchor(0.5, 0.5)
    status.set_content_size(100, 40)
    status.set_z_order(3)
    status.set_opacity(200)
    status.set_color(255, 200, 100)
    status.set_text("Hidden")
    status.move_to(0.25, 100, 200)
    status.move_by(0.5, 10, 20)
    status.scale_to(0.3, 1.5)
    status.scale_by(0.3, 0.5)
    status.rotate_to(0.3, 45)
    status.rotate_by(0.3, 15)
    status.fade_to(0.5, 180)
    status.tint_to(0.5, 255, 128, 64)
    status.blink(1.0, 3)
    status.jump_to(0.8, 100, 200, 50, 2)
    status.jump_by(0.8, 10, 20, 25, 1)
    status.fade_in(0.2)
    status.fade_out(0.2)
    status.stop_actions()
    visible = status.is_visible()
    x = status.position_x()
    y = status.position_y()
    scale = status.scale()
    rotation = status.rotation()
    status.remove()
@geodepy.on_menu
def menu():
    geodepy.label("Status", position=(0, 0), id="status")
    geodepy.button("Press", on_click=pressed, position=(0, 0), id="press")
@geodepy.on_load
def on_load():
    pass
'''
    cpp = compile_source(source)["cpp"]
    assert "CCNode* gpy_status{};" in cpp
    assert "gpy_status = this->getChildByIDRecursive(\"status\");" in cpp
    assert "gpy_status->setPosition(CCPointMake(10, 20))" in cpp
    assert "gpy_status->setScale(1.25)" in cpp
    assert "gpy_status->setVisible(false)" in cpp
    assert "setString(std::string(\"Hidden\").c_str())" in cpp
    assert "CCMoveTo::create(0.25, CCPointMake(100, 200))" in cpp
    assert "CCMoveBy::create(0.5, CCPointMake(10, 20))" in cpp
    assert "CCScaleTo::create(0.3, 1.5)" in cpp
    assert "CCRotateTo::create(0.3, 45)" in cpp
    assert "CCFadeTo::create(0.5, static_cast<GLubyte>(180))" in cpp
    assert "CCTintTo::create(0.5, static_cast<GLubyte>(255), static_cast<GLubyte>(128), static_cast<GLubyte>(64))" in cpp
    assert "CCBlink::create(1.0, 3)" in cpp
    assert "CCJumpTo::create(0.8, CCPointMake(100, 200), 50, 2)" in cpp
    assert "CCJumpBy::create(0.8, CCPointMake(10, 20), 25, 1)" in cpp
    assert "CCFadeIn::create(0.2)" in cpp
    assert "CCFadeOut::create(0.2)" in cpp
    assert "stopAllActions()" in cpp
    assert "removeFromParentAndCleanup(true)" in cpp


def test_node_handle_is_rejected_from_mod_load_handler():
    source = '''
import geodepy
geodepy.name = "Bad Node Context"
geodepy.id = "test.bad-node-context"
@geodepy.on_load
def on_load():
    current = geodepy.node("status")
'''
    try:
        compile_source(source)
    except GeodePyError as error:
        assert error.code == "GPY1410"
    else:
        raise AssertionError("Expected node lookup outside a hooked layer to be rejected")


def test_node_handles_example_compiles():
    from pathlib import Path
    example = Path(__file__).parents[1] / "examples" / "node_handles" / "main.py"
    cpp = compile_source(example.read_text(encoding="utf-8"))["cpp"]
    assert 'getChildByIDRecursive("message")' in cpp
    assert "isVisible()" in cpp
    assert "setPosition(CCPointMake(0, 70))" in cpp
