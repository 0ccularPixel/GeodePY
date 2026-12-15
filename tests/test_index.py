import json
from types import SimpleNamespace
from geodepy.index import IndexClient, IndexMod


def test_index_mod_accepts_direct_payload():
    mod = IndexMod.from_payload({
        "id": "example.mod", "name": "Example Mod",
        "version": "v1.2.3", "developer": "Example",
        "api": {"headers": ["include/API.hpp"]},
    })
    assert mod.id == "example.mod"
    assert mod.name == "Example Mod"
    assert mod.version == "v1.2.3"
    assert mod.api_headers == ("include/API.hpp",)


def test_index_mod_accepts_wrapped_payload():
    mod = IndexMod.from_payload({"data": {"mod": {"id": "example.mod", "name": "Example"}}})
    assert mod.id == "example.mod"


def test_index_client_requests_official_mod_id_route(tmp_path, monkeypatch):
    requested = {}
    class FakeResponse:
        def __enter__(self): return self
        def __exit__(self, *args): return False
        def read(self):
            return json.dumps({"id": "geode.node-ids", "name": "Node IDs"}).encode()
    def fake_urlopen(request, timeout):
        requested["url"] = request.full_url
        requested["timeout"] = timeout
        return FakeResponse()
    monkeypatch.setattr("geodepy.index.client.urlopen", fake_urlopen)
    mod = IndexClient(timeout=3).get_mod("geode.node-ids")
    assert mod.id == "geode.node-ids"
    assert requested["url"] == "https://api.geode-sdk.org/v1/mods/geode.node-ids"
    assert requested["timeout"] == 3


def test_index_mod_reads_geode_mod_json_api_include_patterns():
    mod = IndexMod.from_payload({
        "id": "geode.texture-loader",
        "api": {"include": ["include/*.hpp"]},
    })
    assert mod.api_headers == ("include/*.hpp",)
