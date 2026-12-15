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
    resolver = DependencyResolver(tmp_path / "cache", index=SimpleNamespace(get_mod=lambda mod_id: mod),
                                  website=SimpleNamespace(get_source_url=lambda mod_id: None))
    result = resolver.resolve(DependencySpec("author.closed-api"))
    assert result.id == "author.closed-api"
    assert result.api_headers == ["include/API.hpp"]
    assert result.source_path is None
    assert "website listing" in result.warning


def test_resolver_falls_back_to_source_mod_json_api_headers(tmp_path, monkeypatch):
    import json
    source = tmp_path / "repo"
    (source / "include").mkdir(parents=True)
    (source / "include" / "Public.h").write_text("#pragma once\n", encoding="utf-8")
    (source / "mod.json").write_text(json.dumps({
        "id": "author.header-api",
        "api": {"include": ["include/*.h"]},
    }), encoding="utf-8")
    mod = IndexMod.from_payload({
        "id": "author.header-api",
        "links": {"source": "https://github.com/author/header-api"},
    })
    resolver = DependencyResolver(tmp_path / "cache",
        index=SimpleNamespace(get_mod=lambda mod_id: mod))
    monkeypatch.setattr(resolver, "_checkout_source",
        lambda url, destination, version=None: (source, None))
    result = resolver.resolve(DependencySpec("author.header-api"))
    assert result.api_headers == ["include/*.h"]
    assert result.discovered_headers == ["include/Public.h"]


def test_resolver_invalidates_source_cache_when_version_or_repository_changes(tmp_path, monkeypatch):
    cache = tmp_path / "cache"
    root = cache / "author.cached-api"
    old_source = root / "source"
    old_source.mkdir(parents=True)
    (old_source / "stale.hpp").write_text("// stale", encoding="utf-8")
    (root / "resolved-version.txt").write_text("v1.0.0", encoding="utf-8")
    (root / "resolved-source-url.txt").write_text("https://github.com/old/api", encoding="utf-8")
    fresh_source = tmp_path / "fresh"
    fresh_source.mkdir()
    mod = IndexMod.from_payload({
        "id": "author.cached-api",
        "version": "v2.0.0",
        "links": {"source": "https://github.com/new/api"},
    })
    resolver = DependencyResolver(cache, index=SimpleNamespace(get_mod=lambda mod_id: mod))

    def checkout(url, destination, version=None):
        assert not destination.exists()
        assert url == "https://github.com/new/api"
        assert version == "v2.0.0"
        return fresh_source, None

    monkeypatch.setattr(resolver, "_checkout_source", checkout)
    result = resolver.resolve(DependencySpec("author.cached-api"))
    assert result.source_path == str(fresh_source)
    assert (root / "resolved-version.txt").read_text(encoding="utf-8") == "v2.0.0"
    assert (root / "resolved-source-url.txt").read_text(encoding="utf-8") == "https://github.com/new/api"


def test_resolver_uses_geode_website_source_link_when_index_has_none(tmp_path, monkeypatch):
    source = tmp_path / "website-source"
    (source / "include").mkdir(parents=True)
    (source / "include" / "API.hpp").write_text("#pragma once\n", encoding="utf-8")
    mod = IndexMod.from_payload({
        "id": "author.website-api",
        "version": "v1.0.0",
        "api": {"headers": ["include/*.hpp"]},
    })
    website = SimpleNamespace(get_source_url=lambda mod_id: "https://github.com/author/website-api")
    resolver = DependencyResolver(tmp_path / "cache",
        index=SimpleNamespace(get_mod=lambda mod_id: mod), website=website)
    monkeypatch.setattr(resolver, "_checkout_source",
        lambda url, destination, version=None: (source, None))
    result = resolver.resolve(DependencySpec("author.website-api"))
    assert result.source_url == "https://github.com/author/website-api"
    assert result.discovered_headers == ["include/API.hpp"]


def test_resolver_retries_geode_website_link_after_index_source_checkout_fails(tmp_path, monkeypatch):
    source = tmp_path / "working-source"
    source.mkdir()
    mod = IndexMod.from_payload({
        "id": "author.retry-api",
        "version": "v1.0.0",
        "links": {"source": "https://github.com/author/broken-repository"},
    })
    website = SimpleNamespace(get_source_url=lambda mod_id: "https://github.com/author/working-repository")
    resolver = DependencyResolver(tmp_path / "cache",
        index=SimpleNamespace(get_mod=lambda mod_id: mod), website=website)
    attempts = []

    def checkout(url, destination, version=None):
        attempts.append(url)
        if "broken-repository" in url:
            return None, "repository unavailable"
        return source, None

    monkeypatch.setattr(resolver, "_checkout_source", checkout)
    result = resolver.resolve(DependencySpec("author.retry-api"))
    assert attempts == [
        "https://github.com/author/broken-repository",
        "https://github.com/author/working-repository",
    ]
    assert result.source_url == "https://github.com/author/working-repository"
    assert result.source_path == str(source)
    assert result.warning is None
