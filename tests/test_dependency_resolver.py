from pathlib import Path
from types import SimpleNamespace
from geodepy.dependencies import DependencySpec, DependencyResolver
from geodepy.index import IndexMod


def test_resolver_follows_index_source_link_and_finds_advertised_headers(tmp_path, monkeypatch):
    source = tmp_path / "fake-source"
    (source / "include").mkdir(parents=True)
    (source / "include" / "Public.hpp").write_text("#pragma once\n", encoding="utf-8")
    mod = IndexMod.from_payload({
        "id": "author.public-api",
        "name": "Public API",
        "version": "v1.2.3",
        "links": {"source": "https://github.com/author/public-api"},
        "api": {"headers": ["include/*.hpp"]},
    })
    resolver = DependencyResolver(tmp_path / "cache", index=SimpleNamespace(get_mod=lambda mod_id: mod))
    monkeypatch.setattr(resolver, "_checkout_source",
        lambda url, destination, version=None: (source, None))
    result = resolver.resolve(DependencySpec("author.public-api"))
    assert result.website_url == "https://geode-sdk.org/mods/author.public-api"
    assert result.source_url == "https://github.com/author/public-api"
    assert result.discovered_headers == ["include/Public.hpp"]
    assert result.warning is None


def test_resolver_reports_missing_source_without_failing_dependency(tmp_path):
    mod = IndexMod.from_payload({
        "id": "author.closed-api",
        "api": {"headers": ["include/API.hpp"]},
    })
    resolver = DependencyResolver(tmp_path / "cache", index=SimpleNamespace(get_mod=lambda mod_id: mod))
    result = resolver.resolve(DependencySpec("author.closed-api"))
    assert result.id == "author.closed-api"
    assert result.api_headers == ["include/API.hpp"]
    assert result.source_path is None
    assert "does not advertise" in result.warning
