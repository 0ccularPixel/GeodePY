"""Optional Clang AST inspection for public Geode and dependency headers."""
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
    signature: str | None = None
    access: str | None = None
    parameters: tuple[str, ...] = ()
    parameter_names: tuple[str, ...] = ()
    return_type: str | None = None
    is_static: bool = False
    is_virtual: bool = False
    is_const: bool = False
    line: int | None = None


class ClangASTScanner:
    """Use Clang's real C++ parser for one header at a time.

    The scanner records namespaces, classes, enums, free functions, public
    methods, constructors, fields, aliases and enum values. It is a discovery
    index, not a complete C++ semantic model or Python binding generator.
    """

    _RECORD_KINDS = {"CXXRecordDecl", "RecordDecl"}
    _FUNCTION_KINDS = {
        "FunctionDecl", "CXXMethodDecl", "CXXConstructorDecl",
        "CXXDestructorDecl", "CXXConversionDecl",
    }
    _TYPE_KINDS = {"EnumDecl", "TypeAliasDecl", "TypedefDecl", "FieldDecl", "VarDecl"}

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

        def add(node: dict, scopes: list[str], access: str | None) -> None:
            name = node.get("name")
            kind = node.get("kind")
            if not name or node.get("isImplicit"):
                return
            qualified = "::".join([*scopes, name])
            type_info = node.get("type") if isinstance(node.get("type"), dict) else {}
            signature = type_info.get("qualType")
            parameter_nodes = [
                child for child in node.get("inner", [])
                if isinstance(child, dict) and child.get("kind") == "ParmVarDecl"
            ]
            parameters = tuple(child.get("type", {}).get("qualType", "") for child in parameter_nodes)
            parameter_names = tuple(child.get("name", "") for child in parameter_nodes)
            return_type = signature.split("(", 1)[0].strip() if signature and "(" in signature else None
            location = node.get("loc") or node.get("range", {}).get("begin") or {}
            # Clang's JSON AST includes declarations from transitive headers.
            # Keep only declarations physically originating in the header being scanned.
            if location.get("includedFrom"):
                return
            source_file = location.get("file")
            if source_file and Path(source_file).expanduser().resolve() != path:
                return
            line = location.get("line")
            declarations.append(ClangDeclaration(
                name=name,
                kind=kind or "Unknown",
                qualified_name=qualified,
                header=str(path),
                signature=signature,
                access=access,
                parameters=parameters,
                parameter_names=parameter_names,
                return_type=return_type,
                is_static=node.get("storageClass") == "static",
                is_virtual=bool(node.get("virtual")),
                is_const=bool(signature and signature.rstrip().endswith(" const")),
                line=line if isinstance(line, int) else None,
            ))

        def visit(node: dict, scopes: list[str], access: str | None = None) -> None:
            kind = node.get("kind")
            name = node.get("name")
            if node.get("isImplicit"):
                return
            if kind == "NamespaceDecl":
                next_scopes = [*scopes, name] if name else scopes
                for child in node.get("inner", []):
                    if isinstance(child, dict):
                        visit(child, next_scopes, access)
                return
            if kind in self._RECORD_KINDS:
                if name and (kind != "ClassTemplateDecl" or node.get("completeDefinition", True)):
                    add(node, scopes, access)
                if not name:
                    return
                member_access = "public" if node.get("tagUsed") == "struct" or kind == "ClassTemplateDecl" else "private"
                nested_scopes = [*scopes, name]
                for child in node.get("inner", []):
                    if not isinstance(child, dict):
                        continue
                    if child.get("kind") == "AccessSpecDecl":
                        member_access = child.get("access", member_access)
                        continue
                    visit(child, nested_scopes, member_access)
                return
            if kind == "EnumDecl":
                add(node, scopes, access)
                enum_scopes = [*scopes, name] if name else scopes
                for child in node.get("inner", []):
                    if isinstance(child, dict):
                        visit(child, enum_scopes, access)
                return
            if kind == "EnumConstantDecl":
                add(node, scopes, access)
                return
            if kind in self._FUNCTION_KINDS:
                if access in {None, "public"}:
                    add(node, scopes, access)
                return
            if kind in self._TYPE_KINDS:
                if access in {None, "public"}:
                    add(node, scopes, access)
                return
            for child in node.get("inner", []):
                if isinstance(child, dict):
                    visit(child, scopes, access)

        visit(tree, [])
        unique = {}
        for item in declarations:
            key = (item.kind, item.qualified_name, item.signature)
            unique[key] = item
        return sorted(unique.values(), key=lambda item: (item.qualified_name, item.kind))

