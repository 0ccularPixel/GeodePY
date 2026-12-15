"""AST compiler prototype for GeodePy native mod declarations."""
from __future__ import annotations
import ast
import json
from pathlib import Path
from typing import Any
from geodepy.diagnostics import GeodePyError
from geodepy.builtins.dependencies import find_dependency

METADATA_FIELDS = {"name", "id", "desc", "description", "version", "developer", "developers", "geode", "gd", "repository", "issues", "tags", "settings", "resources", "early_load", "api", "links"}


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
    version = "*"
    is_spec = isinstance(node, ast.Call) and (
        (isinstance(node.func, ast.Name) and node.func.id == "DependencySpec") or
        (isinstance(node.func, ast.Attribute) and node.func.attr == "DependencySpec" and
         isinstance(node.func.value, ast.Name) and node.func.value.id == "geodepy")
    )
    if is_spec:
        positional = [_literal(arg, filename, line) for arg in node.args]
        values = {kw.arg: _literal(kw.value, filename, line) for kw in node.keywords if kw.arg}
        dep_id = values.get("id", positional[0] if positional else None)
        version = values.get("version", positional[1] if len(positional) > 1 else "*")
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
            "version": builtin.get("version", version) if builtin else version,
            "required": required}


def _extract_configuration(tree: ast.Module, filename: str):
    metadata: dict[str, Any] = {}
    dependencies: list[dict[str, Any]] = []
    legacy_mod = None
    for node in tree.body:
        if not isinstance(node, ast.Assign):
            continue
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
                    (isinstance(call.func, ast.Name) and call.func.id == "Deps") or
                    (isinstance(call.func, ast.Attribute) and call.func.attr == "Deps"
                     and isinstance(call.func.value, ast.Name) and call.func.value.id == "geodepy")
                )
                if is_deps:
                    for keyword in call.keywords:
                        if keyword.arg not in {"loaddep", "optional"}:
                            continue
                        required = keyword.arg == "loaddep"
                        values = keyword.value.elts if isinstance(keyword.value, (ast.List, ast.Tuple)) else [keyword.value]
                        for value in values:
                            dependencies.append(_dependency_node(value, filename, node.lineno, required))
    if legacy_mod is not None and isinstance(legacy_mod, ast.Call):
        if isinstance(legacy_mod.func, ast.Name) and legacy_mod.func.id == "Mod":
            legacy_values = {kw.arg: _literal(kw.value, filename, legacy_mod.lineno)
                             for kw in legacy_mod.keywords if kw.arg}
            metadata.setdefault("id", legacy_values.get("id"))
            metadata.setdefault("name", legacy_values.get("name"))
            metadata.setdefault("version", legacy_values.get("version", "1.0.0"))
    if not isinstance(metadata.get("id"), str) or not isinstance(metadata.get("name"), str):
        raise GeodePyError("Set geodepy.id and geodepy.name to literal strings.", filename=filename, code="GPY1001")
    return metadata, dependencies


def compile_source(source: str, filename: str = "main.py") -> dict[str, Any]:
    try:
        tree = ast.parse(source, filename=filename)
    except SyntaxError as error:
        raise GeodePyError(error.msg, filename=filename, line=error.lineno, code="GPY0001") from error
    metadata, dependencies = _extract_configuration(tree, filename)
    handlers = [n for n in tree.body if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))
                and any(isinstance(d, ast.Attribute) and d.attr == "on_load" for d in n.decorator_list)]
    if len(handlers) != 1:
        raise GeodePyError("The current compiler requires exactly one @geodepy.on_load handler.", filename=filename, code="GPY1003")
    generated = ["// Generated by GeodePy. Do not edit directly.", f"// Source: {filename}",
                 "#include <Geode/Geode.hpp>", "using namespace geode::prelude;", "", "$on_mod(Loaded) {"]
    source_map = []
    for statement in handlers[0].body:
        if isinstance(statement, ast.Pass):
            continue
        valid_call = isinstance(statement, ast.Expr) and isinstance(statement.value, ast.Call)
        if valid_call:
            fn = statement.value.func
            valid_call = ((isinstance(fn, ast.Name) and fn.id == "log") or
                          (isinstance(fn, ast.Attribute) and fn.attr == "log" and
                           isinstance(fn.value, ast.Name) and fn.value.id == "geodepy")) and len(statement.value.args) == 1 and not statement.value.keywords
        if not valid_call:
            raise GeodePyError("Unsupported load-handler statement. Currently use geodepy.log with a literal string or pass.", filename=filename, line=statement.lineno, code="GPY1004")
        message = _literal(statement.value.args[0], filename, statement.lineno)
        if not isinstance(message, str):
            raise GeodePyError("log() requires a literal string.", filename=filename, line=statement.lineno, code="GPY1002")
        cpp_line = len(generated) + 1
        generated.append(f"    log::info({json.dumps(message, ensure_ascii=True)});")
        source_map.append({"cpp_line": cpp_line, "python_file": filename, "python_line": statement.lineno})
    generated.extend(["}", ""])
    return {"metadata": metadata, "dependencies": dependencies,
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
    (project / ".geodepy-map.json").write_text(json.dumps(result["source_map"], indent=2), encoding="utf-8")
    return cpp_path
