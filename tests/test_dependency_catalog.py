from geodepy.builtins.dependencies import find_dependency
from geodepy.dependencies import Deps, DependencySpec


def test_node_ids_alias_resolves_to_real_mod_id():
    found = find_dependency("geode.node_ids")
    assert found["id"] == "geode.node-ids"
    assert found["version"] == ">=v1.25.1"


def test_gmd_api_alias_resolves_to_index_mod_id_and_header():
    found = find_dependency("geode.gmd_api")
    assert found["id"] == "hjfod.gmd-api"
    assert found["header"] == "hjfod.gmd-api/include/GMD.hpp"


def test_texture_loader_api_alias_resolves_public_header():
    found = find_dependency("geode.texture_loader")
    assert found["id"] == "geode.texture-loader"
    assert found["header"] == "geode.texture-loader/include/TextureLoader.hpp"


def test_deps_supports_required_and_optional_mods():
    deps = Deps(loaddep=["geode.node_ids", "geode.gmd_api", "geode.texture_loader"], optional="someone.cool-api")
    assert deps.dependencies[0].id == "geode.node-ids"
    assert deps.dependencies[0].required is True
    assert deps.dependencies[1].id == "hjfod.gmd-api"
    assert deps.dependencies[1].required is True
    assert deps.dependencies[2].id == "geode.texture-loader"
    assert deps.dependencies[2].required is True
    assert deps.dependencies[3].id == "someone.cool-api"
    assert deps.dependencies[3].required is False


def test_dependency_spec_can_pin_version():
    spec = DependencySpec("some.mod", ">=v2.0.0")
    assert spec.version == ">=v2.0.0"
