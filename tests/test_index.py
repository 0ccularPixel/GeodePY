from geodepy.index import IndexMod


def test_index_mod_accepts_direct_payload():
    mod = IndexMod.from_payload({
        "id": "example.mod", "name": "Example Mod",
        "version": "v1.2.3", "developer": "Example",
    })
    assert mod.id == "example.mod"
    assert mod.name == "Example Mod"
    assert mod.version == "v1.2.3"


def test_index_mod_accepts_wrapped_payload():
    mod = IndexMod.from_payload({"mod": {"id": "example.mod", "name": "Example"}})
    assert mod.id == "example.mod"
