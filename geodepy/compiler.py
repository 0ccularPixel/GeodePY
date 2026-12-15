"""AST compiler for GeodePy declarations and native C++ escape blocks."""
from __future__ import annotations
import ast
import json
from pathlib import Path
from typing import Any
from geodepy.diagnostics import GeodePyError
from geodepy.builtins.dependencies import find_dependency
from geodepy.builtins.node_ids_catalog import render_cpp_header

METADATA_FIELDS = {"name", "id", "desc", "description", "version", "developer", "developers", "geode", "gd", "repository", "issues", "incompatibilities", "tags", "settings", "resources", "early_load", "api", "links"}


def _literal(node: ast.expr, filename: str, line: int):
    if isinstance(node, ast.Constant) and isinstance(node.value, (str, int, float, bool, type(None))):
        return node.value
    if isinstance(node, (ast.List, ast.Tuple)):
        return [_literal(item, filename, line) for item in node.elts]
    if isinstance(node, ast.Dict):
        result = {}
        for key, value in zip(node.keys, node.values):
            if key is None:
                raise GeodePyError("Dictionary unpacking is not supported.", filename=filename, line=line, code="GPY1002")
            result[_literal(key, filename, line)] = _literal(value, filename, line)
        return result
    raise GeodePyError("Expected a literal string, number, list, tuple, or dictionary.", filename=filename, line=line, code="GPY1002")


def _dependency_node(node: ast.expr, filename: str, line: int, required: bool) -> dict[str, Any]:
    version = "any"
    is_spec = isinstance(node, ast.Call) and (
        (isinstance(node.func, ast.Name) and node.func.id == "DependencySpec") or
        (isinstance(node.func, ast.Attribute) and node.func.attr == "DependencySpec" and
         isinstance(node.func.value, ast.Name) and node.func.value.id == "geodepy")
    )
    if is_spec:
        positional = [_literal(arg, filename, line) for arg in node.args]
        values = {kw.arg: _literal(kw.value, filename, line) for kw in node.keywords if kw.arg}
        dep_id = values.get("id", positional[0] if positional else None)
        version = values.get("version", positional[1] if len(positional) > 1 else "any")
        required = required and values.get("required", positional[2] if len(positional) > 2 else True)
    else:
        dep_id = _literal(node, filename, line)
    if not isinstance(dep_id, str) or not dep_id.strip():
        raise GeodePyError("Dependency IDs must be non-empty strings.", filename=filename, line=line, code="GPY1005")
    if not isinstance(version, str) or not version.strip():
        raise GeodePyError("Dependency version constraints must be non-empty strings.", filename=filename, line=line, code="GPY1005")
    if not isinstance(required, bool):
        raise GeodePyError("Dependency required flag must be a boolean.", filename=filename, line=line, code="GPY1005")
    builtin = find_dependency(dep_id)
    return {"id": builtin["id"] if builtin else dep_id,
            "version": (version if version != "any" else builtin.get("version", "any")) if builtin else version,
            "required": required}


def _call_is(node: ast.Call, name: str) -> bool:
    return isinstance(node.func, ast.Attribute) and node.func.attr == name and isinstance(node.func.value, ast.Name) and node.func.value.id == "geodepy"


def _extract_configuration(tree: ast.Module, filename: str):
    metadata: dict[str, Any] = {}
    dependencies: list[dict[str, Any]] = []
    includes: list[str] = []
    global_cpp: list[tuple[str, int]] = []
    legacy_mod = None
    for node in tree.body:
        if isinstance(node, ast.Assign):
            for target in node.targets:
                if (isinstance(target, ast.Attribute) and isinstance(target.value, ast.Name)
                        and target.value.id == "geodepy" and target.attr in METADATA_FIELDS):
                    value = _literal(node.value, filename, node.lineno)
                    metadata[{"desc": "description", "early_load": "early-load"}.get(target.attr, target.attr)] = value
                elif isinstance(target, ast.Name) and target.id == "mod":
                    legacy_mod = node.value
                elif isinstance(target, ast.Name) and target.id == "deps":
                    call = node.value
                    is_deps = isinstance(call, ast.Call) and (
                        (isinstance(call.func, ast.Name) and call.func.id == "Deps") or _call_is(call, "Deps")
                    )
                    if is_deps:
                        for keyword in call.keywords:
                            if keyword.arg not in {"loaddep", "optional"}:
                                continue
                            required = keyword.arg == "loaddep"
                            values = keyword.value.elts if isinstance(keyword.value, (ast.List, ast.Tuple)) else [keyword.value]
                            for value in values:
                                dependency = _dependency_node(value, filename, node.lineno, required)
                                dependencies.append(dependency)
                                builtin = find_dependency(dependency["id"])
                                if dependency["required"] and builtin and builtin.get("header"):
                                    includes.append(builtin["header"])
        elif isinstance(node, ast.Expr) and isinstance(node.value, ast.Call):
            call = node.value
            if _call_is(call, "use"):
                if not call.args or len(call.args) > 2 or any(kw.arg != "headers" for kw in call.keywords):
                    raise GeodePyError("geodepy.use expects a dependency ID and optional headers=[...].", filename=filename, line=node.lineno, code="GPY1006")
                dep = _dependency_node(call.args[0], filename, node.lineno, True)
                dependencies.append(dep)
                raw_id = _literal(call.args[0], filename, node.lineno)
                builtin = find_dependency(raw_id)
                if builtin and builtin.get("header"):
                    includes.append(builtin["header"])
                header_node = call.args[1] if len(call.args) == 2 else next((kw.value for kw in call.keywords if kw.arg == "headers"), None)
                if header_node is not None:
                    header_values = _literal(header_node, filename, node.lineno)
                    if isinstance(header_values, str):
                        header_values = [header_values]
                    if not isinstance(header_values, list):
                        raise GeodePyError("headers must be a string or list of strings.", filename=filename, line=node.lineno, code="GPY1006")
                    for header in header_values:
                        if not isinstance(header, str) or not header or any(ch in header for ch in '<>\\\"\\r\\n'):
                            raise GeodePyError("Header paths must be safe literal paths.", filename=filename, line=node.lineno, code="GPY1006")
                        includes.append(header)
            elif _call_is(call, "include"):
                if len(call.args) != 1 or call.keywords:
                    raise GeodePyError("geodepy.include expects one header path.", filename=filename, line=node.lineno, code="GPY1006")
                header = _literal(call.args[0], filename, node.lineno)
                if not isinstance(header, str) or not header or any(ch in header for ch in '<>\\"\r\n'):
                    raise GeodePyError("Header path must be a safe literal path without quotes or angle brackets.", filename=filename, line=node.lineno, code="GPY1006")
                includes.append(header)
            elif _call_is(call, "cpp"):
                if len(call.args) != 1 or call.keywords:
                    raise GeodePyError("Top-level geodepy.cpp expects one literal C++ string.", filename=filename, line=node.lineno, code="GPY1008")
                native = _literal(call.args[0], filename, node.lineno)
                if not isinstance(native, str):
                    raise GeodePyError("geodepy.cpp expects a literal string.", filename=filename, line=node.lineno, code="GPY1008")
                global_cpp.append((native, node.lineno))
    if legacy_mod is not None and isinstance(legacy_mod, ast.Call):
        if isinstance(legacy_mod.func, ast.Name) and legacy_mod.func.id == "Mod":
            legacy_values = {kw.arg: _literal(kw.value, filename, legacy_mod.lineno)
                             for kw in legacy_mod.keywords if kw.arg}
            metadata.setdefault("id", legacy_values.get("id"))
            metadata.setdefault("name", legacy_values.get("name"))
            metadata.setdefault("version", legacy_values.get("version", "1.0.0"))
    if not isinstance(metadata.get("id"), str) or not isinstance(metadata.get("name"), str):
        raise GeodePyError("Set geodepy.id and geodepy.name to literal strings.", filename=filename, code="GPY1001")
    unique = {}
    for dep in dependencies:
        previous = unique.get(dep["id"])
        if previous and previous["version"] != dep["version"]:
            raise GeodePyError(f"Conflicting versions declared for dependency {dep['id']}.", filename=filename, code="GPY1007")
        if previous:
            previous["required"] = previous["required"] or dep["required"]
        else:
            unique[dep["id"]] = dep
    return metadata, list(unique.values()), list(dict.fromkeys(includes)), global_cpp


def compile_source(source: str, filename: str = "main.py") -> dict[str, Any]:
    try:
        tree = ast.parse(source, filename=filename)
    except SyntaxError as error:
        raise GeodePyError(error.msg, filename=filename, line=error.lineno, code="GPY0001") from error
    metadata, dependencies, includes, global_cpp = _extract_configuration(tree, filename)
    handlers = [n for n in tree.body if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))
                and any(isinstance(d, ast.Attribute) and d.attr == "on_load" for d in n.decorator_list)]
    if len(handlers) != 1:
        raise GeodePyError("The current compiler requires exactly one @geodepy.on_load handler.", filename=filename, code="GPY1003")
    generated = ["// Generated by GeodePy. Do not edit directly.", f"// Source: {filename}",
                 "#include <Geode/Geode.hpp>", '#include "geodepy_node_ids.hpp"']
    generated.extend(f"#include <{header}>" for header in includes)
    generated.extend(["using namespace geode::prelude;", ""])
    source_map = []
    for native, python_line in global_cpp:
        for cpp_source_line in native.splitlines() or [""]:
            cpp_line = len(generated) + 1
            generated.append(cpp_source_line)
            source_map.append({"cpp_line": cpp_line, "python_file": filename, "python_line": python_line})
    generated.extend(["", "$on_mod(Loaded) {"])
    for statement in handlers[0].body:
        if isinstance(statement, ast.Pass):
            continue
        valid_expr = isinstance(statement, ast.Expr) and isinstance(statement.value, ast.Call)
        if not valid_expr:
            raise GeodePyError("Unsupported load-handler statement. Use geodepy.log, geodepy.cpp, or pass.", filename=filename, line=statement.lineno, code="GPY1004")
        call = statement.value
        if _call_is(call, "cpp"):
            if len(call.args) != 1 or call.keywords:
                raise GeodePyError("geodepy.cpp expects one literal C++ string.", filename=filename, line=statement.lineno, code="GPY1008")
            native = _literal(call.args[0], filename, statement.lineno)
            if not isinstance(native, str):
                raise GeodePyError("geodepy.cpp expects a literal string.", filename=filename, line=statement.lineno, code="GPY1008")
            for cpp_source_line in native.splitlines() or [""]:
                cpp_line = len(generated) + 1
                generated.append("    " + cpp_source_line)
                source_map.append({"cpp_line": cpp_line, "python_file": filename, "python_line": statement.lineno})
            continue
        fn = call.func
        is_log = ((isinstance(fn, ast.Name) and fn.id == "log") or _call_is(call, "log"))
        if not is_log or len(call.args) != 1 or call.keywords:
            raise GeodePyError("Unsupported load-handler call. Use geodepy.log or geodepy.cpp.", filename=filename, line=statement.lineno, code="GPY1004")
        message = _literal(call.args[0], filename, statement.lineno)
        if not isinstance(message, str):
            raise GeodePyError("log() requires a literal string.", filename=filename, line=statement.lineno, code="GPY1002")
        cpp_line = len(generated) + 1
        generated.append(f"    log::info({json.dumps(message, ensure_ascii=True)});")
        source_map.append({"cpp_line": cpp_line, "python_file": filename, "python_line": statement.lineno})
    generated.extend(["}", ""])
    return {"metadata": metadata, "dependencies": dependencies, "includes": includes,
            "cpp": "\n".join(generated), "source_map": source_map}


def compile_project(project_path: str | Path, python_file: str = "main.py") -> Path:
    project = Path(project_path).resolve()
    if not project.is_dir():
        raise GeodePyError(f"Project directory does not exist: {project}")
    for required in ("mod.json", "CMakeLists.txt"):
        if not (project / required).is_file():
            raise GeodePyError(f"Missing {required}. Start with a project created by the Geode CLI.", filename=str(project), code="GPY2001")
    source_path = (project / python_file).resolve()
    if not source_path.is_file() or project not in source_path.parents:
        raise GeodePyError(f"Python source file not found inside project: {python_file}", filename=str(project), code="GPY2002")
    result = compile_source(source_path.read_text(encoding="utf-8-sig"), filename=source_path.name)
    manifest_path = project / "mod.json"
    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8-sig"))
    except (OSError, json.JSONDecodeError) as error:
        raise GeodePyError(f"Could not read mod.json: {error}", filename=str(manifest_path), code="GPY2003") from error
    if not isinstance(manifest, dict):
        raise GeodePyError("mod.json root must be an object.", filename=str(manifest_path), code="GPY2003")
    for key, value in result["metadata"].items():
        if value is not None:
            manifest[key] = value
    dep_map = manifest.setdefault("dependencies", {})
    if not isinstance(dep_map, dict):
        raise GeodePyError("mod.json dependencies must be an object.", filename=str(manifest_path), code="GPY2004")
    for dep in result["dependencies"]:
        dep_map[dep["id"]] = dep["version"] if dep["required"] else {"version": dep["version"], "required": False}
    manifest_path.write_text(json.dumps(manifest, indent=4) + "\n", encoding="utf-8")
    output_dir = project / "src"
    output_dir.mkdir(exist_ok=True)
    cpp_path = output_dir / "main.cpp"
    cpp_path.write_text(result["cpp"], encoding="utf-8")
    (output_dir / "geodepy_node_ids.hpp").write_text(render_cpp_header(), encoding="utf-8")
    (project / ".geodepy-map.json").write_text(json.dumps(result["source_map"], indent=2), encoding="utf-8")
    return cpp_path
