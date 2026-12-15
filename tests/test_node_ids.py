from geodepy import node_ids
from geodepy.builtins import NODE_ID_CATALOG, NODE_ID_SOURCES, NODE_IDS_VERSION, render_cpp_header


def test_node_id_catalog_has_common_menu_and_pause_ids():
    assert node_ids.MenuLayer.play_button == "play-button"
    assert node_ids.MenuLayer.bottom_menu == "bottom-menu"
    assert node_ids.PauseLayer.retry_button == "retry-button"
    assert node_ids.PauseLayer.coin_1 == "coin-1"


def test_editor_node_ids_are_available():
    assert node_ids.EditorUI.playtest_button == "playtest-button"
    assert node_ids.EditorUI.move_up_button == "move-up-button"
    assert node_ids.EditorUI.zoom_in_button == "zoom-in-button"


def test_node_id_catalog_lookup_and_search():
    assert node_ids.get("PauseLayer", "play-button") == "play-button"
    matches = node_ids.find("checkpoint")
    assert any("checkpoint" in node_id for _, node_id in matches)


def test_node_id_catalog_records_upstream_version():
    assert NODE_IDS_VERSION == "v1.25.1"
    assert "PauseLayer" in NODE_ID_CATALOG


def test_node_id_catalog_generates_native_cpp_constants():
    header = render_cpp_header()
    assert "namespace geodepy::node_ids" in header
    assert 'inline constexpr char play_button[] = "play-button";' in header
    assert 'inline constexpr char move_up_button[] = "move-up-button";' in header


def test_node_id_lookup_can_emit_cpp_literals_and_source_provenance():
    assert node_ids.PauseLayer.cpp_literal("play-button") == '"play-button"'
    assert "geode-sdk/NodeIDs" in NODE_ID_SOURCES["PauseLayer"]


def test_python_node_id_attribute_lowers_to_native_string_literal():
    from geodepy.compiler import compile_source

    source = '''
import geodepy
geodepy.name = "Node ID Test"
geodepy.id = "test.node-id"
@geodepy.on_menu
def menu():
    geodepy.button("Use", on_click=pressed)
@geodepy.on_click
def pressed():
    main_menu_id = geodepy.node_ids.MenuLayer.main_menu
    geodepy.log(main_menu_id)
@geodepy.on_load
def on_load():
    pass
'''
    cpp = compile_source(source)["cpp"]
    assert 'gpy_main_menu_id = "main-menu";' in cpp
    assert 'log::info("{}", gpy_main_menu_id);' in cpp


def test_imported_node_ids_alias_lowers_to_native_string_literal():
    from geodepy.compiler import compile_source

    source = '''
from geodepy import node_ids
import geodepy
geodepy.name = "Node ID Alias"
geodepy.id = "test.node-id-alias"
@geodepy.on_load
def on_load():
    node = node_ids.MenuLayer.main_menu
    geodepy.log(node)
'''
    cpp = compile_source(source)["cpp"]
    assert 'gpy_node = "main-menu";' in cpp


def test_unknown_python_node_id_is_a_compile_error():
    from geodepy.compiler import compile_source
    from geodepy.diagnostics import GeodePyError

    source = '''
import geodepy
geodepy.name = "Bad Node ID"
geodepy.id = "test.bad-node-id"
@geodepy.on_load
def on_load():
    node = geodepy.node_ids.MenuLayer.not_a_real_button
'''
    try:
        compile_source(source)
    except GeodePyError as error:
        assert error.code == "GPY1400"
    else:
        raise AssertionError("Expected unknown NodeID to be rejected")


def test_node_id_get_function_lowers_to_native_string_literal():
    from geodepy.compiler import compile_source

    source = '''
import geodepy
geodepy.name = "Node ID Get"
geodepy.id = "test.node-id-get"
@geodepy.on_load
def on_load():
    node = geodepy.node_ids.get("MenuLayer", "main-menu")
    geodepy.log(node)
'''
    cpp = compile_source(source)["cpp"]
    assert 'gpy_node = "main-menu";' in cpp


def test_node_id_get_rejects_unknown_values():
    from geodepy.compiler import compile_source
    from geodepy.diagnostics import GeodePyError

    source = '''
import geodepy
geodepy.name = "Unknown Node ID"
geodepy.id = "test.unknown-node-id"
@geodepy.on_load
def on_load():
    node = geodepy.node_ids.get("MenuLayer", "not-real")
'''
    try:
        compile_source(source)
    except GeodePyError as error:
        assert error.code == "GPY1400"
    else:
        raise AssertionError("Expected unknown NodeID get() value to be rejected")
