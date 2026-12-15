from geodepy.builtins import BUILTIN_APIS, NodeIDsIntegration, get_api
from geodepy.dependencies import add_dependency


def test_common_api_catalog_contains_core_types():
    assert get_api("cocos2d.CCNode")["cpp"] == "cocos2d::CCNode"
    assert get_api("geode.node_ids")["cpp"] == "geode::node_ids"
    assert get_api("geodepy.node_ids")["kind"] == "catalog"
    assert get_api("api.hjfod.gmd_api")["mod_id"] == "hjfod.gmd-api"
    assert get_api("api.geode.texture_loader")["mod_id"] == "geode.texture-loader"
    assert "geode.log" in BUILTIN_APIS


def test_node_ids_is_a_required_external_mod_dependency():
    assert NodeIDsIntegration.cpp_include() == "#include <Geode/utils/NodeIDs.hpp>"
    assert NodeIDsIntegration().dependency_manifest_entry() == {
        "geode.node-ids": ">=v1.25.1"
    }


def test_add_dependency_preserves_existing_manifest(tmp_path):
    manifest = tmp_path / "mod.json"
    manifest.write_text('{"id":"example.mod","version":"1.0.0"}', encoding="utf-8")
    result = add_dependency(manifest, {"id": "geode.node-ids", "version": ">=v1.25.1"})
    assert result["id"] == "example.mod"
    assert result["dependencies"]["geode.node-ids"] == ">=v1.25.1"


def test_optional_dependency_uses_geode_manifest_object(tmp_path):
    manifest = tmp_path / "mod.json"
    manifest.write_text('{"id":"example.mod"}', encoding="utf-8")
    result = add_dependency(manifest, {
        "id": "optional.mod", "version": ">=v2.0.0", "required": False
    })
    assert result["dependencies"]["optional.mod"] == {
        "version": ">=v2.0.0", "required": False
    }
