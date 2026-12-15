from geodepy.builtins.dependencies import find_dependency
from geodepy.dependencies import Deps


def test_node_ids_alias_resolves_to_real_mod_id():
    found = find_dependency("geode.node_ids")
    assert found["id"] == "geode.node-ids"
    assert found["version"] == ">=v1.24.1"


def test_deps_exposes_required_and_optional_mod_dependencies():
    deps = Deps(loaddep="geode.node_ids", optional="someone.cool-api")
    assert deps.dependencies[0].id == "geode.node-ids"
    assert deps.dependencies[0].required is True
    assert deps.dependencies[1].id == "someone.cool-api"
    assert deps.dependencies[1].required is False
