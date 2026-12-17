"""SDK-to-GeodePy wrapper coverage reporting.

This report compares public Geode/Cocos declarations discovered by Clang
against method names explicitly handled by the Python-to-C++ transpiler.
Name matches are a useful first-pass inventory, not proof that overloads,
ownership rules, or argument semantics are fully wrapped.
"""
from __future__ import annotations

import json
import re
from dataclasses import asdict, dataclass
from pathlib import Path

from .clang import ClangASTScanner


@dataclass(frozen=True, slots=True)
class CoverageMethod:
    qualified_name: str
    signature: str
    header: str
    line: int | None
    status: str


@dataclass(slots=True)
class SDKCoverageReport:
    sdk_path: str
    headers_considered: int
    headers_parsed: int
    headers_failed: list[dict[str, str]]
    methods_total: int
    methods_matched: int
    methods_missing: int
    methods: list[CoverageMethod]

    def to_json(self, path: str | Path) -> Path:
        output = Path(path)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(json.dumps({
            "sdk_path": self.sdk_path,
            "headers_considered": self.headers_considered,
            "headers_parsed": self.headers_parsed,
            "headers_failed": self.headers_failed,
            "methods_total": self.methods_total,
            "methods_matched": self.methods_matched,
            "methods_missing": self.methods_missing,
            "methods": [asdict(item) for item in self.methods],
        }, indent=2), encoding="utf-8")
        return output

    def to_markdown(self, path: str | Path) -> Path:
        output = Path(path)
        output.parent.mkdir(parents=True, exist_ok=True)
        lines = [
            "# Geode SDK wrapper coverage",
            "",
            f"- SDK: `{self.sdk_path}`",
            f"- Headers parsed: {self.headers_parsed}/{self.headers_considered}",
            f"- Public methods indexed: {self.methods_total}",
            f"- Method names matched to wrappers: {self.methods_matched}",
            f"- Method names without a matching wrapper: {self.methods_missing}",
            "",
            "> Name matching is a discovery heuristic. A matching name does not prove overload, ownership, callback, or argument semantics are completely supported.",
            "",
            "## Unmatched methods",
            "",
            "| Class / namespace | Method signature | Header |",
            "|---|---|---|",
        ]
        for item in self.methods:
            if item.status == "missing":
                owner, _, method = item.qualified_name.rpartition("::")
                lines.append(f"| `{owner}` | `{method}{item.signature or ''}` | `{item.header}` |")
        if self.headers_failed:
            lines.extend(["", "## Headers Clang could not parse", ""])
            lines.extend(f"- `{item['header']}`: {item['error'].splitlines()[0]}" for item in self.headers_failed)
        output.write_text("\n".join(lines) + "\n", encoding="utf-8")
        return output


def _snake_case(name: str) -> str:
    name = re.sub(r"([A-Z]+)([A-Z][a-z])", r"\1_\2", name)
    name = re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", name)
    return name.lower()


def _supported_method_names(transpiler_path: Path) -> set[str]:
    source = transpiler_path.read_text(encoding="utf-8")
    supported = set(re.findall(r'\bmethod\s*==\s*"([A-Za-z_]\w*)"', source))
    for block in re.findall(r'\bmethod\s+in\s*\{([^}]+)\}', source, re.DOTALL):
        supported.update(re.findall(r'"([A-Za-z_]\w*)"', block))
    # These wrappers intentionally use Python-friendly names for Cocos methods.
    supported.update({
        "getChildByID": "child_by_id",
        "getChildByIDRecursive": "child_by_id_recursive",
        "getChildrenCount": "get_child_count",
        "getChildByTag": "child_by_tag",
        "getChildByIndex": "child_by_index",
        "getParent": "parent",
        "getString": "get_string",
        "setString": "set_label_text",
        "setDisplayFrame": "set_sprite_frame",
        "toggle": "set_toggled",
    }.keys())
    return {_snake_case(name) for name in supported}


def scan_sdk_coverage(
    sdk_path: str | Path,
    *,
    max_headers: int = 0,
    clang: str | None = None,
    extra_args: list[str] | None = None,
) -> SDKCoverageReport:
    sdk = Path(sdk_path).expanduser().resolve()
    include_root = sdk / "loader" / "include"
    if not include_root.is_dir():
        raise FileNotFoundError(f"Geode SDK include directory not found: {include_root}")
    headers = sorted(
        path for path in include_root.rglob("*")
        if path.suffix.lower() in {".h", ".hpp", ".hh", ".hxx"}
        and "third_party" not in path.parts
        and "fmod" not in path.parts
        and "external" not in path.parts
    )
    if max_headers < 0:
        raise ValueError("max_headers must be zero or a positive integer.")
    if max_headers:
        headers = headers[:max_headers]
    scanner = ClangASTScanner(clang=clang, extra_args=[f"-I{include_root}", * (extra_args or [])])
    if not scanner.clang:
        raise FileNotFoundError("clang++/clang was not found on PATH.")
    declarations = []
    failures = []
    for header in headers:
        try:
            declarations.extend(scanner.scan_header(header))
        except (OSError, RuntimeError) as error:
            failures.append({"header": str(header.relative_to(sdk)), "error": str(error)})
    supported = _supported_method_names(Path(__file__).parents[1] / "transpiler.py")
    methods: dict[tuple[str, str], CoverageMethod] = {}
    for declaration in declarations:
        if declaration.kind != "CXXMethodDecl" or "::" not in declaration.qualified_name:
            continue
        method_name = declaration.name
        normalized = _snake_case(method_name)
        # The GeodePy node API deliberately aliases several Cocos names.
        aliases = {
            "get_child_by_id": "child_by_id",
            "get_child_by_id_recursive": "child_by_id_recursive",
            "get_children_count": "get_child_count",
            "get_child_by_tag": "child_by_tag",
            "get_child_by_index": "child_by_index",
            "get_parent": "parent",
            "get_string": "get_string",
            "set_string": "set_label_text",
            "set_display_frame": "set_sprite_frame",
            "toggle": "set_toggled",
        }
        normalized = aliases.get(normalized, normalized)
        status = "matched" if normalized in supported else "missing"
        item = CoverageMethod(
            qualified_name=declaration.qualified_name,
            signature=declaration.signature or "",
            header=str(Path(declaration.header).resolve()),
            line=declaration.line,
            status=status,
        )
        methods[(item.qualified_name, item.signature)] = item
    ordered = sorted(methods.values(), key=lambda item: (item.qualified_name, item.signature))
    matched = sum(item.status == "matched" for item in ordered)
    return SDKCoverageReport(
        sdk_path=str(sdk),
        headers_considered=len(headers),
        headers_parsed=len(headers) - len(failures),
        headers_failed=failures,
        methods_total=len(ordered),
        methods_matched=matched,
        methods_missing=len(ordered) - matched,
        methods=ordered,
    )
