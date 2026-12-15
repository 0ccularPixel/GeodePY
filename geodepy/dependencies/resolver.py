"""Resolve Geode Index metadata and inspect public API source repositories."""
from __future__ import annotations
from dataclasses import dataclass, asdict
import fnmatch
import json
import os
from pathlib import Path
import shutil
import subprocess
from typing import Any
from geodepy.dependencies.declarations import DependencySpec
from geodepy.index import GeodeWebsiteClient, IndexClient, IndexMod, normalize_repository_url
from geodepy.sdk import ClangASTScanner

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
    api_symbols: list[dict[str, Any]] | None = None
    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

class DependencyResolver:
    """Resolve arbitrary mod IDs; Geode CLI remains responsible for linking packages."""
    def __init__(self, cache_dir: str | Path = ".geodepy/dependencies",
                 index: IndexClient | None = None, timeout: float = 20.0,
                 website: GeodeWebsiteClient | None = None):
        self.cache_dir = Path(cache_dir)
        self.index = index or IndexClient(timeout=timeout)
        self.website = website or GeodeWebsiteClient(timeout=timeout)

    @staticmethod
    def _source_url(mod: IndexMod) -> str | None:
        raw = mod.raw or {}
        links = raw.get("links") if isinstance(raw.get("links"), dict) else {}
        candidate = links.get("source") or raw.get("repository") or raw.get("source")
        if isinstance(candidate, dict):
            candidate = candidate.get("url")
        if not isinstance(candidate, str) or not candidate.startswith(("https://", "http://")):
            return None
        return normalize_repository_url(candidate) or candidate.rstrip("/")

    def resolve(self, spec: DependencySpec) -> ResolvedDependency:
        mod = self.index.get_mod(spec.id)
        index_source_url = self._source_url(mod)
        source_url = index_source_url or self.website.get_source_url(spec.id)
        root = self.cache_dir / spec.id
        root.mkdir(parents=True, exist_ok=True)
        (root / "index-metadata.json").write_text(
            json.dumps(mod.raw or {}, indent=2), encoding="utf-8")
        version_file = root / "resolved-version.txt"
        source_url_file = root / "resolved-source-url.txt"
        previous_version = version_file.read_text(encoding="utf-8").strip() if version_file.exists() else None
        previous_source_url = source_url_file.read_text(encoding="utf-8").strip() if source_url_file.exists() else None
        source_dir = root / "source"
        cache_invalidated = (
            previous_version != (mod.version or "")
            or previous_source_url != (source_url or "")
        )
        if cache_invalidated:
            if source_dir.exists():
                shutil.rmtree(source_dir)
            (root / "api-symbols.json").unlink(missing_ok=True)
        version_file.write_text(mod.version or "", encoding="utf-8")
        source_path = None
        warning = None
        if source_url:
            source_path, warning = self._checkout_source(source_url, source_dir, mod.version)
        if source_path is None and index_source_url:
            website_source_url = self.website.get_source_url(spec.id)
            if website_source_url and website_source_url != source_url:
                source_url = website_source_url
                source_path, warning = self._checkout_source(source_url, source_dir, mod.version)
        source_url_file.write_text(source_url or "", encoding="utf-8")
        if not source_url:
            warning = "Neither the Geode Index metadata nor the Geode website listing exposed a public source repository."
        headers = list(mod.api_headers)
        if source_path and not headers:
            source_manifest = source_path / "mod.json"
            if source_manifest.is_file():
                try:
                    source_metadata = json.loads(source_manifest.read_text(encoding="utf-8-sig"))
                    api_metadata = source_metadata.get("api", {}) if isinstance(source_metadata, dict) else {}
                    raw_headers = api_metadata.get("headers", api_metadata.get("include", [])) if isinstance(api_metadata, dict) else []
                    if isinstance(raw_headers, str):
                        raw_headers = [raw_headers]
                    if isinstance(raw_headers, list):
                        headers = [item for item in raw_headers if isinstance(item, str)]
                except (OSError, json.JSONDecodeError):
                    pass
        discovered = []
        if source_path:
            for pattern in headers:
                normalized = pattern.replace(chr(92), "/").lstrip("./")
                for candidate in source_path.rglob("*"):
                    if not candidate.is_file() or candidate.suffix.lower() not in {".h", ".hpp", ".hh", ".hxx"}:
                        continue
                    try:
                        candidate.resolve().relative_to(source_path.resolve())
                    except ValueError:
                        continue
                    relative = candidate.relative_to(source_path).as_posix()
                    if fnmatch.fnmatchcase(relative, normalized):
                        discovered.append(relative)
            discovered = sorted(set(discovered))
            if headers and not discovered:
                warning = "Source was retrieved, but no files matched the advertised API header patterns."
        elif headers:
            warning = (warning or "") + " Public API header patterns are known, but source could not be inspected."
        symbols: list[dict[str, Any]] = []
        symbols_cache = root / "api-symbols.json"
        if symbols_cache.is_file() and not cache_invalidated:
            try:
                cached_symbols = json.loads(symbols_cache.read_text(encoding="utf-8"))
                if isinstance(cached_symbols, list):
                    symbols = cached_symbols
            except (OSError, json.JSONDecodeError):
                symbols = []
        clang = shutil.which("clang++") or shutil.which("clang")
        if source_path and discovered and clang and not symbols:
            extra_args = ["-I", str(source_path)]
            sdk_value = os.environ.get("GEODE_SDK")
            if not sdk_value and Path("C:/GeodeSDK").is_dir():
                sdk_value = "C:/GeodeSDK"
            sdk = Path(sdk_value) if sdk_value else None
            if sdk:
                for include_dir in (sdk / "loader" / "include", sdk / "bindings" / "bindings"):
                    if include_dir.is_dir():
                        extra_args.extend(["-I", str(include_dir)])
            scanner = ClangASTScanner(clang=clang, extra_args=extra_args)
            scan_errors = []
            for header in discovered:
                try:
                    declarations = scanner.scan_header(source_path / header)
                    symbols.extend({
                        "name": item.name, "kind": item.kind,
                        "qualified_name": item.qualified_name, "header": header,
                        "signature": item.signature, "return_type": item.return_type,
                        "parameters": list(item.parameters), "parameter_names": list(item.parameter_names),
                        "access": item.access, "is_static": item.is_static,
                        "is_virtual": item.is_virtual, "is_const": item.is_const,
                        "line": item.line,
                    } for item in declarations)
                except (OSError, RuntimeError) as error:
                    scan_errors.append(f"{header}: {error}")
            symbols = list({(item["kind"], item["qualified_name"], item["header"]): item
                            for item in symbols}.values())
            (root / "api-symbols.json").write_text(json.dumps(symbols, indent=2), encoding="utf-8")
            if scan_errors and not symbols:
                warning = (warning + " " if warning else "") + "Clang could not parse the advertised headers."
        return ResolvedDependency(mod.id, mod.version, spec.required,
            f"https://geode-sdk.org/mods/{mod.id}", source_url,
            str(source_path) if source_path else None, headers, discovered, warning, symbols)

    @staticmethod
    def _checkout_source(url: str, destination: Path, version: str | None = None):
        if destination.is_dir() and any(destination.iterdir()):
            return destination, None
        if destination.exists():
            import shutil
            shutil.rmtree(destination)
        destination.parent.mkdir(parents=True, exist_ok=True)
        refs = [version, "v" + version.lstrip("v")] if version else []
        refs = list(dict.fromkeys(ref for ref in refs if ref))
        attempts = [(["--branch", ref], ref) for ref in refs] + [([], None)]
        try:
            for branch_args, _ in attempts:
                result = subprocess.run(["git", "clone", "--depth", "1", "--filter=blob:none",
                    *branch_args, url, str(destination)], text=True, capture_output=True,
                    timeout=180, check=False)
                if result.returncode == 0:
                    return destination, None
                if destination.exists():
                    import shutil
                    shutil.rmtree(destination)
        except (OSError, subprocess.TimeoutExpired) as error:
            return None, f"Could not retrieve source repository: {error}"
        return None, "Source checkout failed: " + (result.stderr.strip()[-600:] or "git clone failed")

    def resolve_all(self, specs: list[DependencySpec]) -> list[ResolvedDependency]:
        results = []
        for spec in specs:
            try:
                results.append(self.resolve(spec))
            except Exception as error:
                results.append(ResolvedDependency(spec.id, None, spec.required,
                    f"https://geode-sdk.org/mods/{spec.id}", None, None, [], [], str(error), []))
        return results
