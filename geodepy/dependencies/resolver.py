"""Resolve Geode Index metadata and inspect public API source repositories."""
from __future__ import annotations
from dataclasses import dataclass, asdict
import fnmatch
import json
from pathlib import Path
import subprocess
from typing import Any
from geodepy.dependencies.declarations import DependencySpec
from geodepy.index import IndexClient, IndexMod

@dataclass(slots=True)
class ResolvedDependency:
    id: str
    version: str | None
    required: bool
    website_url: str
    source_url: str | None
    source_path: str | None
    api_headers: list[str]
    discovered_headers: list[str]
    warning: str | None = None
    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

class DependencyResolver:
    """Resolve arbitrary mod IDs; Geode CLI remains responsible for linking packages."""
    def __init__(self, cache_dir: str | Path = ".geodepy/dependencies",
                 index: IndexClient | None = None, timeout: float = 20.0):
        self.cache_dir = Path(cache_dir)
        self.index = index or IndexClient(timeout=timeout)

    @staticmethod
    def _source_url(mod: IndexMod) -> str | None:
        raw = mod.raw or {}
        links = raw.get("links") if isinstance(raw.get("links"), dict) else {}
        candidate = links.get("source") or raw.get("repository") or raw.get("source")
        if isinstance(candidate, dict):
            candidate = candidate.get("url")
        if not isinstance(candidate, str) or not candidate.startswith(("https://", "http://")):
            return None
        return candidate

    def resolve(self, spec: DependencySpec) -> ResolvedDependency:
        mod = self.index.get_mod(spec.id)
        source_url = self._source_url(mod)
        root = self.cache_dir / spec.id
        root.mkdir(parents=True, exist_ok=True)
        (root / "index-metadata.json").write_text(
            json.dumps(mod.raw or {}, indent=2), encoding="utf-8")
        source_path = None
        warning = None
        if source_url:
            source_path, warning = self._checkout_source(source_url, root / "source")
        else:
            warning = "The Geode listing does not advertise a public source repository."
        headers = list(mod.api_headers)
        discovered = []
        if source_path:
            for pattern in headers:
                normalized = pattern.replace(chr(92), "/").lstrip("./")
                for candidate in source_path.rglob("*.hpp"):
                    relative = candidate.relative_to(source_path).as_posix()
                    if fnmatch.fnmatchcase(relative, normalized):
                        discovered.append(relative)
            discovered = sorted(set(discovered))
            if headers and not discovered:
                warning = "Source was retrieved, but no files matched the advertised API header patterns."
        elif headers:
            warning = (warning or "") + " Public API header patterns are known, but source could not be inspected."
        return ResolvedDependency(mod.id, mod.version, spec.required,
            f"https://geode-sdk.org/mods/{mod.id}", source_url,
            str(source_path) if source_path else None, headers, discovered, warning)

    @staticmethod
    def _checkout_source(url: str, destination: Path):
        if destination.is_dir() and any(destination.iterdir()):
            return destination, None
        if destination.exists():
            import shutil
            shutil.rmtree(destination)
        destination.parent.mkdir(parents=True, exist_ok=True)
        try:
            result = subprocess.run(["git", "clone", "--depth", "1", "--filter=blob:none",
                url, str(destination)], text=True, capture_output=True, timeout=180, check=False)
        except (OSError, subprocess.TimeoutExpired) as error:
            return None, f"Could not retrieve source repository: {error}"
        if result.returncode:
            return None, "Source checkout failed: " + (result.stderr.strip()[-600:] or "git clone failed")
        return destination, None

    def resolve_all(self, specs: list[DependencySpec]) -> list[ResolvedDependency]:
        results = []
        for spec in specs:
            try:
                results.append(self.resolve(spec))
            except Exception as error:
                results.append(ResolvedDependency(spec.id, None, spec.required,
                    f"https://geode-sdk.org/mods/{spec.id}", None, None, [], [], str(error)))
        return results
