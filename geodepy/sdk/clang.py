"""Optional Clang AST inspection for individual Geode SDK headers."""
from __future__ import annotations

import json
import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True, slots=True)
class ClangDeclaration:
    name: str
    kind: str
    qualified_name: str
    header: str


class ClangASTScanner:
    """Use clang's real C++ parser for one header at a time.

    This requires a compatible clang executable and any extra include/define
    flags needed by the selected SDK. It does not silently pretend that a
    header parsed successfully when the compiler rejected it.
    """

    def __init__(self, clang: str | None = None, extra_args: list[str] | None = None):
        self.clang = clang or shutil.which("clang++") or shutil.which("clang")
        self.extra_args = list(extra_args or [])

    def scan_header(self, header: str | Path) -> list[ClangDeclaration]:
        if not self.clang:
            raise FileNotFoundError("clang++/clang was not found on PATH.")
        path = Path(header).expanduser().resolve()
        if not path.is_file():
            raise FileNotFoundError(path)
        command = [self.clang, "-std=c++20", "-fsyntax-only", "-Xclang",
                   "-ast-dump=json", *self.extra_args, str(path)]
        process = subprocess.run(command, capture_output=True, text=True, check=False)
        if process.returncode:
            detail = process.stderr.strip() or "Clang could not parse the header."
            raise RuntimeError(detail)
        try:
            tree = json.loads(process.stdout)
        except json.JSONDecodeError as error:
            raise RuntimeError("Clang did not return a valid JSON AST.") from error

        declarations: list[ClangDeclaration] = []

        def visit(node: dict, namespaces: list[str]) -> None:
            kind = node.get("kind")
            name = node.get("name")
            scope = namespaces
            if kind == "NamespaceDecl" and name:
                scope = [*namespaces, name]
            elif kind in {"CXXRecordDecl", "RecordDecl", "EnumDecl", "FunctionDecl"} and name:
                declarations.append(ClangDeclaration(
                    name=name,
                    kind=kind,
                    qualified_name="::".join([*namespaces, name]),
                    header=str(path),
                ))
            for child in node.get("inner", []):
                if isinstance(child, dict):
                    visit(child, scope)

        visit(tree, [])
        unique = {(item.kind, item.qualified_name): item for item in declarations}
        return sorted(unique.values(), key=lambda item: (item.qualified_name, item.kind))
