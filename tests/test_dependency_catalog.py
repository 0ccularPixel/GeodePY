from geodepy.builtins.dependencies import find_dependency


def test_node_ids_is_discoverable_by_name_and_id():
    assert find_dependency("node ids")[0].id == "geode.node-ids"
    assert find_dependency("geode.node-ids")[0].version == "v1.10.0"


def test_empty_query_returns_catalog():
    assert len(find_dependency("")) >= 1
