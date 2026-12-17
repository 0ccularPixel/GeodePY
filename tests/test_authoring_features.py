from geodepy import Deps, dependency
from geodepy.compiler import compile_source


def test_any_geode_mod_can_be_declared_without_allowlist_or_network():
    spec = dependency.load("jouca.badgesapi", ">=v1.2.0")
    deps = Deps(spec, dependency.load("some.new-mod"))
    assert dependency.load("geode.node_ids").id == "geode.node-ids"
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
    assert "#include <Geode/modify/MenuLayer.hpp>" in cpp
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

def test_compile_project_adds_resolved_public_headers_and_keeps_source_map(tmp_path):
    import json
    from geodepy.compiler import compile_project
    from geodepy.dependencies.resolver import ResolvedDependency

    (tmp_path / "mod.json").write_text(json.dumps({
        "id": "test.mod", "name": "Test", "version": "v1.0.0", "dependencies": {}
    }), encoding="utf-8")
    (tmp_path / "CMakeLists.txt").write_text("project(Test)", encoding="utf-8")
    (tmp_path / "main.py").write_text('''
import geodepy
geodepy.name = "Test"
geodepy.id = "test.mod"
deps = geodepy.Deps(geodepy.dependency.load("author.public-api"))
@geodepy.on_load
def on_load():
    geodepy.log("compiled")
''', encoding="utf-8")
    resolved = ResolvedDependency(
        id="author.public-api", version="v1.0.0", required=True,
        website_url="https://geode-sdk.org/mods/author.public-api",
        source_url="https://github.com/author/public-api", source_path="cache/source",
        api_headers=["include/*.hpp"], discovered_headers=["include/API.hpp"],
    )
    output = compile_project(tmp_path, resolved_dependencies=[resolved])
    generated = output.read_text(encoding="utf-8")
    assert "#include <author.public-api/include/API.hpp>" in generated
    mapping = json.loads((tmp_path / ".geodepy-map.json").read_text(encoding="utf-8"))
    for item in mapping:
        lines = generated.splitlines()
        assert lines[item["cpp_line"] - 1].strip()


def test_documented_menu_button_example_compiles():
    from pathlib import Path
    example = Path(__file__).parents[1] / "examples" / "menu_buttons" / "main.py"
    result = compile_source(example.read_text(encoding="utf-8"))
    assert len(result["ui"]) == 3
    assert "FLAlertLayer::create" in result["cpp"]
    assert "CCMenuItemToggler::create" in result["cpp"]
    assert "->isToggled()" in result["cpp"]


def test_on_update_is_lowered_to_native_play_layer_hook():
    source = '''
import geodepy
geodepy.name = "Update Example"
geodepy.id = "test.update-example"
@geodepy.on_update
def update(dt):
    if dt > 0.1:
        geodepy.warn("Large frame")
@geodepy.on_load
def on_load():
    pass
'''
    cpp = compile_source(source)["cpp"]
    assert "class $modify(GeodePyPlayLayerHooks, PlayLayer)" in cpp
    assert "void postUpdate(float dt)" in cpp
    assert "PlayLayer::postUpdate(dt);" in cpp
    assert 'log::warn("Large frame");' in cpp


def test_on_update_requires_dt_parameter():
    source = '''
import geodepy
geodepy.name = "Bad Update"
geodepy.id = "test.bad-update"
@geodepy.on_update
def update(delta):
    pass
@geodepy.on_load
def on_load():
    pass
'''
    try:
        compile_source(source)
    except Exception as error:
        assert "exactly one parameter named dt" in str(error)
    else:
        raise AssertionError("Expected on_update parameter validation")


def test_gameplay_helpers_lower_to_native_geode_calls():
    source = '''
import geodepy
geodepy.name = "Native Helpers"
geodepy.id = "test.native-helpers"
@geodepy.on_load
def on_load():
    width = geodepy.window_width()
    height = geodepy.window_height()
    value = geodepy.random_int(1, 10)
    chance = geodepy.random_float(0.0, 1.0)
    geodepy.play_sound("click")
    geodepy.log(f"{width}x{height}: {value}, {chance}")
'''
    cpp = compile_source(source)["cpp"]
    assert "CCDirector::sharedDirector()->getWinSize().width" in cpp
    assert "CCDirector::sharedDirector()->getWinSize().height" in cpp
    assert "std::rand()" in cpp
    assert "FMODAudioEngine::sharedEngine()->playEffect(\"click\");" in cpp


def test_gameplay_basics_example_compiles():
    from pathlib import Path
    example = Path(__file__).parents[1] / "examples" / "gameplay_basics" / "main.py"
    cpp = compile_source(example.read_text(encoding="utf-8"))["cpp"]
    assert "PlayLayer::postUpdate(dt);" in cpp
    assert "FMODAudioEngine" not in cpp
    assert "getSavedValue<long long>" in cpp
    assert "CCDirector::sharedDirector()->getWinSize().width" in cpp


def test_image_button_compiles_to_sprite_backed_native_menu_item():
    source = '''
import geodepy
geodepy.name = "Image Button"
geodepy.id = "test.image-button"
@geodepy.on_menu
def menu():
    geodepy.image_button("icons/action.png", on_click=pressed,
                         position=(25, 40), id="action-image", scale=0.75)
@geodepy.on_click
def pressed():
    geodepy.log("Image button pressed")
@geodepy.on_load
def on_load():
    pass
'''
    result = compile_source(source)
    assert result["ui"][0]["kind"] == "image_button"
    assert 'CCSprite::create("icons/action.png"_spr)' in result["cpp"]
    assert "CCMenuItemSpriteExtra::create(gpyImageButton0Sprite" not in result["cpp"]
    assert "CCMenuItemSpriteExtra::create(gpyImageButtonSprite0" in result["cpp"]
    assert 'gpyImageButton0->setID("action-image")' in result["cpp"]
