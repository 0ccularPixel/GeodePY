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
