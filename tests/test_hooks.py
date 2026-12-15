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
        assert error.code == "GPY1109"
    else:
        raise AssertionError("Expected Python hook parameters to be rejected")
