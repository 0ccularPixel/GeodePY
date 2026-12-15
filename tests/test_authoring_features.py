from geodepy import Deps, dependency
from geodepy.compiler import compile_source


def test_any_geode_mod_can_be_declared_without_allowlist_or_network():
    spec = dependency.load("jouca.badgesapi", ">=v1.2.0")
    deps = Deps(spec, dependency.load("some.new-mod"))
    assert [(item.id, item.version, item.required) for item in deps.dependencies] == [
        ("jouca.badgesapi", ">=v1.2.0", True),
        ("some.new-mod", "any", True),
    ]


def test_compiler_reads_dependency_load_inside_positional_deps():
    source = '''
import geodepy
geodepy.name = "Test"
geodepy.id = "test.mod"
deps = geodepy.Deps(
    geodepy.dependency.load("jouca.badgesapi", ">=v1.2.0"),
    geodepy.dependency.load("another.mod"),
)
@geodepy.on_load
def on_load():
    geodepy.log("loaded")
'''
    result = compile_source(source)
    assert result["dependencies"] == [
        {"id": "jouca.badgesapi", "version": ">=v1.2.0", "required": True},
        {"id": "another.mod", "version": "any", "required": True},
    ]


def test_menu_button_and_click_callback_compile_to_native_geode_ui():
    source = '''
import geodepy
geodepy.name = "Button Test"
geodepy.id = "test.button"
@geodepy.on_menu
def menu():
    geodepy.label("My Mod", position=(0, 100), id="title")
    geodepy.button("Press Me", on_click=pressed, position=(0, 0), id="press-button")
@geodepy.on_click
def pressed():
    geodepy.alert("Clicked", "Button was pressed", "OK")
@geodepy.on_load
def on_load():
    geodepy.log("Loaded")
'''
    result = compile_source(source, "button_test.py")
    cpp = result["cpp"]
    assert "class $modify(GeodePyMenuLayer, MenuLayer)" in cpp
    assert 'CCLabelBMFont::create("My Mod", "bigFont.fnt")' in cpp
    assert 'ButtonSprite::create("Press Me")' in cpp
    assert 'menu_selector(GeodePyMenuLayer::gpy_click_pressed)' in cpp
    assert 'FLAlertLayer::create("Clicked", "Button was pressed", "OK")->show();' in cpp
    assert 'gpyButton1->setID("press-button")' in cpp
    assert len(result["ui"]) == 2


def test_button_requires_a_real_click_callback():
    source = '''
import geodepy
geodepy.name = "Bad"
geodepy.id = "test.bad"
@geodepy.on_menu
def menu():
    geodepy.button("No callback", on_click=missing)
@geodepy.on_load
def on_load():
    pass
'''
    try:
        compile_source(source)
    except Exception as error:
        assert "not decorated with @geodepy.on_click" in str(error)
    else:
        raise AssertionError("Expected callback validation error")
