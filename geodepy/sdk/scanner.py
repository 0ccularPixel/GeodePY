"""Best-effort local Geode SDK header scanner.

The scanner indexes declarations for discovery/autocomplete. It does not
pretend regex extraction is a complete C++ parser; exact signatures and
inheritance should be confirmed with Clang tooling when available.
"""

from __future__ import annotations

import json
import re
from dataclasses import asdict, dataclass
from pathlib import Path


@dataclass(frozen=True, slots=True)
class Symbol:
    name: str
    kind: str
    header: str
    line: int
    namespace: str | None = None


@dataclass(slots=True)
class SDKScanResult:
    sdk_path: str
    headers_scanned: int
    symbols: list[Symbol]

    def to_json(self, path: str | Path) -> Path:
        output = Path(path)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(
            json.dumps(
                {
                    "sdk_path": self.sdk_path,
                    "headers_scanned": self.headers_scanned,
                    "symbols": [asdict(symbol) for symbol in self.symbols],
                },
                indent=2,
            ),
            encoding="utf-8",
        )
        return output


class SDKScanner:
    """Index common C++ declarations from a Geode SDK checkout."""

    DECLARATION = re.compile(
        r"^\s*(?:class|struct|enum\s+class|enum)\s+([A-Za-z_]\w*)",
        re.MULTILINE,
    )

    def __init__(self, sdk_path: str | Path):
        self.sdk_path = Path(sdk_path).expanduser().resolve()

    def scan(self) -> SDKScanResult:
        if not self.sdk_path.is_dir():
            raise FileNotFoundError(f"Geode SDK directory not found: {self.sdk_path}")

        roots = [
            self.sdk_path / "loader" / "include",
            self.sdk_path / "bindings" / "bindings",
            self.sdk_path / "include",
        ]
        roots = [root for root in roots if root.is_dir()]
        if not roots:
            raise FileNotFoundError(
                f"No recognised SDK header directories found under {self.sdk_path}"
            )

        symbols: list[Symbol] = []
        seen: set[tuple[str, str]] = set()
        header_count = 0

        for root in roots:
            for header in root.rglob("*"):
                if header.suffix not in {".h", ".hpp", ".hh", ".hxx"}:
                    continue
                header_count += 1
                try:
                    content = header.read_text(encoding="utf-8", errors="replace")
                except OSError:
                    continue

                for match in self.DECLARATION.finditer(content):
                    name = match.group(1)
                    line = content.count("\n", 0, match.start()) + 1
                    prefix = match.group(0).strip()
                    kind = "enum" if prefix.startswith("enum") else (
                        "struct" if prefix.startswith("struct") else "class"
                    )
                    key = (name, str(header))
                    if key in seen:
                        continue
                    seen.add(key)
                    symbols.append(
                        Symbol(
                            name=name,
                            kind=kind,
                            header=str(header.relative_to(self.sdk_path)),
                            line=line,
                        )
                    )

        symbols.sort(key=lambda item: (item.name.casefold(), item.header))
        return SDKScanResult(str(self.sdk_path), header_count, symbols)
