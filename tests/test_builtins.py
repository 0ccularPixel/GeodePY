from geodepy.builtins import BUILTIN_APIS, NodeIDsIntegration, get_api
from geodepy.dependencies import add_dependency


def test_common_api_catalog_contains_core_types():
    assert get_api("cocos2d.CCNode")["cpp"] == "cocos2d::CCNode"
    assert "geode.log" in BUILTIN_APIS


def test_node_ids_is_a_required_external_mod_dependency():
    integration = NodeIDsIntegration()
    assert integration.dependency_manifest_entry() == {
        "id": "geode.node-ids",
        "version": ">=1.10.0",
        "importance": "required",
    }
    assert integration.provide_for_snippet() == "NodeIDs::provideFor(this);"


def test_add_dependency_preserves_existing_manifest(tmp_path):
    manifest = tmp_path / "mod.json"
    manifest.write_text('{"id":"example.mod","version":"1.0.0"}', encoding="utf-8")

    result = add_dependency(
        manifest,
        NodeIDsIntegration().dependency_manifest_entry(),
    )

    assert result["id"] == "example.mod"
    assert result["dependencies"][0]["id"] == "geode.node-ids"
