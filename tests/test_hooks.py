from geodepy.compiler import compile_source
from geodepy.diagnostics import GeodePyError


def test_generic_void_hook_compiles_to_geode_modify_class():
    source = '''
import geodepy
geodepy.name = "Hook Example"
geodepy.id = "test.hook"

@geodepy.hook("PlayLayer", "resetLevel")
def after_reset():
    geodepy.log("The level was reset")

@geodepy.on_load
def on_load():
    geodepy.log("Hook registered")
'''
    result = compile_source(source)
    cpp = result["cpp"]
    assert "#include <Geode/modify/PlayLayer.hpp>" in cpp
    assert "class $modify(GeodePyPlayLayerHooks, PlayLayer)" in cpp
    assert "void resetLevel() {" in cpp
    assert "PlayLayer::resetLevel();" in cpp
    assert 'log::info("The level was reset");' in cpp


def test_hook_can_replace_original_method():
    source = '''
import geodepy
geodepy.name = "Replace Hook"
geodepy.id = "test.replace-hook"
@geodepy.hook("PlayLayer", "resetLevel", call_original=False)
def replace_reset():
    geodepy.log("Original reset intentionally skipped")
@geodepy.on_load
def on_load():
    pass
'''
    cpp = compile_source(source)["cpp"]
    assert "void resetLevel() {" in cpp
    assert "PlayLayer::resetLevel();" not in cpp
    assert "Original reset intentionally skipped" in cpp


def test_hook_signature_rejects_invalid_class_or_method_names():
    source = '''
import geodepy
geodepy.name = "Invalid Hook"
geodepy.id = "test.invalid-hook"
@geodepy.hook("PlayLayer.hpp", "resetLevel")
def bad_hook():
    pass
@geodepy.on_load
def on_load():
    pass
'''
    try:
        compile_source(source)
    except GeodePyError as error:
        assert error.code == "GPY1300"
    else:
        raise AssertionError("Expected invalid hook class name to be rejected")


def test_hook_methods_cannot_declare_python_parameters():
    source = '''
import geodepy
geodepy.name = "Invalid Hook"
geodepy.id = "test.invalid-hook"
@geodepy.hook("PlayLayer", "resetLevel")
def bad_hook(value):
    pass
@geodepy.on_load
def on_load():
    pass
'''
    try:
        compile_source(source)
    except GeodePyError as error:
        assert error.code == "GPY1302"
    else:
        raise AssertionError("Expected hook parameter mismatch to be rejected")


def test_parameterized_void_hook_forwards_typed_arguments():
    source = '''
import geodepy
geodepy.name = "Parameterized Hook"
geodepy.id = "test.parameterized-hook"
@geodepy.hook("PlayLayer", "postUpdate", parameters=["float"])
def after_update(dt):
    if dt > 1.0:
        geodepy.warn(f"Large frame delta: {dt}")
@geodepy.on_load
def on_load():
    pass
'''
    cpp = compile_source(source)["cpp"]
    assert "void postUpdate(float dt) {" in cpp
    assert "PlayLayer::postUpdate(dt);" in cpp
    assert 'log::warn(fmt::format("Large frame delta: {}", dt));' in cpp


def test_non_void_hook_can_override_result_and_fall_back_to_original():
    source = '''
import geodepy
geodepy.name = "Return Hook"
geodepy.id = "test.return-hook"
@geodepy.hook("PlayLayer", "canPauseGame", returns="bool")
def can_pause():
    if False:
        return False
@geodepy.on_load
def on_load():
    pass
'''
    cpp = compile_source(source)["cpp"]
    assert "bool canPauseGame() {" in cpp
    assert "auto gpyOriginalResult = PlayLayer::canPauseGame();" in cpp
    assert "return false;" in cpp
    assert "return gpyOriginalResult;" in cpp


def test_hook_parameter_count_must_match_declared_cpp_signature():
    source = '''
import geodepy
geodepy.name = "Bad Signature"
geodepy.id = "test.bad-signature"
@geodepy.hook("PlayLayer", "postUpdate", parameters=["float"])
def bad_hook():
    pass
@geodepy.on_load
def on_load():
    pass
'''
    try:
        compile_source(source)
    except GeodePyError as error:
        assert error.code == "GPY1302"
    else:
        raise AssertionError("Expected hook parameter mismatch to be rejected")


def test_gameplay_hook_example_compiles():
    from pathlib import Path
    example = Path(__file__).parents[1] / "examples" / "gameplay_hook" / "main.py"
    result = compile_source(example.read_text(encoding="utf-8"))
    cpp = result["cpp"]
    assert "void resetLevel() {" in cpp
    assert "void postUpdate(float dt) {" in cpp
    assert "PlayLayer::postUpdate(dt);" in cpp
    assert "fmt::format" in cpp


def test_hook_accepts_custom_geode_cpp_parameter_types():
    source = '''
import geodepy
geodepy.name = "Object Hook"
geodepy.id = "test.object-hook"
@geodepy.hook("PlayLayer", "manualUpdateObjectColors", parameters=["GameObject*"])
def after_object_color_update(object):
    geodepy.log(f"Updated object: {object}")
@geodepy.on_load
def on_load():
    pass
'''
    cpp = compile_source(source)["cpp"]
    assert "void manualUpdateObjectColors(GameObject* object) {" in cpp
    assert "PlayLayer::manualUpdateObjectColors(object);" in cpp
    assert 'fmt::format("Updated object: {}", object)' in cpp


def test_hook_rejects_cpp_type_injection():
    source = '''
import geodepy
geodepy.name = "Unsafe Type"
geodepy.id = "test.unsafe-type"
@geodepy.hook("PlayLayer", "postUpdate", parameters=["float); system(0); void ("])
def bad_hook(value):
    pass
@geodepy.on_load
def on_load():
    pass
'''
    try:
        compile_source(source)
    except GeodePyError as error:
        assert error.code == "GPY1302"
    else:
        raise AssertionError("Expected unsafe C++ type to be rejected")


def test_const_qualified_hook_signature_is_preserved():
    source = '''
import geodepy
geodepy.name = "Const Hook"
geodepy.id = "test.const-hook"
@geodepy.hook("PlayLayer", "isPaused", returns="bool", const_method=True)
def is_paused():
    return True
@geodepy.on_load
def on_load():
    pass
'''
    cpp = compile_source(source)["cpp"]
    assert "bool isPaused() const {" in cpp
    assert "auto gpyOriginalResult = PlayLayer::isPaused();" in cpp
    assert "return true;" in cpp


def test_keybind_supports_release_repeat_and_event_context():
    source = '''
import geodepy
geodepy.name = "Keybind Events"
geodepy.id = "test.keybind-events"
geodepy.settings = [{
    "id": "tools-key",
    "type": "keybind",
    "name": "Tools",
    "default": "Ctrl+P",
    "category": "universal",
}]

@geodepy.on_keybind("tools-key", trigger="both", allow_repeat=True)
def tools_key(down, repeat, timestamp):
    if down:
        geodepy.log(f"Pressed at {timestamp}; repeat={repeat}")
    else:
        geodepy.log("Released")

@geodepy.on_load
def on_load():
    pass
'''
    cpp = compile_source(source)["cpp"]
    assert 'listenForKeybindSettingPresses("tools-key"' in cpp
    assert "if (true && true) {" in cpp
    assert "bool down, bool repeat, double timestamp" in cpp
    assert "fmt::format(\"Pressed at {}; repeat={}\", timestamp, repeat)" in cpp
    assert 'log::info("Released");' in cpp


def test_keybind_release_only_filters_key_down_events():
    source = '''
import geodepy
geodepy.name = "Keybind Release"
geodepy.id = "test.keybind-release"
geodepy.settings = [{
    "id": "release-key",
    "type": "keybind",
    "name": "Release",
    "default": "Ctrl+P",
    "category": "universal",
}]
@geodepy.on_keybind("release-key", trigger="release")
def released():
    geodepy.log("Released")
@geodepy.on_load
def on_load():
    pass
'''
    cpp = compile_source(source)["cpp"]
    assert "if (!down && !repeat) {" in cpp


def test_keybind_rejects_invalid_event_parameters():
    source = '''
import geodepy
geodepy.name = "Bad Keybind"
geodepy.id = "test.bad-keybind"
geodepy.settings = [{
    "id": "bad-key",
    "type": "keybind",
    "name": "Bad",
    "default": "Ctrl+P",
    "category": "universal",
}]
@geodepy.on_keybind("bad-key")
def bad_key(down):
    pass
@geodepy.on_load
def on_load():
    pass
'''
    try:
        compile_source(source)
    except GeodePyError as error:
        assert error.code == "GPY1501"
    else:
        raise AssertionError("Expected invalid keybind callback signature to be rejected")
