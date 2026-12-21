from __future__ import annotations
import ast
import json
from pathlib import Path
import re
from typing import Any

from geodepy.diagnostics import GeodePyError
from geodepy.builtins.dependencies import find_dependency
from geodepy.builtins.node_ids_catalog import render_cpp_header
from geodepy.dependencies.resolver import DependencyResolver, ResolvedDependency
from geodepy.dependencies.declarations import DependencySpec
from geodepy.transpiler import compile_function_body
from geodepy.native_servers import NATIVE_SERVERS_CPP

def _write_if_changed(path: Path, content: str) -> bool:
    """Write generated text only when its contents actually changed.

    Preserving timestamps lets Ninja/CMake reuse existing object files on
    subsequent builds instead of recompiling the entire mod every time.
    """
    try:
        if path.is_file() and path.read_text(encoding="utf-8") == content:
            return False
    except (OSError, UnicodeError):
        pass
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8", newline="\n")
    return True


METADATA_FIELDS = {"name", "id", "desc", "description", "version", "developer",
    "developers", "geode", "gd", "repository", "issues", "incompatibilities",
    "tags", "settings", "resources", "early_load", "api", "links", "icon"}


def _literal(node: ast.expr, filename: str, line: int):
    if isinstance(node, ast.Constant) and isinstance(node.value, (str, int, float, bool, type(None))):
        return node.value
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.USub, ast.UAdd)):
        value = _literal(node.operand, filename, line)
        if isinstance(value, (int, float)) and not isinstance(value, bool):
            return -value if isinstance(node.op, ast.USub) else value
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


def _is_geodepy_call(call: ast.Call, name: str) -> bool:
    return (isinstance(call.func, ast.Attribute) and call.func.attr == name
        and isinstance(call.func.value, ast.Name) and call.func.value.id == "geodepy")


def _is_dependency_load(node: ast.expr) -> bool:
    if not isinstance(node, ast.Call) or not isinstance(node.func, ast.Attribute) or node.func.attr != "load":
        return False
    value = node.func.value
    return ((isinstance(value, ast.Attribute) and value.attr == "dependency"
             and isinstance(value.value, ast.Name) and value.value.id == "geodepy")
            or (isinstance(value, ast.Name) and value.id == "dependency"))


def _dependency_node(node: ast.expr, filename: str, line: int, required: bool = True) -> dict[str, Any]:
    version = "any"
    if _is_dependency_load(node):
        call = node
        if not call.args or len(call.args) > 2:
            raise GeodePyError("dependency.load expects a mod ID and optional version.", filename=filename, line=line, code="GPY1005")
        dep_id = _literal(call.args[0], filename, line)
        if len(call.args) == 2:
            version = _literal(call.args[1], filename, line)
        for keyword in call.keywords:
            if keyword.arg == "version":
                version = _literal(keyword.value, filename, line)
            elif keyword.arg == "required":
                required = _literal(keyword.value, filename, line)
            else:
                raise GeodePyError(f"Unknown dependency.load argument: {keyword.arg}", filename=filename, line=line, code="GPY1005")
    elif isinstance(node, ast.Call) and (
        (isinstance(node.func, ast.Name) and node.func.id == "DependencySpec") or
        (isinstance(node.func, ast.Attribute) and node.func.attr == "DependencySpec"
         and isinstance(node.func.value, ast.Name) and node.func.value.id == "geodepy")):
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


def _decorated(function: ast.FunctionDef | ast.AsyncFunctionDef, event: str) -> bool:
    for decorator in function.decorator_list:
        if isinstance(decorator, ast.Attribute) and decorator.attr == event:
            return True
        if isinstance(decorator, ast.Call) and isinstance(decorator.func, ast.Attribute) and decorator.func.attr == event:
            return True
    return False


def _has_hook_decorator(function: ast.FunctionDef) -> bool:
    return any(isinstance(decorator, ast.Call) and _is_geodepy_call(decorator, "hook")
               for decorator in function.decorator_list)

def _event_hook_configuration(function: ast.FunctionDef, filename: str) -> dict[str, Any] | None:
    if _decorated(function, "on_update"):
        if len(function.args.args) != 1 or function.args.args[0].arg != "dt":
            raise GeodePyError("@geodepy.on_update handler must accept exactly one parameter named dt.",
                               filename=filename, line=function.lineno, code="GPY1302")
        return {"class_name": "PlayLayer", "method_name": "postUpdate",
                "call_original": True, "parameters": ["float"],
                "returns": "void", "const_method": False}
    return None


def _hook_configuration(function: ast.FunctionDef, filename: str) -> dict[str, Any]:
    decorator = next(item for item in function.decorator_list
                     if isinstance(item, ast.Call) and _is_geodepy_call(item, "hook"))
    if len(decorator.args) != 2:
        raise GeodePyError("@geodepy.hook expects a class name and method name.",
                           filename=filename, line=decorator.lineno, code="GPY1300")
    class_name, method_name = (_literal(value, filename, decorator.lineno)
                               for value in decorator.args)
    if not all(isinstance(value, str) and re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", value)
               for value in (class_name, method_name)):
        raise GeodePyError("Hook class and method names must be C++ identifiers.",
                           filename=filename, line=decorator.lineno, code="GPY1300")
    options = {}
    for option in decorator.keywords:
        if option.arg not in {"call_original", "parameters", "returns", "const_method"}:
            raise GeodePyError(f"Unknown hook option: {option.arg}",
                               filename=filename, line=decorator.lineno, code="GPY1300")
        options[option.arg] = _literal(option.value, filename, decorator.lineno)
    call_original = options.get("call_original", True)
    if not isinstance(call_original, bool):
        raise GeodePyError("call_original must be a boolean.",
                           filename=filename, line=decorator.lineno, code="GPY1300")
    def valid_cpp_type(value: Any) -> bool:
        return (isinstance(value, str) and bool(value.strip())
                and re.fullmatch(r"[A-Za-z_][A-Za-z0-9_:<> ,*&]*", value.strip()) is not None)
    parameters = options.get("parameters", [])
    if not isinstance(parameters, list) or any(not valid_cpp_type(value) for value in parameters):
        raise GeodePyError("Hook parameters must be a list of safe C++ type names.",
                           filename=filename, line=decorator.lineno, code="GPY1302")
    return_type = options.get("returns", "void")
    if not valid_cpp_type(return_type):
        raise GeodePyError("Hook return type must be a safe C++ type name.",
                           filename=filename, line=decorator.lineno, code="GPY1302")
    if return_type != "void" and not call_original:
        raise GeodePyError("Non-void hooks must call the original method so GeodePy can provide a fallback return value.",
                           filename=filename, line=decorator.lineno, code="GPY1302")
    const_method = options.get("const_method", False)
    if not isinstance(const_method, bool):
        raise GeodePyError("const_method must be a boolean.", filename=filename, line=decorator.lineno, code="GPY1302")
    return {"class_name": class_name, "method_name": method_name,
            "call_original": call_original, "parameters": parameters,
            "returns": return_type, "const_method": const_method}

def _extract_configuration(tree: ast.Module, filename: str):
    metadata: dict[str, Any] = {}
    dependencies: list[dict[str, Any]] = []
    includes: list[str] = []
    global_cpp: list[tuple[str, int]] = []
    legacy_mod = None
    def add_dependency(value: ast.expr, line: int, required: bool) -> None:
        dependency = _dependency_node(value, filename, line, required)
        dependencies.append(dependency)
        builtin = find_dependency(dependency["id"])
        if required and builtin and builtin.get("header"):
            includes.append(builtin["header"])
    for node in tree.body:
        if isinstance(node, ast.Assign):
            for target in node.targets:
                if (isinstance(target, ast.Attribute) and isinstance(target.value, ast.Name)
                        and target.value.id == "geodepy" and target.attr in METADATA_FIELDS):
                    value = _literal(node.value, filename, node.lineno)
                    metadata[{"desc": "description", "early_load": "early-load"}.get(target.attr, target.attr)] = value
                elif isinstance(target, ast.Name) and target.id == "mod":
                    legacy_mod = node.value
                elif isinstance(target, ast.Name) and target.id in {"deps", "dependencies"}:
                    call = node.value
                    is_deps = isinstance(call, ast.Call) and (
                        (isinstance(call.func, ast.Name) and call.func.id == "Deps") or
                        (isinstance(call.func, ast.Attribute) and call.func.attr == "Deps"
                         and isinstance(call.func.value, ast.Name) and call.func.value.id == "geodepy"))
                    if is_deps:
                        for value in call.args:
                            add_dependency(value, node.lineno, True)
                        for keyword in call.keywords:
                            if keyword.arg not in {"loaddep", "optional"}:
                                raise GeodePyError(f"Unknown Deps argument: {keyword.arg}", filename=filename, line=node.lineno, code="GPY1005")
                            required = keyword.arg == "loaddep"
                            values = keyword.value.elts if isinstance(keyword.value, (ast.List, ast.Tuple)) else [keyword.value]
                            for value in values:
                                add_dependency(value, node.lineno, required)
        elif isinstance(node, ast.Expr) and isinstance(node.value, ast.Call):
            call = node.value
            if _is_geodepy_call(call, "use"):
                if not call.args or len(call.args) > 2 or any(kw.arg != "headers" for kw in call.keywords):
                    raise GeodePyError("geodepy.use expects a dependency ID and optional headers=[...].", filename=filename, line=node.lineno, code="GPY1006")
                dep = _dependency_node(call.args[0], filename, node.lineno, True)
                dependencies.append(dep)
                builtin = find_dependency(dep["id"])
                if builtin and builtin.get("header"):
                    includes.append(builtin["header"])
                header_node = call.args[1] if len(call.args) == 2 else next((kw.value for kw in call.keywords if kw.arg == "headers"), None)
                if header_node is not None:
                    values = _literal(header_node, filename, node.lineno)
                    values = [values] if isinstance(values, str) else values
                    if not isinstance(values, list):
                        raise GeodePyError("headers must be a string or list of strings.", filename=filename, line=node.lineno, code="GPY1006")
                    includes.extend(_safe_header(value, filename, node.lineno) for value in values)
            elif _is_geodepy_call(call, "include"):
                if len(call.args) != 1 or call.keywords:
                    raise GeodePyError("geodepy.include expects one header path.", filename=filename, line=node.lineno, code="GPY1006")
                includes.append(_safe_header(_literal(call.args[0], filename, node.lineno), filename, node.lineno))
            elif _is_geodepy_call(call, "cpp"):
                if len(call.args) != 1 or call.keywords:
                    raise GeodePyError("Top-level geodepy.cpp expects one literal C++ string.", filename=filename, line=node.lineno, code="GPY1008")
                native = _literal(call.args[0], filename, node.lineno)
                if not isinstance(native, str):
                    raise GeodePyError("geodepy.cpp expects a literal string.", filename=filename, line=node.lineno, code="GPY1008")
                global_cpp.append((native, node.lineno))
    if legacy_mod is not None and isinstance(legacy_mod, ast.Call) and isinstance(legacy_mod.func, ast.Name) and legacy_mod.func.id == "Mod":
        values = {kw.arg: _literal(kw.value, filename, legacy_mod.lineno) for kw in legacy_mod.keywords if kw.arg}
        metadata.setdefault("id", values.get("id"))
        metadata.setdefault("name", values.get("name"))
        metadata.setdefault("version", values.get("version", "1.0.0"))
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


def _safe_header(header: Any, filename: str, line: int) -> str:
    if not isinstance(header, str) or not header or any(ch in header for ch in '<>\\\"\r\n'):
        raise GeodePyError("Header paths must be safe literal paths.", filename=filename, line=line, code="GPY1006")
    return header


def _cpp_number(value: float) -> str:
    return str(float(value)) + "f"


def _sprite_literal(path: str) -> str:
    relative = path.removeprefix("resources/")
    return json.dumps(relative, ensure_ascii=True) + "_spr"


def _ui_declarations(function: ast.FunctionDef, filename: str):
    elements = []
    for statement in function.body:
        if isinstance(statement, ast.Pass):
            continue
        if not isinstance(statement, ast.Expr) or not isinstance(statement.value, ast.Call):
            raise GeodePyError("An @geodepy.on_menu or @geodepy.page function may contain only UI declarations.", filename=filename, line=statement.lineno, code="GPY1101")
        call = statement.value
        if not isinstance(call.func, ast.Attribute) or not isinstance(call.func.value, ast.Name) or call.func.value.id != "geodepy" or call.func.attr not in {"button", "label", "sprite", "toggle", "image_button", "info_button"}:
            raise GeodePyError("UI declarations must use geodepy.button(), geodepy.label(), geodepy.sprite(), or a supported control.", filename=filename, line=statement.lineno, code="GPY1101")
        if (call.func.attr in {"info_button"} and call.args) or (call.func.attr not in {"info_button"} and len(call.args) != 1):
            raise GeodePyError("info_button() takes no positional arguments; other UI elements require one text argument.", filename=filename, line=statement.lineno, code="GPY1102")
        if any(keyword.arg is None for keyword in call.keywords):
            raise GeodePyError("Unpacked UI keyword arguments are not supported.", filename=filename, line=statement.lineno, code="GPY1102")
        kwargs = {kw.arg: kw.value for kw in call.keywords if kw.arg}
        text_value = (_literal(kwargs["text"], filename, statement.lineno)
                      if call.func.attr in {"info_button"} and "text" in kwargs
                      else "Quote" if call.func.attr in {"info_button"}
                      else _literal(call.args[0], filename, statement.lineno))
        if not isinstance(text_value, str):
            raise GeodePyError("UI text or sprite path must be a literal string.", filename=filename, line=statement.lineno, code="GPY1102")
        if call.func.attr in {"sprite", "image_button"} and (text_value.startswith("/") or "\\" in text_value or any(part == ".." for part in text_value.split("/")) or Path(text_value).suffix.lower() != ".png"):
            raise GeodePyError("Sprites must use a relative PNG path inside resources/ (or relative to resources/).", filename=filename, line=statement.lineno, code="GPY1106")
        kwargs = {kw.arg: kw.value for kw in call.keywords if kw.arg}
        allowed = {"position", "id", "scale", "parent", "parent_id", "relative", "page_layer_id", "page_layer_class"}
        if call.func.attr == "info_button":
            allowed.add("text")
        if call.func.attr in {"button", "toggle", "image_button", "info_button"}:
            allowed.add("on_click")
        if call.func.attr == "toggle":
            allowed.add("default")
        unknown = set(kwargs) - allowed
        if unknown:
            raise GeodePyError("Unknown UI argument: " + ", ".join(sorted(unknown)), filename=filename, line=statement.lineno, code="GPY1102")
        position = _literal(kwargs.get("position", ast.Tuple(elts=[ast.Constant(0), ast.Constant(0)], ctx=ast.Load())), filename, statement.lineno)
        parent = _literal(kwargs["parent"], filename, statement.lineno) if "parent" in kwargs else ("bottom-menu" if call.func.attr == "info_button" else "center")
        parent_id = _literal(kwargs["parent_id"], filename, statement.lineno) if "parent_id" in kwargs else None
        relative = _literal(kwargs["relative"], filename, statement.lineno) if "relative" in kwargs else False
        page_layer_id = _literal(kwargs["page_layer_id"], filename, statement.lineno) if "page_layer_id" in kwargs else None
        page_layer_class = (_literal(kwargs["page_layer_class"], filename, statement.lineno) if "page_layer_class" in kwargs else "PauseLayer" if page_layer_id == "mainlayer" else "MenuLayer")
        if page_layer_id is not None and (not isinstance(page_layer_id, str) or not page_layer_id.strip()):
            raise GeodePyError("page_layer_id must be a non-empty Geode node ID string.", filename=filename, line=statement.lineno, code="GPY1102")
        if not isinstance(page_layer_class, str) or not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", page_layer_class):
            raise GeodePyError("page_layer_class must be a valid C++ layer class identifier.", filename=filename, line=statement.lineno, code="GPY1102")
        if parent not in {"center", "main-menu", "bottom-menu", "custom"}:
            raise GeodePyError("parent must be 'center', 'main-menu', 'bottom-menu', or 'custom'.", filename=filename, line=statement.lineno, code="GPY1102")
        if parent == "custom" and (not isinstance(parent_id, str) or not parent_id):
            raise GeodePyError("parent_id is required when parent='custom'.", filename=filename, line=statement.lineno, code="GPY1102")
        if parent != "custom" and parent_id is not None:
            raise GeodePyError("parent_id is only valid when parent='custom'.", filename=filename, line=statement.lineno, code="GPY1102")
        if not isinstance(relative, bool):
            raise GeodePyError("relative must be a boolean.", filename=filename, line=statement.lineno, code="GPY1102")
        if not isinstance(position, list) or len(position) != 2 or not all(isinstance(v, (int, float)) for v in position):
            raise GeodePyError("position must be a pair of numeric coordinates.", filename=filename, line=statement.lineno, code="GPY1102")
        element_id = _literal(kwargs["id"], filename, statement.lineno) if "id" in kwargs else None
        scale = _literal(kwargs["scale"], filename, statement.lineno) if "scale" in kwargs else 1.0
        if element_id is not None and not isinstance(element_id, str):
            raise GeodePyError("UI id must be a string.", filename=filename, line=statement.lineno, code="GPY1102")
        if not isinstance(scale, (int, float)) or scale <= 0:
            raise GeodePyError("UI scale must be a positive number.", filename=filename, line=statement.lineno, code="GPY1102")
        callback = None
        if call.func.attr in {"button", "toggle", "image_button", "info_button"}:
            if "on_click" not in kwargs:
                raise GeodePyError("Buttons require on_click=callback_function.", filename=filename, line=statement.lineno, code="GPY1103")
            value = kwargs["on_click"]
            if isinstance(value, ast.Name):
                callback = value.id
            else:
                raise GeodePyError("on_click must reference a top-level @geodepy.on_click function.", filename=filename, line=statement.lineno, code="GPY1103")
        default = _literal(kwargs["default"], filename, statement.lineno) if "default" in kwargs else False
        if call.func.attr == "toggle" and not isinstance(default, bool):
            raise GeodePyError("toggle default must be a boolean.", filename=filename, line=statement.lineno, code="GPY1110")
        elements.append({"kind": call.func.attr, "text": text_value, "x": position[0], "y": position[1],
                         "id": element_id, "scale": scale, "callback": callback,
                         "default": default, "parent": parent, "parent_id": parent_id,
                         "relative": relative, "page_layer_id": page_layer_id, "page_layer_class": page_layer_class, "line": statement.lineno})
    return elements


def _callback_body(function: ast.FunctionDef, filename: str, node_id_aliases: frozenset[str]):
    return compile_function_body(function, filename, base_indent=2, node_id_aliases=node_id_aliases)


def compile_source(source: str, filename: str = "main.py", additional_sources: dict[str, str] | None = None) -> dict[str, Any]:
    try:
        tree = ast.parse(source, filename=filename)
    except SyntaxError as error:
        raise GeodePyError(error.msg, filename=filename, line=error.lineno, code="GPY0001") from error
    metadata, dependencies, includes, global_cpp = _extract_configuration(tree, filename)
    additional_sources = additional_sources or {}
    imported_functions = []
    for module_name, module_source in additional_sources.items():
        try:
            module_tree = ast.parse(module_source, filename=module_name.replace(".", "/") + ".py")
        except SyntaxError as error:
            raise GeodePyError(error.msg, filename=module_name.replace(".", "/") + ".py",
                               line=error.lineno, code="GPY0001") from error
        for module_node in module_tree.body:
            if isinstance(module_node, ast.FunctionDef):
                imported_functions.append(module_node)
            elif isinstance(module_node, ast.Expr) and isinstance(module_node.value, ast.Constant) and isinstance(module_node.value.value, str):
                continue
            elif isinstance(module_node, (ast.Import, ast.ImportFrom)):
                if isinstance(module_node, ast.Import) and all(alias.name == "geodepy" for alias in module_node.names):
                    continue
                if isinstance(module_node, ast.ImportFrom) and (
                    module_node.module == "geodepy" or (module_node.module or "").startswith("src.")
                ):
                    continue
                raise GeodePyError("Modules under src/ may only import geodepy or other src modules.",
                                   filename=module_name.replace(".", "/") + ".py",
                                   line=module_node.lineno, code="GPY1009")
            else:
                raise GeodePyError("Modules under src/ may contain function definitions and imports only.",
                                   filename=module_name.replace(".", "/") + ".py",
                                   line=getattr(module_node, "lineno", None), code="GPY1012")
    tree.body.extend(imported_functions)
    node_id_aliases = set()
    for top_level in tree.body:
        if isinstance(top_level, ast.Import):
            for alias in top_level.names:
                if alias.name == "geodepy" and alias.asname is None:
                    continue
                if alias.name == "geodepy.node_ids" and alias.asname is not None:
                    node_id_aliases.add(alias.asname)
                    continue
                if alias.name == "geodepy.node_ids" and alias.asname is None:
                    continue
                raise GeodePyError("Only import geodepy and NodeIDs aliases are supported in compiled Python files.",
                                   filename=filename, line=top_level.lineno, code="GPY1009")
        elif isinstance(top_level, ast.ImportFrom):
            if top_level.module == "geodepy" and top_level.level == 0 and all(
                alias.name == "node_ids" for alias in top_level.names
            ):
                for alias in top_level.names:
                    node_id_aliases.add(alias.asname or "node_ids")
            elif top_level.level == 0 and top_level.module in additional_sources and all(
                alias.asname is None or alias.asname == alias.name for alias in top_level.names
            ):
                available = {function.name for function in imported_functions}
                missing = [alias.name for alias in top_level.names if alias.name not in available]
                if missing:
                    raise GeodePyError("Imported function(s) not found: " + ", ".join(missing),
                                       filename=filename, line=top_level.lineno, code="GPY1013")
            else:
                raise GeodePyError("Only 'from geodepy import node_ids' and 'from src.module import function' imports are supported.",
                                   filename=filename, line=top_level.lineno, code="GPY1009")
    node_id_aliases = frozenset(node_id_aliases)
    functions = [n for n in tree.body if isinstance(n, ast.FunctionDef)]
    uses_servers = any(
        isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
        and isinstance(node.func.value, ast.Attribute) and node.func.value.attr == "servers"
        and isinstance(node.func.value.value, ast.Name) and node.func.value.value.id == "geodepy"
        for function in functions for node in ast.walk(function)
    )
    if uses_servers:
        global_cpp.append((NATIVE_SERVERS_CPP, 1))
    for node in tree.body:
        if isinstance(node, (ast.ClassDef, ast.AsyncFunctionDef)):
            raise GeodePyError("Python classes and async functions are not supported by the native compiler yet.",
                               filename=filename, line=node.lineno, code="GPY1010")
        if isinstance(node, ast.FunctionDef) and not any(
            _decorated(node, event) for event in ("on_load", "on_menu", "on_click", "on_button", "on_update", "on_imgui", "on_keybind", "on_web_response", "on_web_request", "on_text_change", "on_select", "on_slider_change", "on_web_progress", "on_confirm", "on_file_picked", "on_keyboard", "on_text_focus", "on_scene_change", "on_game_event", "page")
        ) and not _has_hook_decorator(node):
            # Plain functions are native helper functions. Their parameter types
            # are explicit annotations so the generated C++ signature is stable.
            if node.args.vararg or node.args.kwarg or node.args.kwonlyargs or node.args.posonlyargs or node.args.defaults or node.args.kw_defaults:
                raise GeodePyError("Native helper functions support annotated positional parameters without defaults.",
                                   filename=filename, line=node.lineno, code="GPY1012")
            if any(arg.annotation is None for arg in node.args.args):
                raise GeodePyError("Every native helper parameter needs a type annotation (str, int, float or bool).",
                                   filename=filename, line=node.lineno, code="GPY1012")
    helper_functions = [n for n in functions if not any(
        _decorated(n, event) for event in ("on_load", "on_menu", "on_click", "on_button", "on_update", "on_imgui",
            "on_keybind", "on_web_response", "on_web_request", "on_text_change", "on_select", "on_slider_change", "on_web_progress", "on_confirm",
            "on_file_picked", "on_keyboard", "on_text_focus", "on_scene_change", "on_game_event", "page")
    ) and not _has_hook_decorator(n)]
    load_handlers = [n for n in functions if _decorated(n, "on_load")]
    menu_handlers = [n for n in functions if _decorated(n, "on_menu")]
    imgui_handlers = [n for n in functions if _decorated(n, "on_imgui")]
    web_response_handlers = [n for n in functions if _decorated(n, "on_web_response")]
    web_request_handlers = [n for n in functions if _decorated(n, "on_web_request")]
    web_progress_handlers = [n for n in functions if _decorated(n, "on_web_progress")]
    confirm_handlers = [n for n in functions if _decorated(n, "on_confirm")]
    file_picked_handlers = [n for n in functions if _decorated(n, "on_file_picked")]
    keyboard_handlers = [n for n in functions if _decorated(n, "on_keyboard")]
    text_focus_handlers = [n for n in functions if _decorated(n, "on_text_focus")]
    scene_change_handlers = [n for n in functions if _decorated(n, "on_scene_change")]
    game_event_handlers = []
    for function in functions:
        decorator = next((item for item in function.decorator_list
                          if isinstance(item, ast.Call) and _is_geodepy_call(item, "on_game_event")), None)
        if decorator is not None:
            if len(decorator.args) != 1 or decorator.keywords:
                raise GeodePyError("@geodepy.on_game_event expects one literal event type.", filename=filename, line=function.lineno, code="GPY1740")
            event_type = _literal(decorator.args[0], filename, decorator.lineno)
            if event_type not in {"Loaded", "Exiting", "ModsLoaded", "TexturesUnloaded", "TexturesLoaded"}:
                raise GeodePyError("Unknown GameEvent type. Use Loaded, Exiting, ModsLoaded, TexturesUnloaded or TexturesLoaded.", filename=filename, line=function.lineno, code="GPY1740")
            game_event_handlers.append((function, event_type))
    text_change_handlers = [n for n in functions if _decorated(n, "on_text_change")]
    select_handlers = [n for n in functions if _decorated(n, "on_select")]
    slider_handlers = [n for n in functions if _decorated(n, "on_slider_change")]
    button_handlers = [n for n in functions if _decorated(n, "on_button")]
    for handler in button_handlers:
        if handler.args.args or handler.args.posonlyargs or handler.args.vararg or handler.args.kwonlyargs or handler.args.kwarg or handler.args.defaults or handler.args.kw_defaults:
            raise GeodePyError("@geodepy.on_button handler must not accept parameters.", filename=filename, line=handler.lineno, code="GPY1715")
    for handler in select_handlers:
        if (len(handler.args.args) != 2 or handler.args.posonlyargs or handler.args.vararg
                or handler.args.kwonlyargs or handler.args.kwarg or handler.args.defaults or handler.args.kw_defaults):
            raise GeodePyError("@geodepy.on_select handler must accept exactly (value, index).",
                               filename=filename, line=handler.lineno, code="GPY1712")
    for handler in slider_handlers:
        if (len(handler.args.args) != 1 or handler.args.posonlyargs or handler.args.vararg
                or handler.args.kwonlyargs or handler.args.kwarg or handler.args.defaults or handler.args.kw_defaults):
            raise GeodePyError("@geodepy.on_slider_change handler must accept exactly one value parameter.", filename=filename, line=handler.lineno, code="GPY1713")
    for handler in text_change_handlers:
        if len(handler.args.args) != 1 or handler.args.posonlyargs or handler.args.vararg or handler.args.kwonlyargs or handler.args.kwarg or handler.args.defaults or handler.args.kw_defaults:
            raise GeodePyError("@geodepy.on_text_change handler must accept exactly one parameter (value).", filename=filename, line=handler.lineno, code="GPY1710")
    for handler in scene_change_handlers:
        if handler.args.args or handler.args.posonlyargs or handler.args.vararg or handler.args.kwonlyargs or handler.args.kwarg:
            raise GeodePyError("@geodepy.on_scene_change handler must not accept parameters.", filename=filename, line=handler.lineno, code="GPY1741")
    for function, event_type in game_event_handlers:
        if function.args.args or function.args.posonlyargs or function.args.vararg or function.args.kwonlyargs or function.args.kwarg:
            raise GeodePyError("@geodepy.on_game_event handler must not accept parameters.", filename=filename, line=function.lineno, code="GPY1742")
    for handler in keyboard_handlers:
        if len(handler.args.args) != 3 or handler.args.posonlyargs or handler.args.vararg or handler.args.kwonlyargs or handler.args.kwarg or handler.args.defaults or handler.args.kw_defaults:
            raise GeodePyError("@geodepy.on_keyboard handler must accept exactly (key, action, modifiers).", filename=filename, line=handler.lineno, code="GPY1730")
    for handler in text_focus_handlers:
        if len(handler.args.args) != 1 or handler.args.posonlyargs or handler.args.vararg or handler.args.kwonlyargs or handler.args.kwarg or handler.args.defaults or handler.args.kw_defaults:
            raise GeodePyError("@geodepy.on_text_focus handler must accept exactly one parameter (focused).", filename=filename, line=handler.lineno, code="GPY1731")
    for handler in confirm_handlers:
        if len(handler.args.args) != 1 or handler.args.posonlyargs or handler.args.vararg or handler.args.kwonlyargs or handler.args.kwarg or handler.args.defaults or handler.args.kw_defaults:
            raise GeodePyError("@geodepy.on_confirm handler must accept exactly one parameter (confirmed).", filename=filename, line=handler.lineno, code="GPY1720")
    for handler in file_picked_handlers:
        if len(handler.args.args) != 2 or handler.args.posonlyargs or handler.args.vararg or handler.args.kwonlyargs or handler.args.kwarg or handler.args.defaults or handler.args.kw_defaults:
            raise GeodePyError("@geodepy.on_file_picked handler must accept exactly (path, selected).", filename=filename, line=handler.lineno, code="GPY1721")
    for handler in web_progress_handlers:
        if len(handler.args.args) != 2 or handler.args.posonlyargs or handler.args.vararg or handler.args.kwonlyargs or handler.args.kwarg or handler.args.defaults or handler.args.kw_defaults:
            raise GeodePyError("@geodepy.on_web_progress handler must accept exactly (download_percent, upload_percent).", filename=filename, line=handler.lineno, code="GPY1703")
    for handler in web_response_handlers:
        if len(handler.args.args) != 2 or handler.args.posonlyargs or handler.args.vararg or handler.args.kwonlyargs or handler.args.kwarg or handler.args.defaults or handler.args.kw_defaults:
            raise GeodePyError("@geodepy.on_web_response handler must accept exactly (body, status).", filename=filename, line=handler.lineno, code="GPY1701")
    if len(web_request_handlers) > 1:
        raise GeodePyError("Only one @geodepy.on_web_request handler is currently supported.", filename=filename, code="GPY1704")
    for handler in web_request_handlers:
        if (len(handler.args.args) != 1 or handler.args.posonlyargs or handler.args.vararg
                or handler.args.kwonlyargs or handler.args.kwarg or handler.args.defaults or handler.args.kw_defaults):
            raise GeodePyError("@geodepy.on_web_request handler must accept exactly one URL parameter.", filename=filename, line=handler.lineno, code="GPY1704")
        if not isinstance(handler.returns, ast.Name) or handler.returns.id != "str":
            raise GeodePyError("@geodepy.on_web_request handler must declare -> str.", filename=filename, line=handler.lineno, code="GPY1704")
    page_handlers = []
    for function in functions:
        if _decorated(function, "page"):
            decorator = next((item for item in function.decorator_list
                              if isinstance(item, ast.Call) and _is_geodepy_call(item, "page")), None)
            if decorator is None or len(decorator.args) != 1 or decorator.keywords:
                raise GeodePyError("@geodepy.page expects one literal page ID.", filename=filename, line=function.lineno, code="GPY1601")
            page_id = _literal(decorator.args[0], filename, decorator.lineno)
            if not isinstance(page_id, str) or not re.fullmatch(r"[a-z][a-z0-9_-]*", page_id):
                raise GeodePyError("Page IDs must start with a lowercase letter and contain only lowercase letters, numbers, hyphens or underscores.", filename=filename, line=function.lineno, code="GPY1601")
            page_handlers.append((function, page_id, _ui_declarations(function, filename)))
    if len({page_id for _, page_id, _ in page_handlers}) != len(page_handlers):
        raise GeodePyError("Page IDs must be unique.", filename=filename, code="GPY1602")
    keybind_handlers = []
    for function in functions:
        if _decorated(function, "on_keybind"):
            decorator = next((item for item in function.decorator_list
                              if isinstance(item, ast.Call) and _is_geodepy_call(item, "on_keybind")), None)
            if decorator is None or len(decorator.args) != 1:
                raise GeodePyError("@geodepy.on_keybind expects one literal keybind setting ID.", filename=filename, line=function.lineno, code="GPY1501")
            if any(item.arg not in {"trigger", "allow_repeat"} for item in decorator.keywords):
                raise GeodePyError("@geodepy.on_keybind only accepts trigger= and allow_repeat= options.", filename=filename, line=function.lineno, code="GPY1501")
            setting_id = _literal(decorator.args[0], filename, decorator.lineno)
            options = {item.arg: _literal(item.value, filename, item.value.lineno) for item in decorator.keywords}
            trigger = options.get("trigger", "press")
            allow_repeat = options.get("allow_repeat", False)
            if not isinstance(setting_id, str) or not setting_id.strip():
                raise GeodePyError("Keybind setting IDs must be non-empty literal strings.", filename=filename, line=function.lineno, code="GPY1501")
            if not isinstance(trigger, str) or trigger not in {"press", "release", "both"}:
                raise GeodePyError("Keybind trigger must be 'press', 'release', or 'both'.", filename=filename, line=function.lineno, code="GPY1501")
            if not isinstance(allow_repeat, bool):
                raise GeodePyError("Keybind allow_repeat must be True or False.", filename=filename, line=function.lineno, code="GPY1501")
            parameters = ()
            args = function.args.args
            if (args or function.args.posonlyargs or function.args.vararg or function.args.kwonlyargs
                    or function.args.kwarg or function.args.defaults or function.args.kw_defaults):
                if (len(args) != 3 or [item.arg for item in args] != ["down", "repeat", "timestamp"]
                        or function.args.posonlyargs or function.args.vararg or function.args.kwonlyargs
                        or function.args.kwarg or function.args.defaults or function.args.kw_defaults
                        or any(item.annotation is not None for item in args)):
                    raise GeodePyError(
                        "Keybind handlers cannot declare Python parameters except the supported (down, repeat, timestamp) event context; they must accept either no parameters or exactly those three parameters.",
                        filename=filename, line=function.lineno, code="GPY1501")
                parameters = (("down", "bool"), ("repeat", "bool"), ("timestamp", "double"))
            keybind_handlers.append((function, setting_id, trigger, allow_repeat, parameters))
    slider_handler_names = {handler.name for handler in slider_handlers}
    button_handler_names = {handler.name for handler in button_handlers}
    for function in functions:
        for node in ast.walk(function):
            if isinstance(node, ast.Call) and _is_geodepy_call(node, "button_node"):
                if len(node.args) not in {2, 3} or not isinstance(node.args[1], ast.Name) or node.args[1].id not in button_handler_names:
                    raise GeodePyError("geodepy.button_node callback must reference a named @geodepy.on_button handler.", filename=filename, line=node.lineno, code="GPY1716")
    for function in functions:
        for node in ast.walk(function):
            if isinstance(node, ast.Call) and _is_geodepy_call(node, "slider_node"):
                if len(node.args) not in {4, 5} or not isinstance(node.args[3], ast.Name) or node.args[3].id not in slider_handler_names:
                    raise GeodePyError("geodepy.slider_node callback must reference a named @geodepy.on_slider_change handler.", filename=filename, line=node.lineno, code="GPY1714")
    web_response_names = {handler.name for handler in web_response_handlers}
    for function in functions:
        for node in ast.walk(function):
            if isinstance(node, ast.Call) and _is_geodepy_call(node, "web_get"):
                if len(node.args) != 2 or not isinstance(node.args[1], ast.Name) or node.args[1].id not in web_response_names:
                    raise GeodePyError("web_get callback must name a function decorated with @geodepy.on_web_response.", filename=filename, line=node.lineno, code="GPY1702")
            if isinstance(node, ast.Call) and _is_geodepy_call(node, "web_request"):
                if len(node.args) != 4 or not isinstance(node.args[3], ast.Name) or node.args[3].id not in web_response_names:
                    raise GeodePyError("web_request callback must name a function decorated with @geodepy.on_web_response.", filename=filename, line=node.lineno, code="GPY1702")
            if isinstance(node, ast.Call) and _is_geodepy_call(node, "web_request_ex"):
                if (len(node.args) not in {8, 9} or not isinstance(node.args[7], ast.Name)
                        or node.args[7].id not in web_response_names):
                    raise GeodePyError("web_request_ex response callback must name a function decorated with @geodepy.on_web_response.", filename=filename, line=node.lineno, code="GPY1702")
                progress = node.args[8] if len(node.args) == 9 else ast.Constant(None)
                if not (isinstance(progress, ast.Constant) and progress.value is None):
                    progress_names = {handler.name for handler in web_progress_handlers}
                    if not isinstance(progress, ast.Name) or progress.id not in progress_names:
                        raise GeodePyError("web_request_ex progress callback must name a function decorated with @geodepy.on_web_progress or be None.", filename=filename, line=node.lineno, code="GPY1703")
            if isinstance(node, ast.Call) and _is_geodepy_call(node, "markdown_popup"):
                if len(node.args) != 5 or not isinstance(node.args[2], ast.Name) or node.args[2].id not in {handler.name for handler in confirm_handlers}:
                    raise GeodePyError("markdown_popup callback must name a function decorated with @geodepy.on_confirm.", filename=filename, line=node.lineno, code="GPY1722")
            if isinstance(node, ast.Call) and _is_geodepy_call(node, "confirm"):
                if len(node.args) not in {3, 5} or not isinstance(node.args[2], ast.Name):
                    raise GeodePyError("confirm callback must name a function decorated with @geodepy.on_confirm.", filename=filename, line=node.lineno, code="GPY1722")
                if node.args[2].id not in {handler.name for handler in confirm_handlers}:
                    raise GeodePyError("confirm callback must name a function decorated with @geodepy.on_confirm.", filename=filename, line=node.lineno, code="GPY1722")
            if isinstance(node, ast.Call) and _is_geodepy_call(node, "pick_file"):
                if not node.args or not isinstance(node.args[0], ast.Name) or node.args[0].id not in {handler.name for handler in file_picked_handlers}:
                    raise GeodePyError("pick_file callback must name a function decorated with @geodepy.on_file_picked.", filename=filename, line=node.lineno, code="GPY1723")
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr == "set_focus_callback":
                if (not isinstance(node.func.value, ast.Name) or len(node.args) != 1
                        or not isinstance(node.args[0], ast.Name)
                        or node.args[0].id not in {handler.name for handler in text_focus_handlers}):
                    raise GeodePyError("TextInput set_focus_callback must reference a function decorated with @geodepy.on_text_focus.", filename=filename, line=node.lineno, code="GPY1732")
    text_change_names = {handler.name for handler in text_change_handlers}
    select_names = {handler.name for handler in select_handlers}
    for function in functions:
        for node in ast.walk(function):
            if isinstance(node, ast.Call) and _is_geodepy_call(node, "selector"):
                if (len(node.args) != 3 or not isinstance(node.args[2], ast.Name)
                        or node.args[2].id not in select_names):
                    raise GeodePyError("geodepy.selector callback must reference a function decorated with @geodepy.on_select.",
                                       filename=filename, line=node.lineno, code="GPY1713")
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr in {"set_callback", "set_enter_callback"}:
                if not isinstance(node.func.value, ast.Name) or len(node.args) != 1 or not isinstance(node.args[0], ast.Name) or node.args[0].id not in text_change_names:
                    raise GeodePyError("TextInput set_callback must reference a function decorated with @geodepy.on_text_change.", filename=filename, line=node.lineno, code="GPY1711")
    callbacks = {n.name: n for n in functions if _decorated(n, "on_click")}
    hook_handlers = []
    for function in functions:
        if _has_hook_decorator(function):
            hook_handlers.append((function, _hook_configuration(function, filename)))
        else:
            event_spec = _event_hook_configuration(function, filename)
            if event_spec is not None:
                hook_handlers.append((function, event_spec))
    if len(load_handlers) != 1:
        raise GeodePyError("The compiler requires exactly one @geodepy.on_load handler.", filename=filename, code="GPY1003")
    settings_by_id = {
        item.get("id"): item for item in metadata.get("settings", [])
        if isinstance(item, dict) and isinstance(item.get("id"), str)
    } if isinstance(metadata.get("settings", []), list) else {}
    seen_keybind_ids = set()
    for function, setting_id, trigger, allow_repeat, parameters in keybind_handlers:
        setting = settings_by_id.get(setting_id)
        if not setting or setting.get("type") != "keybind":
            raise GeodePyError(
                f"@geodepy.on_keybind({setting_id!r}) needs a matching geodepy.settings entry with type='keybind'.",
                filename=filename, line=function.lineno, code="GPY1502")
        if setting_id in seen_keybind_ids:
            raise GeodePyError(f"Keybind setting {setting_id!r} has more than one handler.",
                               filename=filename, line=function.lineno, code="GPY1503")
        seen_keybind_ids.add(setting_id)
        if function.args.args and len(function.args.args) != 3:
            raise GeodePyError(
                "Keybind handlers cannot declare Python parameters except the supported (down, repeat, timestamp) event context.",
                filename=filename, line=function.lineno, code="GPY1501")
    if any(isinstance(node, ast.Call) and _is_geodepy_call(node, "node")
           for node in ast.walk(load_handlers[0])):
        raise GeodePyError("geodepy.node() requires a hooked Cocos2d layer and cannot run in @geodepy.on_load.",
                           filename=filename, line=load_handlers[0].lineno, code="GPY1410")
    ui_groups_by_target = {}
    for menu_handler in menu_handlers:
        elements = _ui_declarations(menu_handler, filename)
        if not elements:
            continue
        target = (elements[0]["page_layer_id"], elements[0]["page_layer_class"])
        if any((element["page_layer_id"], element["page_layer_class"]) != target for element in elements):
            raise GeodePyError("All UI declarations in one @geodepy.on_menu function must use the same page_layer_id and page_layer_class.", filename=filename, code="GPY1102")
        ui_groups_by_target.setdefault(target, []).extend(elements)
    ui_groups = list(ui_groups_by_target.values())
    ui_elements = [element for group in ui_groups for element in group]
    all_ui_elements = ui_elements
    for handler in [*load_handlers, *menu_handlers, *imgui_handlers, *callbacks.values(), *(item[0] for item in page_handlers)]:
        if handler.args.args or handler.args.posonlyargs or handler.args.vararg or handler.args.kwonlyargs or handler.args.kwarg:
            raise GeodePyError("Native lifecycle and click handlers cannot declare Python parameters.", filename=filename, line=handler.lineno, code="GPY1109")
    for function, spec in hook_handlers:
        if (len(function.args.args) != len(spec["parameters"]) or function.args.posonlyargs
                or function.args.vararg or function.args.kwonlyargs or function.args.kwarg
                or function.args.defaults or function.args.kw_defaults):
            raise GeodePyError("Hook function parameters must match the parameters=[...] types in @geodepy.hook.",
                               filename=filename, line=function.lineno, code="GPY1302")
    declared_ui = {}
    for element in ui_elements:
        if element["id"]:
            if element["id"] in declared_ui:
                raise GeodePyError(f"Duplicate UI node ID {element['id']!r}.", filename=filename, line=element["line"], code="GPY1108")
            declared_ui[element["id"]] = element["kind"]
    for _, _, page_elements in page_handlers:
        for element in page_elements:
            if element["id"]:
                declared_ui.setdefault(element["id"], element["kind"])
    for callback in callbacks.values():
        for node in ast.walk(callback):
            if not isinstance(node, ast.Call) or not any(_is_geodepy_call(node, name) for name in ("set_visible", "set_scale", "set_text", "set_toggled", "is_toggled", "set_position", "set_rotation", "set_opacity", "set_color", "set_enabled")):
                continue
            operation = node.func.attr
            if not node.args or not isinstance(node.args[0], ast.Constant) or not isinstance(node.args[0].value, str):
                raise GeodePyError(f"geodepy.{operation} requires a literal UI node ID.", filename=filename, line=node.lineno, code="GPY1108")
            target_id = node.args[0].value
            if target_id not in declared_ui:
                raise GeodePyError(f"UI node ID {target_id!r} is not declared in @geodepy.on_menu.", filename=filename, line=node.lineno, code="GPY1108")
            if operation == "set_text" and declared_ui[target_id] != "label":
                raise GeodePyError("geodepy.set_text can only target a label ID.", filename=filename, line=node.lineno, code="GPY1108")
            if operation in {"set_toggled", "is_toggled"} and declared_ui[target_id] != "toggle":
                raise GeodePyError(f"geodepy.{operation} can only target a toggle ID.", filename=filename, line=node.lineno, code="GPY1108")
            if operation == "set_enabled" and declared_ui[target_id] not in {"button", "toggle"}:
                raise GeodePyError("geodepy.set_enabled can only target a button or toggle ID.", filename=filename, line=node.lineno, code="GPY1108")
    for node in ast.walk(load_handlers[0]):
        if isinstance(node, ast.Call) and any(_is_geodepy_call(node, name) for name in ("set_visible", "set_scale", "set_text", "set_toggled", "is_toggled")):
            raise GeodePyError("UI state changes are only available inside @geodepy.on_click callbacks.", filename=filename, line=node.lineno, code="GPY1108")
    hook_keys = [(spec["class_name"], spec["method_name"]) for _, spec in hook_handlers]
    if len(hook_keys) != len(set(hook_keys)):
        raise GeodePyError("A C++ class method can only be hooked once in a Python source file.",
                           filename=filename, code="GPY1301")
    for element in ui_elements:
        if element["callback"] and element["callback"] not in callbacks:
            raise GeodePyError(f"UI callback {element['callback']!r} is not decorated with @geodepy.on_click.", filename=filename, line=element["line"], code="GPY1103")
    page_ids = {page_id for _, page_id, _ in page_handlers}
    game_menu_calls = []
    for function in functions:
        for node in ast.walk(function):
            if isinstance(node, ast.Call) and _is_geodepy_call(node, "open_game_menu"):
                if len(node.args) != 1 or node.keywords or not isinstance(node.args[0], ast.Constant) or not isinstance(node.args[0].value, str):
                    raise GeodePyError("geodepy.open_game_menu expects one literal target name or Cocos2d node ID.", filename=filename, line=node.lineno, code="GPY1610")
                target = node.args[0].value
                if not target:
                    raise GeodePyError("geodepy.open_game_menu target cannot be empty.", filename=filename, line=node.lineno, code="GPY1610")
                game_menu_calls.append((node, target))
    page_navigation_targets = set()
    for function in functions:
        for node in ast.walk(function):
            if isinstance(node, ast.Call) and _is_geodepy_call(node, "change_page"):
                if len(node.args) != 1 or node.keywords or not isinstance(node.args[0], ast.Constant) or not isinstance(node.args[0].value, str):
                    raise GeodePyError("geodepy.change_page expects one literal menu class name or Cocos2d node ID.", filename=filename, line=node.lineno, code="GPY1611")
                target = node.args[0].value
                if not target:
                    raise GeodePyError("geodepy.change_page target cannot be empty.", filename=filename, line=node.lineno, code="GPY1611")
                page_navigation_targets.add(target)
    for function, page_id, elements in page_handlers:
        for element in elements:
            if element["callback"] and element["callback"] not in callbacks:
                raise GeodePyError(f"Page UI callback {element['callback']!r} is not decorated with @geodepy.on_click.", filename=filename, line=element["line"], code="GPY1103")
            if element["parent"] not in {"center", "main-menu"}:
                raise GeodePyError("Page UI currently supports parent='center' or parent='main-menu'.", filename=filename, line=element["line"], code="GPY1603")
            if element["page_layer_id"] is not None:
                raise GeodePyError("Page UI is already attached to its own layer; page_layer_id is not allowed.", filename=filename, line=element["line"], code="GPY1603")
    for callback in functions:
        for node in ast.walk(callback):
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and isinstance(node.func.value, ast.Name) and node.func.value.id == "geodepy" and node.func.attr in {"open_page", "close_page"}:
                if len(node.args) != 1 or not isinstance(node.args[0], ast.Constant) or node.args[0].value not in page_ids:
                    raise GeodePyError(f"geodepy.{node.func.attr} must reference a declared page ID.", filename=filename, line=node.lineno, code="GPY1604")

    generated = ["// Generated by GeodePy. Do not edit directly.", f"// Source: {filename}",
        "#include <Geode/Geode.hpp>", '#include "geodepy_node_ids.hpp"']
    generated.extend(f"#include <{header}>" for header in includes)
    for page_class in dict.fromkeys(element["page_layer_class"] for element in ui_elements):
        generated.append("#include <Geode/modify/" + page_class + ".hpp>")
    generated.extend(f"#include <Geode/modify/{spec['class_name']}.hpp>"
                     for _, spec in hook_handlers)
    generated.extend(["#include <algorithm>", "#include <cmath>", "#include <cstdlib>", "#include <cstdio>", "#include <string>", "#include <vector>"])
    if web_request_handlers:
        generated.append("#include <Geode/utils/web.hpp>")
        generated.append("static geode::ListenerHandle gpyWebRequestListener;")
    if imgui_handlers:
        generated.append("#include <imgui-cocos.hpp>")
    if keybind_handlers:
        generated.extend(["#include <Geode/loader/GameEvent.hpp>", "#include <Geode/loader/SettingV3.hpp>"])
    if any(isinstance(node, ast.Call) and _is_geodepy_call(node, "notify")
           for function in functions for node in ast.walk(function)):
        generated.append("#include <Geode/ui/Notification.hpp>")
    if any(isinstance(node, ast.Call) and _is_geodepy_call(node, name)
           for function in functions for node in ast.walk(function)
           for name in ("get_game_variable", "set_game_variable", "get_int_game_variable", "set_int_game_variable", "get_player_icon", "set_player_icon", "get_player_color", "set_player_color", "get_player_glow", "set_player_glow", "get_player_trail", "set_player_trail", "set_player_ship_trail", "get_player_ship_fire", "get_player_death_effect", "set_player_death_effect", "get_player_jetpack", "set_player_jetpack")):
        generated.append("#include <Geode/binding/GameManager.hpp>")
    if any(isinstance(node, ast.Call) and _is_geodepy_call(node, name)
           for function in functions for node in ast.walk(function)
           for name in ("get_current_percent", "get_current_percent_int", "is_gameplay_active", "is_practice_mode", "get_player_x", "get_player_y", "get_player_speed", "is_player_dead", "is_player_on_ground", "is_player_dashing", "is_player_flying", "is_player_platformer")):
        generated.extend(["#include <Geode/binding/PlayLayer.hpp>", "#include <Geode/binding/PlayerObject.hpp>"])
    if any(isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and isinstance(node.func.value, ast.Name) and node.func.value.id == "geodepy" and node.func.attr in {"get_mod_name", "get_mod_version", "get_mod_description", "get_mod_developers", "get_game_version", "get_geode_version", "get_all_mods_count", "get_launch_flag"}
           for function in functions for node in ast.walk(function)):
        generated.append("#include <Geode/loader/Loader.hpp>")
        generated.append("#include <Geode/loader/Mod.hpp>")
    if any(isinstance(node, ast.Call) and _is_geodepy_call(node, "button_node")
           for function in functions for node in ast.walk(function)):
        generated.append("#include <Geode/ui/Button.hpp>")
    if any(isinstance(node, ast.Call) and _is_geodepy_call(node, "native_list_view")
           for function in functions for node in ast.walk(function)):
        generated.append("#include <Geode/ui/ListView.hpp>")
    if any(isinstance(node, ast.Call) and _is_geodepy_call(node, "selector")
           for function in functions for node in ast.walk(function)):
        generated.append("#include <Geode/ui/SelectList.hpp>")
    if any(isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
           and isinstance(node.func.value, ast.Name) and node.func.value.id == "geodepy"
           and node.func.attr in {"json_parse", "json_object", "json_array", "json_get_string", "json_get_int", "json_get_number",
                                  "json_get_bool", "json_has", "json_size", "json_string_at", "json_dump",
                                  "json_get_value", "json_value_at", "json_set", "json_set_string",
                                  "json_set_int", "json_set_number", "json_set_bool", "json_push"}
           for function in functions for node in ast.walk(function)):
        generated.append("#include <matjson.hpp>")
    if any(isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
           and isinstance(node.func.value, ast.Name) and node.func.value.id == "geodepy"
           and node.func.attr in {"read_file", "write_file"}
           for function in functions for node in ast.walk(function)):
        generated.append("#include <Geode/utils/file.hpp>")
    sdk_headers = {
        "slider_node": "Geode/ui/SliderNode.hpp",
        "nine_slice": "Geode/ui/NineSlice.hpp",
        "text_input": "Geode/ui/TextInput.hpp",
        "scroll_layer": "Geode/ui/ScrollLayer.hpp",
        "loading_spinner": "Geode/ui/LoadingSpinner.hpp",
        "sprite_file": "Geode/cocos/sprite_nodes/CCSprite.h",
        "open_url": "Geode/utils/web.hpp",
        "mouse_x": "Geode/utils/cocos.hpp",
        "mouse_y": "Geode/utils/cocos.hpp",
        "set_mouse_position": "Geode/utils/cocos.hpp",
        "clipboard_read": "Geode/utils/general.hpp",
        "clipboard_write": "Geode/utils/general.hpp",
        "exit_game": "Geode/utils/general.hpp",
        "restart_game": "Geode/utils/general.hpp",
    }
    used_sdk_headers = {
        sdk_headers[node.func.attr]
        for function in functions for node in ast.walk(function)
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
        and isinstance(node.func.value, ast.Name) and node.func.value.id == "geodepy"
        and node.func.attr in sdk_headers
    }
    generated.extend("#include <" + header + ">" for header in sorted(used_sdk_headers))
    node_methods = {node.func.attr for function in functions for node in ast.walk(function)
                    if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
                    and node.func.attr in {"set_row_layout", "set_column_layout", "update_layout",
                                           "move_to_eased", "move_by_eased", "scale_to_eased", "fade_to_eased",
                                           "rotate_to_eased", "rotate_by_eased", "tint_to_eased",
                                           "fade_in", "fade_out"}}
    if node_methods & {"set_row_layout", "set_column_layout", "update_layout"}:
        generated.append("#include <Geode/ui/Layout.hpp>")
    if node_methods & {"move_to_eased", "move_by_eased", "scale_to_eased", "fade_to_eased",
                       "rotate_to_eased", "rotate_by_eased", "tint_to_eased", "fade_in", "fade_out"}:
        generated.extend(["#include <Geode/cocos/actions/CCActionEase.h>",
                          "#include <Geode/cocos/actions/CCActionInterval.h>"])
    if any(isinstance(node, ast.Call) and (_is_geodepy_call(node, "web_get") or _is_geodepy_call(node, "web_request")
                                               or _is_geodepy_call(node, "web_request_ex") or _is_geodepy_call(node, "cancel_web_request"))
           for function in functions for node in ast.walk(function)):
        generated.extend(["#include <Geode/utils/web.hpp>", "#include <Geode/utils/async.hpp>"])
    if any(isinstance(node, ast.Call) and _is_geodepy_call(node, "web_request_ex")
           for function in functions for node in ast.walk(function)):
        generated.extend(["#include <asp/time/Duration.hpp>", "#include <unordered_map>"])
    if any(isinstance(node, ast.Call) and _is_geodepy_call(node, "confirm")
           for function in functions for node in ast.walk(function)):
        generated.append("#include <Geode/ui/Popup.hpp>")
    if any(isinstance(node, ast.Call) and _is_geodepy_call(node, "markdown_popup")
           for function in functions for node in ast.walk(function)):
        generated.append("#include <Geode/ui/MDPopup.hpp>")
    if any(isinstance(node, ast.Call) and _is_geodepy_call(node, "pick_file")
           for function in functions for node in ast.walk(function)):
        generated.extend(["#include <Geode/utils/file.hpp>", "#include <Geode/utils/async.hpp>"])
    if keyboard_handlers:
        generated.append("#include <Geode/utils/Keyboard.hpp>")
    if game_event_handlers:
        generated.append("#include <Geode/loader/GameEvent.hpp>")
    if scene_change_handlers:
        generated.append("#include <Geode/ui/SceneEvent.hpp>")
    if game_menu_calls:
        generated.append("#include <Geode/binding/MenuLayer.hpp>")
    navigation_headers = {
        "ModsLayer": "Geode/ui/GeodeUI.hpp",
        "GJGarageLayer": "Geode/binding/GJGarageLayer.hpp",
        "CreatorLayer": "Geode/binding/CreatorLayer.hpp",
        "SecretLayer": "Geode/binding/SecretLayer.hpp",
        "SecretRewardsLayer": "Geode/binding/SecretRewardsLayer.hpp",
        "GauntletSelectLayer": "Geode/binding/GauntletSelectLayer.hpp",
        "LevelSelectLayer": "Geode/binding/LevelSelectLayer.hpp",
        "LevelSearchLayer": "Geode/binding/LevelSearchLayer.hpp",
        "RewardsPage": "Geode/binding/RewardsPage.hpp",
        "ChallengesPage": "Geode/binding/ChallengesPage.hpp",
        "MoreOptionsLayer": "Geode/binding/MoreOptionsLayer.hpp",
        "OptionsLayer": "Geode/binding/OptionsLayer.hpp",
        "AccountLayer": "Geode/binding/AccountLayer.hpp",
        "AchievementsLayer": "Geode/binding/AchievementsLayer.hpp",
    }
    for target in sorted(page_navigation_targets):
        header = navigation_headers.get(target)
        if header:
            generated.append("#include <" + header + ">")
    generated.extend(["using namespace geode::prelude;", ""])
    if uses_servers:
        generated.extend([
            "#include <Geode/binding/GManager.hpp>",
            "#include <Geode/binding/MusicDownloadManager.hpp>",
            "#include <Geode/binding/CCHttpClient.hpp>",
        ])
    if any(isinstance(node, ast.Call) and _is_geodepy_call(node, "web_request_ex")
           for function in functions for node in ast.walk(function)):
        generated.append("static std::unordered_map<std::string, geode::async::TaskHolder<geode::utils::web::WebResponse>> gpyWebTasks;")
    if any(isinstance(node, ast.Call) and _is_geodepy_call(node, "pick_file")
           for function in functions for node in ast.walk(function)):
        generated.append("static geode::async::TaskHolder<geode::utils::file::PickResult> gpyFilePickerTask;")
    if keyboard_handlers:
        generated.append("static geode::ListenerHandle gpyKeyboardListener;")
    if scene_change_handlers:
        generated.append("static geode::ListenerHandle gpySceneChangeListener;")
    if page_handlers:
        generated.extend(["static void gpy_open_page(const std::string& id);",
                          "static void gpy_close_page(const std::string& id);", ""])
    source_map = []
    def append_mapped(line: str, pyline: int | None = None):
        cpp_line = len(generated) + 1
        generated.append(line)
        if pyline is not None:
            source_map.append({"cpp_line": cpp_line, "python_file": filename, "python_line": pyline})
    for native, pyline in global_cpp:
        for native_line in native.splitlines() or [""]:
            append_mapped(native_line, pyline)

    helper_types = {"str": "std::string", "int": "long long", "float": "double",
                    "double": "double", "bool": "bool"}
    helper_signatures = {}
    for helper in helper_functions:
        parameters = []
        for argument in helper.args.args:
            annotation = argument.annotation
            if not isinstance(annotation, ast.Name) or annotation.id not in helper_types:
                raise GeodePyError("Native helper annotations must be str, int, float, double or bool.",
                                   filename=filename, line=helper.lineno, code="GPY1012")
            parameters.append((argument.arg, helper_types[annotation.id]))
        return_type = "void"
        if helper.returns is not None:
            if isinstance(helper.returns, ast.Constant) and helper.returns.value is None:
                return_type = "void"
            elif isinstance(helper.returns, ast.Name) and helper.returns.id in helper_types:
                return_type = helper_types[helper.returns.id]
            else:
                raise GeodePyError("Native helper return annotations must be str, int, float, double, bool or None.",
                                   filename=filename, line=helper.lineno, code="GPY1012")
        helper_signatures[helper.name] = (parameters, return_type)
    for helper in helper_functions:
        parameters, return_type = helper_signatures[helper.name]
        signature = ", ".join(cpp_type + " " + name for name, cpp_type in parameters)
        append_mapped("static " + return_type + " " + helper.name + "(" + signature + ");", helper.lineno)
    for helper in helper_functions:
        parameters, return_type = helper_signatures[helper.name]
        signature = ", ".join(cpp_type + " " + name for name, cpp_type in parameters)
        append_mapped("static " + return_type + " " + helper.name + "(" + signature + ") {", helper.lineno)
        for line in compile_function_body(helper, filename, base_indent=1,
                                          parameters=tuple(parameters), return_type=return_type,
                                          known_functions=frozenset(helper_signatures)):
            append_mapped(line, helper.lineno)
        append_mapped("}", helper.lineno)
    for handler in text_change_handlers:
        callback_name = "gpy_text_change_" + re.sub(r"[^A-Za-z0-9_]", "_", handler.name)
        append_mapped("static void " + callback_name + "(std::string const& value);", handler.lineno)
    for handler in select_handlers:
        callback_name = "gpy_select_change_" + re.sub(r"[^A-Za-z0-9_]", "_", handler.name)
        append_mapped("static void " + callback_name + "(std::string const& value, size_t index);", handler.lineno)
    for handler in slider_handlers:
        callback_name = "gpy_slider_change_" + re.sub(r"[^A-Za-z0-9_]", "_", handler.name)
        append_mapped("static void " + callback_name + "(double value);", handler.lineno)
    for handler in button_handlers:
        callback_name = "gpy_button_" + re.sub(r"[^A-Za-z0-9_]", "_", handler.name)
        append_mapped("static void " + callback_name + "();", handler.lineno)
    for handler in web_response_handlers:
        callback_name = "gpy_web_response_" + re.sub(r"[^A-Za-z0-9_]", "_", handler.name)
        append_mapped("static void " + callback_name + "(std::string body, int status);", handler.lineno)
    for handler in web_request_handlers:
        callback_name = "gpy_web_request_" + re.sub(r"[^A-Za-z0-9_]", "_", handler.name)
        append_mapped("static std::string " + callback_name + "(std::string " + handler.args.args[0].arg + ");", handler.lineno)
    for handler in text_change_handlers:
        callback_name = "gpy_text_change_" + re.sub(r"[^A-Za-z0-9_]", "_", handler.name)
        append_mapped("static void " + callback_name + "(std::string const& value) {", handler.lineno)
        for line in compile_function_body(handler, filename, base_indent=1,
                                          parameters=((handler.args.args[0].arg, "std::string"),),
                                          known_functions=frozenset(helper_signatures)):
            append_mapped(line, handler.lineno)
        append_mapped("}")
    for handler in select_handlers:
        callback_name = "gpy_select_change_" + re.sub(r"[^A-Za-z0-9_]", "_", handler.name)
        append_mapped("static void " + callback_name + "(std::string const& value, size_t index) {", handler.lineno)
        for line in compile_function_body(handler, filename, base_indent=1,
                                          parameters=((handler.args.args[0].arg, "std::string"),
                                                      (handler.args.args[1].arg, "size_t")),
                                          known_functions=frozenset(helper_signatures)):
            append_mapped(line, handler.lineno)
        append_mapped("}")
    for handler in slider_handlers:
        callback_name = "gpy_slider_change_" + re.sub(r"[^A-Za-z0-9_]", "_", handler.name)
        append_mapped("static void " + callback_name + "(double " + handler.args.args[0].arg + ") {", handler.lineno)
        for line in compile_function_body(handler, filename, base_indent=1,
                                          parameters=((handler.args.args[0].arg, "double"),),
                                          known_functions=frozenset(helper_signatures)):
            append_mapped(line, handler.lineno)
        append_mapped("}")
    for handler in button_handlers:
        callback_name = "gpy_button_" + re.sub(r"[^A-Za-z0-9_]", "_", handler.name)
        append_mapped("static void " + callback_name + "() {", handler.lineno)
        for line in compile_function_body(handler, filename, base_indent=1,
                                          known_functions=frozenset(helper_signatures)):
            append_mapped(line, handler.lineno)
        append_mapped("}")
    for handler in web_response_handlers:
        callback_name = "gpy_web_response_" + re.sub(r"[^A-Za-z0-9_]", "_", handler.name)
        append_mapped("static void " + callback_name + "(std::string body, int status) {", handler.lineno)
        for line in compile_function_body(handler, filename, base_indent=1,
                                          parameters=((handler.args.args[0].arg, "std::string"),
                                                      (handler.args.args[1].arg, "int")),
                                          known_functions=frozenset(helper_signatures)):
            append_mapped(line, handler.lineno)
        append_mapped("}")
    for handler in web_request_handlers:
        callback_name = "gpy_web_request_" + re.sub(r"[^A-Za-z0-9_]", "_", handler.name)
        append_mapped("static std::string " + callback_name + "(std::string " + handler.args.args[0].arg + ") {", handler.lineno)
        for line in compile_function_body(handler, filename, base_indent=1,
                                          parameters=((handler.args.args[0].arg, "std::string"),),
                                          return_type="std::string",
                                          known_functions=frozenset(helper_signatures)):
            append_mapped(line, handler.lineno)
        append_mapped("}")
    for handler in web_progress_handlers:
        callback_name = "gpy_web_progress_" + re.sub(r"[^A-Za-z0-9_]", "_", handler.name)
        append_mapped("static void " + callback_name + "(double download_percent, double upload_percent) {", handler.lineno)
        for line in compile_function_body(handler, filename, base_indent=1,
                                          parameters=((handler.args.args[0].arg, "double"),
                                                      (handler.args.args[1].arg, "double")),
                                          known_functions=frozenset(helper_signatures)):
            append_mapped(line, handler.lineno)
        append_mapped("}")
    for handler in confirm_handlers:
        callback_name = "gpy_confirm_" + re.sub(r"[^A-Za-z0-9_]", "_", handler.name)
        confirmed_arg = handler.args.args[0].arg
        append_mapped("static void " + callback_name + "(bool " + confirmed_arg + ") {", handler.lineno)
        for line in compile_function_body(handler, filename, base_indent=1,
                                          parameters=((confirmed_arg, "bool"),),
                                          known_functions=frozenset(helper_signatures)):
            append_mapped(line, handler.lineno)
        append_mapped("}")
    for handler in file_picked_handlers:
        callback_name = "gpy_file_picked_" + re.sub(r"[^A-Za-z0-9_]", "_", handler.name)
        path_arg = handler.args.args[0].arg
        selected_arg = handler.args.args[1].arg
        append_mapped("static void " + callback_name + "(std::string " + path_arg + ", bool " + selected_arg + ") {", handler.lineno)
        for line in compile_function_body(handler, filename, base_indent=1,
                                          parameters=((path_arg, "std::string"),
                                                      (selected_arg, "bool")),
                                          known_functions=frozenset(helper_signatures)):
            append_mapped(line, handler.lineno)
        append_mapped("}")
    for handler in keyboard_handlers:
        callback_name = "gpy_keyboard_" + re.sub(r"[^A-Za-z0-9_]", "_", handler.name)
        append_mapped("static void " + callback_name + "(int key, int action, int modifiers) {", handler.lineno)
        for line in compile_function_body(handler, filename, base_indent=1,
                                          parameters=((handler.args.args[0].arg, "int"),
                                                      (handler.args.args[1].arg, "int"),
                                                      (handler.args.args[2].arg, "int")),
                                          known_functions=frozenset(helper_signatures)):
            append_mapped(line, handler.lineno)
        append_mapped("}")
    for handler in text_focus_handlers:
        callback_name = "gpy_text_focus_" + re.sub(r"[^A-Za-z0-9_]", "_", handler.name)
        append_mapped("static void " + callback_name + "(bool focused) {", handler.lineno)
        for line in compile_function_body(handler, filename, base_indent=1,
                                          parameters=((handler.args.args[0].arg, "bool"),),
                                          known_functions=frozenset(helper_signatures)):
            append_mapped(line, handler.lineno)
        append_mapped("}")
    for handler in scene_change_handlers:
        callback_name = "gpy_scene_change_" + re.sub(r"[^A-Za-z0-9_]", "_", handler.name)
        append_mapped("static void " + callback_name + "() {", handler.lineno)
        for line in compile_function_body(handler, filename, base_indent=1,
                                          known_functions=frozenset(helper_signatures)):
            append_mapped(line, handler.lineno)
        append_mapped("}")
    if keyboard_handlers or scene_change_handlers:
        append_mapped("$on_mod(Loaded) {")
        if keyboard_handlers:
            append_mapped("    gpyKeyboardListener = geode::KeyboardInputEvent().listen([](geode::KeyboardInputData& data) {")
            for handler in keyboard_handlers:
                callback_name = "gpy_keyboard_" + re.sub(r"[^A-Za-z0-9_]", "_", handler.name)
                append_mapped("        " + callback_name + "(static_cast<int>(data.key), static_cast<int>(data.action), static_cast<int>(data.modifiers));")
            append_mapped("        return geode::ListenerResult::Propagate;")
            append_mapped("    });")
        if scene_change_handlers:
            append_mapped("    gpySceneChangeListener = geode::SceneEvent().listen([](cocos2d::CCScene* scene) {")
            append_mapped("        (void)scene;")
            for handler in scene_change_handlers:
                callback_name = "gpy_scene_change_" + re.sub(r"[^A-Za-z0-9_]", "_", handler.name)
                append_mapped("        " + callback_name + "();")
            append_mapped("        return geode::ListenerResult::Propagate;")
            append_mapped("    });")
        append_mapped("}")
    for function, event_type in game_event_handlers:
        append_mapped("$on_game(" + event_type + ") {", function.lineno)
        for line in compile_function_body(function, filename, base_indent=1,
                                          known_functions=frozenset(helper_signatures)):
            append_mapped(line, function.lineno)
        append_mapped("}", function.lineno)
    for ui_elements in ui_groups:
        append_mapped("")
        page_class = ui_elements[0]["page_layer_class"]
        page_layer_id = ui_elements[0]["page_layer_id"]
        page_hook = "GeodePy" + page_class
        failure_return = "return;" if page_class == "PauseLayer" else "return true;"
        append_mapped("class $modify(" + page_hook + ", " + page_class + ") {")
        if page_class == "PauseLayer":
            append_mapped("    void customSetup() {")
            append_mapped("        PauseLayer::customSetup();")
        else:
            append_mapped("    bool init() {")
            append_mapped("        if (!" + page_class + "::init()) return false;")
        if page_layer_id:
            append_mapped("        auto gpyPageLayer = this->getChildByIDRecursive(" + json.dumps(page_layer_id) + ");")
            append_mapped("        if (!gpyPageLayer) { log::warn(\"GeodePy: page-layer node ID '{}' was not found under {}; using the hooked layer\", " + json.dumps(page_layer_id) + ", " + json.dumps(page_class) + "); gpyPageLayer = this; }")
        else:
            append_mapped("        auto gpyPageLayer = static_cast<CCNode*>(this);")
        append_mapped("        auto gpyWinSize = CCDirector::sharedDirector()->getWinSize();")
        if any(element["parent"] == "center" for element in ui_elements):
            append_mapped("        auto gpyMenu = CCMenu::create();")
            append_mapped('        gpyMenu->setID("geodepy-menu");')
            append_mapped("        gpyMenu->setPosition(CCPointMake(gpyWinSize.width / 2.f, gpyWinSize.height / 2.f));")
            append_mapped("        gpyPageLayer->addChild(gpyMenu);")
        if any(element["parent"] == "main-menu" for element in ui_elements):
            append_mapped("        auto gpyMainMenu = CCMenu::create();")
            append_mapped('        gpyMainMenu->setID("geodepy-main-menu");')
            append_mapped("        gpyMainMenu->setPosition(CCPointMake(gpyWinSize.width / 2.f, gpyWinSize.height / 2.f));")
            append_mapped("        gpyPageLayer->addChild(gpyMainMenu);")
        for index, element in enumerate(ui_elements):
            parent_var = "gpyParent" + str(index)
            position_var = "gpyPosition" + str(index)
            if element["parent"] == "center":
                append_mapped("        auto " + parent_var + " = static_cast<CCNode*>(gpyMenu);", element["line"])
            elif element["parent"] == "main-menu":
                append_mapped("        auto " + parent_var + " = static_cast<CCNode*>(gpyMainMenu);", element["line"])
            elif element["parent"] == "bottom-menu":
                append_mapped('        auto ' + parent_var + ' = gpyPageLayer->getChildByIDRecursive("bottom-menu");', element["line"])
            else:
                append_mapped("        auto " + parent_var + " = gpyPageLayer->getChildByIDRecursive(" + json.dumps(element["parent_id"]) + ");", element["line"])
            if element["parent"] in {"bottom-menu", "custom"}:
                missing_id = "bottom-menu" if element["parent"] == "bottom-menu" else element["parent_id"]
                append_mapped("        if (!" + parent_var + ") { log::error(\"GeodePy: parent node ID '{}' was not found under page layer '{}'\", " + json.dumps(missing_id) + ", " + json.dumps(page_layer_id or page_class) + "); " + failure_return + " }")
            else:
                append_mapped("        if (!" + parent_var + ") { log::error(\"GeodePy: generated menu parent is missing\"); " + failure_return + " }")
            if element["relative"]:
                if element["parent"] == "center":
                    px = _cpp_number(element["x"]) + " * gpyWinSize.width - gpyWinSize.width / 2.f"
                    py = _cpp_number(element["y"]) + " * gpyWinSize.height - gpyWinSize.height / 2.f"
                elif element["parent"] == "main-menu":
                    px = _cpp_number(element["x"]) + " * gpyWinSize.width - gpyWinSize.width / 2.f"
                    py = _cpp_number(element["y"]) + " * gpyWinSize.height - gpyWinSize.height / 2.f"
                else:
                    append_mapped("        auto gpyParentSize" + str(index) + " = " + parent_var + "->getContentSize();")
                    px = _cpp_number(element["x"]) + " * gpyParentSize" + str(index) + ".width - gpyParentSize" + str(index) + ".width / 2.f"
                    py = _cpp_number(element["y"]) + " * gpyParentSize" + str(index) + ".height - gpyParentSize" + str(index) + ".height / 2.f"
            else:
                px, py = _cpp_number(element["x"]), _cpp_number(element["y"])
                # Center and main-menu parents are CCMenu overlays positioned at screen center.
                # Their child coordinates are therefore already center-relative.
            append_mapped("        auto " + position_var + " = CCPointMake(" + px + ", " + py + ");")
            if element["kind"] == "info_button":
                callback_method = "gpy_click_" + re.sub(r"[^A-Za-z0-9_]", "_", element["callback"])
                append_mapped("            auto gpyInfoLabel = CCLabelBMFont::create(" + json.dumps(element["text"], ensure_ascii=True) + ', "bigFont.fnt");')
                append_mapped("            if (gpyInfoLabel) {")
                append_mapped("                gpyInfoLabel->setScale(0.42f);")
                append_mapped("                auto gpyInfoCircle = CircleButtonSprite::create(gpyInfoLabel, CircleBaseColor::Green, CircleBaseSize::MediumAlt);")
                append_mapped("                if (gpyInfoCircle) {")
                append_mapped("                    auto gpyInfoButton = CCMenuItemSpriteExtra::create(gpyInfoCircle, this, menu_selector(" + page_hook + "::" + callback_method + "));")
                if element["id"]:
                    append_mapped("                    gpyInfoButton->setID(" + json.dumps(element["id"]) + ");")
                if element["scale"] != 1:
                    append_mapped("                    gpyInfoButton->setScale(" + _cpp_number(element["scale"]) + ");")
                append_mapped("                    if (auto gpyButtonMenu = typeinfo_cast<CCMenu*>(" + parent_var + ")) {")
                append_mapped("                        gpyButtonMenu->addChild(gpyInfoButton);")
                append_mapped("                        gpyInfoButton->setPosition(" + position_var + ");")
                append_mapped("                        gpyButtonMenu->updateLayout();")
                append_mapped("                    } else { log::error(\"GeodePy: parent node for info_button is not a CCMenu\"); " + failure_return + " }")
                append_mapped("                }")
                append_mapped("            }")
            elif element["kind"] == "image_button":
                callback_method = "gpy_click_" + re.sub(r"[^A-Za-z0-9_]", "_", element["callback"])
                append_mapped("        auto gpyImageButtonIcon" + str(index) + " = CCSprite::create(" + _sprite_literal(element["text"]) + ");", element["line"])
                append_mapped("        if (gpyImageButtonIcon" + str(index) + ") {")
                append_mapped("            gpyImageButtonIcon" + str(index) + "->setScale(0.5f);")
                append_mapped("            auto gpyImageButtonSprite" + str(index) + " = CircleButtonSprite::create(gpyImageButtonIcon" + str(index) + ", CircleBaseColor::Green, CircleBaseSize::MediumAlt);")
                append_mapped("            if (gpyImageButtonSprite" + str(index) + ") {")
                append_mapped("                auto gpyImageButton" + str(index) + " = CCMenuItemSpriteExtra::create(gpyImageButtonSprite" + str(index) + ", this, menu_selector(" + page_hook + "::" + callback_method + "));")
                if element["id"]:
                    append_mapped("                gpyImageButton" + str(index) + "->setID(" + json.dumps(element["id"]) + ");")
                if element["scale"] != 1:
                    append_mapped("                gpyImageButton" + str(index) + "->setScale(" + _cpp_number(element["scale"]) + ");")
                append_mapped("                if (auto gpyButtonMenu = typeinfo_cast<CCMenu*>(" + parent_var + ")) {")
                append_mapped("                    gpyButtonMenu->addChild(gpyImageButton" + str(index) + ");")
                append_mapped("                    gpyImageButton" + str(index) + "->setPosition(" + position_var + ");")
                append_mapped("                    gpyButtonMenu->updateLayout();")
                append_mapped("                } else { log::error(\"GeodePy: parent node for image_button is not a CCMenu\"); " + failure_return + " }")
                append_mapped("            }")
                append_mapped("        }")
            elif element["kind"] == "button":
                callback_method = "gpy_click_" + re.sub(r"[^A-Za-z0-9_]", "_", element["callback"])
                append_mapped("        auto gpyButton" + str(index) + " = CCMenuItemSpriteExtra::create(")
                append_mapped("            ButtonSprite::create(" + json.dumps(element["text"], ensure_ascii=True) + "),")
                append_mapped("            this, menu_selector(" + page_hook + "::" + callback_method + "));", element["line"])
                if element["id"]:
                    append_mapped("        gpyButton" + str(index) + "->setID(" + json.dumps(element["id"]) + ");")
                if element["scale"] != 1:
                    append_mapped("        gpyButton" + str(index) + "->setScale(" + _cpp_number(element["scale"]) + ");")
                append_mapped("        " + parent_var + "->addChild(gpyButton" + str(index) + ");")
                append_mapped("        gpyButton" + str(index) + "->setPosition(" + position_var + ");")
            elif element["kind"] == "toggle":
                callback_method = "gpy_click_" + re.sub(r"[^A-Za-z0-9_]", "_", element["callback"])
                append_mapped('        auto gpyToggleOff' + str(index) + ' = CCSprite::createWithSpriteFrameName("GJ_checkOff_001.png");')
                append_mapped('        auto gpyToggleOn' + str(index) + ' = CCSprite::createWithSpriteFrameName("GJ_checkOn_001.png");')
                append_mapped("        auto gpyToggle" + str(index) + " = CCMenuItemToggler::create(gpyToggleOff" + str(index) + ", gpyToggleOn" + str(index) + ", this, menu_selector(" + page_hook + "::" + callback_method + "));", element["line"])
                append_mapped("        gpyToggle" + str(index) + "->toggle(" + ("true" if element["default"] else "false") + ");")
                if element["id"]:
                    append_mapped("        gpyToggle" + str(index) + "->setID(" + json.dumps(element["id"]) + ");")
                if element["scale"] != 1:
                    append_mapped("        gpyToggle" + str(index) + "->setScale(" + _cpp_number(element["scale"]) + ");")
                append_mapped("        " + parent_var + "->addChild(gpyToggle" + str(index) + ");")
                append_mapped("        auto gpyToggleWidth" + str(index) + " = gpyToggle" + str(index) + "->getContentSize().width * gpyToggle" + str(index) + "->getScaleX();")
                append_mapped("        auto gpyToggleLabel" + str(index) + " = CCLabelBMFont::create(" + json.dumps(element["text"], ensure_ascii=True) + ', "bigFont.fnt");')
                append_mapped("        " + parent_var + "->addChild(gpyToggleLabel" + str(index) + ");")
                append_mapped("        gpyToggleLabel" + str(index) + "->setAnchorPoint(CCPointMake(0.f, 0.5f));")
                append_mapped("        auto gpyToggleGap" + str(index) + " = 8.f;")
                append_mapped("        auto gpyToggleLabelWidth" + str(index) + " = gpyToggleLabel" + str(index) + "->getContentSize().width * gpyToggleLabel" + str(index) + "->getScaleX();")
                append_mapped("        auto gpyToggleGroupWidth" + str(index) + " = gpyToggleWidth" + str(index) + " + gpyToggleGap" + str(index) + " + gpyToggleLabelWidth" + str(index) + ";")
                append_mapped("        gpyToggle" + str(index) + "->setPosition(CCPointMake(" + position_var + ".x - gpyToggleGroupWidth" + str(index) + " / 2.f + gpyToggleWidth" + str(index) + " / 2.f, " + position_var + ".y));")
                append_mapped("        gpyToggleLabel" + str(index) + "->setPosition(CCPointMake(" + position_var + ".x - gpyToggleGroupWidth" + str(index) + " / 2.f + gpyToggleWidth" + str(index) + " + gpyToggleGap" + str(index) + ", " + position_var + ".y));")
            elif element["kind"] in {"sprite", "image_button"}:
                append_mapped("        auto gpySprite" + str(index) + " = CCSprite::create(" + _sprite_literal(element["text"]) + ");", element["line"])
                append_mapped("        if (gpySprite" + str(index) + ") {")
                if element["id"]:
                    append_mapped("            gpySprite" + str(index) + "->setID(" + json.dumps(element["id"]) + ");")
                if element["scale"] != 1:
                    append_mapped("            gpySprite" + str(index) + "->setScale(" + _cpp_number(element["scale"]) + ");")
                append_mapped("            gpySprite" + str(index) + "->setPosition(" + position_var + ");")
                append_mapped("            " + parent_var + "->addChild(gpySprite" + str(index) + ");")
                append_mapped("        }")
            else:
                append_mapped("        auto gpyLabel" + str(index) + " = CCLabelBMFont::create(" +
                    json.dumps(element["text"], ensure_ascii=True) + ', "bigFont.fnt");', element["line"])
                if element["id"]:
                    append_mapped("        gpyLabel" + str(index) + "->setID(" + json.dumps(element["id"]) + ");")
                if element["scale"] != 1:
                    append_mapped("        gpyLabel" + str(index) + "->setScale(" + _cpp_number(element["scale"]) + ");")
                append_mapped("        " + parent_var + "->addChild(gpyLabel" + str(index) + ");")
                append_mapped("        gpyLabel" + str(index) + "->setPosition(" + position_var + ");")
        if page_class != "PauseLayer":
            append_mapped("        return true;")
        append_mapped("    }")
        for callback_name, callback in callbacks.items():
            method = "gpy_click_" + re.sub(r"[^A-Za-z0-9_]", "_", callback_name)
            append_mapped("    void " + method + "(CCObject*) {")
            for line in _callback_body(callback, filename, node_id_aliases):
                append_mapped(line, callback.lineno)
            append_mapped("    }")
        append_mapped("};")
        append_mapped("")


    for function, page_id, elements in page_handlers:
        page_class = "GeodePyPage_" + re.sub(r"[^A-Za-z0-9_]", "_", page_id)
        page_node_id = "geodepy-" + re.sub(r"[^A-Za-z0-9_-]", "-", metadata["id"]) + "-page-" + page_id
        append_mapped("")
        append_mapped("class " + page_class + " : public CCLayer {")
        append_mapped("public:")
        append_mapped("    bool init() override {")
        append_mapped("        if (!CCLayer::init()) return false;")
        append_mapped("        this->setID(" + json.dumps(page_node_id) + ");")
        append_mapped("        auto gpyWinSize = CCDirector::sharedDirector()->getWinSize();")
        if any(element["parent"] == "center" for element in elements):
            append_mapped("        auto gpyMenu = CCMenu::create();")
            append_mapped('        gpyMenu->setID("geodepy-page-menu");')
            append_mapped("        gpyMenu->setPosition(CCPointMake(gpyWinSize.width / 2.f, gpyWinSize.height / 2.f));")
            append_mapped("        this->addChild(gpyMenu);")
        if any(element["parent"] == "main-menu" for element in elements):
            append_mapped("        auto gpyMainMenu = CCMenu::create();")
            append_mapped('        gpyMainMenu->setID("geodepy-page-main-menu");')
            append_mapped("        gpyMainMenu->setPosition(CCPointMake(gpyWinSize.width / 2.f, gpyWinSize.height / 2.f));")
            append_mapped("        this->addChild(gpyMainMenu);")
        for index, element in enumerate(elements):
            parent_var = "gpyPageParent" + str(index)
            position_var = "gpyPagePosition" + str(index)
            parent_menu = "gpyMenu" if element["parent"] == "center" else "gpyMainMenu"
            append_mapped("        auto " + parent_var + " = static_cast<CCNode*>(" + parent_menu + ");", element["line"])
            if element["relative"]:
                px = _cpp_number(element["x"]) + " * gpyWinSize.width - gpyWinSize.width / 2.f"
                py = _cpp_number(element["y"]) + " * gpyWinSize.height - gpyWinSize.height / 2.f"
            else:
                px, py = _cpp_number(element["x"]), _cpp_number(element["y"])
            append_mapped("        auto " + position_var + " = CCPointMake(" + px + ", " + py + ");")
            if element["kind"] == "label":
                append_mapped("        auto gpyPageLabel" + str(index) + " = CCLabelBMFont::create(" + json.dumps(element["text"]) + ', "bigFont.fnt");')
                if element["id"]:
                    append_mapped("        gpyPageLabel" + str(index) + "->setID(" + json.dumps(element["id"]) + ");")
                append_mapped("        " + parent_var + "->addChild(gpyPageLabel" + str(index) + ");")
                append_mapped("        gpyPageLabel" + str(index) + "->setPosition(" + position_var + ");")
                if element["scale"] != 1:
                    append_mapped("        gpyPageLabel" + str(index) + "->setScale(" + _cpp_number(element["scale"]) + ");")
            elif element["kind"] in {"button", "info_button", "image_button"}:
                callback_method = "gpy_click_" + re.sub(r"[^A-Za-z0-9_]", "_", element["callback"])
                if element["kind"] == "image_button":
                    append_mapped("        auto gpyPageButtonSprite" + str(index) + " = CCSprite::create(" + _sprite_literal(element["text"]) + ");")
                elif element["kind"] == "info_button":
                    append_mapped("        auto gpyPageButtonLabel" + str(index) + " = CCLabelBMFont::create(" + json.dumps(element["text"]) + ', "bigFont.fnt");')
                    append_mapped("        auto gpyPageButtonSprite" + str(index) + " = CircleButtonSprite::create(gpyPageButtonLabel" + str(index) + ", CircleBaseColor::Green, CircleBaseSize::MediumAlt);")
                else:
                    append_mapped("        auto gpyPageButtonSprite" + str(index) + " = ButtonSprite::create(" + json.dumps(element["text"]) + ");")
                append_mapped("        if (!gpyPageButtonSprite" + str(index) + ") return false;")
                append_mapped("        auto gpyPageButton" + str(index) + " = CCMenuItemSpriteExtra::create(gpyPageButtonSprite" + str(index) + ", this, menu_selector(" + page_class + "::" + callback_method + "));")
                if element["id"]:
                    append_mapped("        gpyPageButton" + str(index) + "->setID(" + json.dumps(element["id"]) + ");")
                if element["scale"] != 1:
                    append_mapped("        gpyPageButton" + str(index) + "->setScale(" + _cpp_number(element["scale"]) + ");")
                append_mapped("        " + parent_var + "->addChild(gpyPageButton" + str(index) + ");")
                append_mapped("        gpyPageButton" + str(index) + "->setPosition(" + position_var + ");")
            elif element["kind"] == "toggle":
                callback_method = "gpy_click_" + re.sub(r"[^A-Za-z0-9_]", "_", element["callback"])
                append_mapped('        auto gpyPageToggleOff' + str(index) + ' = CCSprite::createWithSpriteFrameName("GJ_checkOff_001.png");')
                append_mapped('        auto gpyPageToggleOn' + str(index) + ' = CCSprite::createWithSpriteFrameName("GJ_checkOn_001.png");')
                append_mapped("        auto gpyPageToggle" + str(index) + " = CCMenuItemToggler::create(gpyPageToggleOff" + str(index) + ", gpyPageToggleOn" + str(index) + ", this, menu_selector(" + page_class + "::" + callback_method + "));")
                append_mapped("        gpyPageToggle" + str(index) + "->toggle(" + ("true" if element["default"] else "false") + ");")
                if element["id"]:
                    append_mapped("        gpyPageToggle" + str(index) + "->setID(" + json.dumps(element["id"]) + ");")
                append_mapped("        " + parent_var + "->addChild(gpyPageToggle" + str(index) + ");")
                append_mapped("        gpyPageToggle" + str(index) + "->setPosition(CCPointMake(" + position_var + ".x - 45.f, " + position_var + ".y));")
                append_mapped("        auto gpyPageToggleLabel" + str(index) + " = CCLabelBMFont::create(" + json.dumps(element["text"]) + ', "bigFont.fnt");')
                append_mapped("        if (gpyPageToggleLabel" + str(index) + ") {")
                append_mapped("            gpyPageToggleLabel" + str(index) + "->setAnchorPoint(CCPointMake(0.f, 0.5f));")
                append_mapped("            gpyPageToggleLabel" + str(index) + "->setPosition(CCPointMake(" + position_var + ".x - 25.f, " + position_var + ".y));")
                append_mapped("            " + parent_var + "->addChild(gpyPageToggleLabel" + str(index) + ");")
                append_mapped("        }")
            elif element["kind"] == "sprite":
                append_mapped("        auto gpyPageSprite" + str(index) + " = CCSprite::create(" + _sprite_literal(element["text"]) + ");")
                if element["id"]:
                    append_mapped("        gpyPageSprite" + str(index) + "->setID(" + json.dumps(element["id"]) + ");")
                append_mapped("        " + parent_var + "->addChild(gpyPageSprite" + str(index) + ");")
                append_mapped("        gpyPageSprite" + str(index) + "->setPosition(" + position_var + ");")
        append_mapped("        return true;")
        append_mapped("    }")
        append_mapped("    CREATE_FUNC(" + page_class + ");")
        for callback_name, callback in callbacks.items():
            method = "gpy_click_" + re.sub(r"[^A-Za-z0-9_]", "_", callback_name)
            append_mapped("    void " + method + "(CCObject*) {")
            for line in _callback_body(callback, filename, node_id_aliases):
                append_mapped(line, callback.lineno)
            append_mapped("    }")
        append_mapped("};")
    if page_handlers:
        append_mapped("")
        append_mapped("static void gpy_open_page(const std::string& id) {")
        append_mapped("    auto scene = CCDirector::sharedDirector()->getRunningScene();")
        append_mapped("    if (!scene) return;")
        for index, (_, page_id, _) in enumerate(page_handlers):
            prefix = "if" if index == 0 else "else if"
            page_class = "GeodePyPage_" + re.sub(r"[^A-Za-z0-9_]", "_", page_id)
            node_id = "geodepy-" + re.sub(r"[^A-Za-z0-9_-]", "-", metadata["id"]) + "-page-" + page_id
            append_mapped("    " + prefix + " (id == " + json.dumps(page_id) + ") {")
            append_mapped("        if (auto existing = scene->getChildByIDRecursive(" + json.dumps(node_id) + ")) { existing->setVisible(true); return; }")
            append_mapped("        if (auto page = " + page_class + "::create()) scene->addChild(page, 1000);")
            append_mapped("    }")
        append_mapped("}")
        append_mapped("static void gpy_close_page(const std::string& id) {")
        append_mapped("    auto scene = CCDirector::sharedDirector()->getRunningScene();")
        append_mapped("    if (!scene) return;")
        for index, (_, page_id, _) in enumerate(page_handlers):
            prefix = "if" if index == 0 else "else if"
            node_id = "geodepy-page-" + page_id
            append_mapped("    " + prefix + " (id == " + json.dumps(page_id) + ") {")
            append_mapped("        if (auto page = scene->getChildByIDRecursive(" + json.dumps(node_id) + ")) page->removeFromParentAndCleanup(true);")
            append_mapped("    }")
        append_mapped("}")

    hook_groups: dict[str, list[tuple[ast.FunctionDef, dict[str, Any]]]] = {}
    for function, spec in hook_handlers:
        hook_groups.setdefault(spec["class_name"], []).append((function, spec))
    for class_name, class_hooks in hook_groups.items():
        append_mapped("")
        append_mapped(f"class $modify(GeodePy{class_name}Hooks, {class_name}) {{")
        for function, spec in class_hooks:
            method_name = spec["method_name"]
            parameters = tuple((argument.arg, cpp_type)
                               for argument, cpp_type in zip(function.args.args, spec["parameters"]))
            signature_args = ", ".join(cpp_type + " " + argument.arg
                                       for argument, cpp_type in zip(function.args.args, spec["parameters"]))
            qualifier = " const" if spec["const_method"] else ""
            append_mapped(f"    {spec['returns']} {method_name}({signature_args}){qualifier} {{", function.lineno)
            if spec["call_original"]:
                original_args = ", ".join(argument.arg for argument in function.args.args)
                if spec["returns"] == "void":
                    append_mapped(f"        {class_name}::{method_name}({original_args});")
                else:
                    append_mapped(f"        auto gpyOriginalResult = {class_name}::{method_name}({original_args});")
            for line in compile_function_body(function, filename, base_indent=2,
                                              parameters=parameters, return_type=spec["returns"],
                                              node_id_aliases=node_id_aliases, known_functions=frozenset(helper_signatures)):
                append_mapped(line, function.lineno)
            if spec["returns"] != "void":
                append_mapped("        return gpyOriginalResult;")
            append_mapped("    }")
        append_mapped("};")
        append_mapped("")
    append_mapped("$on_mod(Loaded) {")
    for line in compile_function_body(load_handlers[0], filename, base_indent=1,
                                      node_id_aliases=node_id_aliases, known_functions=frozenset(helper_signatures)):
        append_mapped(line, load_handlers[0].lineno)
    if web_request_handlers:
        append_mapped("    gpyWebRequestListener = web::WebRequestInterceptEvent().listen([](std::string_view eventID, web::WebRequest& request) {")
        append_mapped("        (void)eventID;")
        handler_name = "gpy_web_request_" + re.sub(r"[^A-Za-z0-9_]", "_", web_request_handlers[0].name)
        append_mapped("        auto currentURLView = request.getUrl();")
        append_mapped("        std::string currentURL(currentURLView.data(), currentURLView.size());")
        append_mapped("        auto rewrittenURL = " + handler_name + "(currentURL);")
        append_mapped("        if (rewrittenURL != currentURL) request.url(rewrittenURL);")
        append_mapped("        return ListenerResult::Propagate;")
        append_mapped("    }, Priority::Stub);")
    if imgui_handlers:
        append_mapped("    ImGuiCocos::get().setup([] {}).draw([] {")
        for handler in imgui_handlers:
            for line in compile_function_body(handler, filename, base_indent=2,
                                              node_id_aliases=node_id_aliases, known_functions=frozenset(helper_signatures)):
                append_mapped(line, handler.lineno)
        append_mapped("    });")
    append_mapped("}")
    if keybind_handlers:
        append_mapped("$on_game(Loaded) {")
        for function, setting_id, trigger, allow_repeat, parameters in keybind_handlers:
            append_mapped("    listenForKeybindSettingPresses(" + json.dumps(setting_id) + ", [](Keybind const& keybind, bool down, bool repeat, double timestamp) {")
            event_condition = {"press": "down", "release": "!down", "both": "true"}[trigger]
            repeat_condition = "true" if allow_repeat else "!repeat"
            append_mapped("        if (" + event_condition + " && " + repeat_condition + ") {")
            for line in compile_function_body(function, filename, base_indent=3, parameters=parameters,
                                              node_id_aliases=node_id_aliases, known_functions=frozenset(helper_signatures)):
                append_mapped(line, function.lineno)
            append_mapped("        }")
            append_mapped("    });")
        append_mapped("}")
    append_mapped("")
    return {"metadata": metadata, "dependencies": dependencies, "includes": includes,
        "ui": all_ui_elements, "page_ui": [element for _, _, elements in page_handlers for element in elements], "pages": [page_id for _, page_id, _ in page_handlers],
        "imgui": bool(imgui_handlers), "cpp": "\n".join(generated), "source_map": source_map}


def _load_project_python_modules(project: Path, entrypoint: Path) -> dict[str, str]:
    """Load only Python modules explicitly imported from the project's src/ directory."""
    src_root = (project / "src").resolve()
    loaded: dict[str, str] = {}
    visiting: set[str] = set()

    def visit(module_name: str, import_node: ast.ImportFrom, importing_file: Path):
        if not module_name.startswith("src.") or import_node.level != 0:
            raise GeodePyError("Project modules must be imported with 'from src.package.module import function'.",
                               filename=str(importing_file), line=import_node.lineno, code="GPY1009")
        relative = Path(*module_name.split(".")[1:]).with_suffix(".py")
        module_path = (src_root / relative).resolve()
        if src_root not in module_path.parents or not module_path.is_file():
            raise GeodePyError(f"Imported project module not found: {module_name} ({relative.as_posix()})",
                               filename=str(importing_file), line=import_node.lineno, code="GPY1013")
        if module_name in loaded or module_name in visiting:
            return
        visiting.add(module_name)
        module_source = module_path.read_text(encoding="utf-8-sig")
        try:
            module_tree = ast.parse(module_source, filename=str(module_path))
        except SyntaxError as error:
            raise GeodePyError(error.msg, filename=str(module_path), line=error.lineno, code="GPY0001") from error
        for node in module_tree.body:
            if isinstance(node, ast.ImportFrom) and (node.module or "").startswith("src."):
                visit(node.module, node, module_path)
            elif isinstance(node, ast.Import) and any(alias.name != "geodepy" for alias in node.names):
                raise GeodePyError("Only 'import geodepy' is supported in src/ modules.",
                                   filename=str(module_path), line=node.lineno, code="GPY1009")
        visiting.remove(module_name)
        loaded[module_name] = module_source

    root_source = entrypoint.read_text(encoding="utf-8-sig")
    try:
        root_tree = ast.parse(root_source, filename=str(entrypoint))
    except SyntaxError as error:
        raise GeodePyError(error.msg, filename=str(entrypoint), line=error.lineno, code="GPY0001") from error
    for node in root_tree.body:
        if isinstance(node, ast.ImportFrom) and (node.module or "").startswith("src."):
            visit(node.module, node, entrypoint)
    return loaded


def resolve_project_dependencies(project_path: str | Path, python_file: str = "main.py") -> list[ResolvedDependency]:
    """Resolve declared dependencies and inspect their linked source repositories."""
    project = Path(project_path).resolve()
    source_path = (project / python_file).resolve()
    if not source_path.is_file() or project not in source_path.parents:
        raise GeodePyError(f"Python source file not found inside project: {python_file}", filename=str(project), code="GPY2002")
    modules = _load_project_python_modules(project, source_path)
    result = compile_source(source_path.read_text(encoding="utf-8-sig"), filename=source_path.name,
                            additional_sources=modules)
    specs = [DependencySpec(item["id"], item["version"], item["required"])
             for item in result["dependencies"]]
    return DependencyResolver(project / ".geodepy" / "dependencies").resolve_all(specs)


def compile_project(project_path: str | Path, python_file: str = "main.py",
                    resolved_dependencies: list[ResolvedDependency] | None = None) -> Path:
    project = Path(project_path).resolve()
    if not project.is_dir():
        raise GeodePyError(f"Project directory does not exist: {project}")
    for required in ("mod.json", "CMakeLists.txt"):
        if not (project / required).is_file():
            raise GeodePyError(f"Missing {required}. Start with a project created by the Geode CLI.", filename=str(project), code="GPY2001")
    source_path = (project / python_file).resolve()
    if not source_path.is_file() or project not in source_path.parents:
        raise GeodePyError(f"Python source file not found inside project: {python_file}", filename=str(project), code="GPY2002")
    modules = _load_project_python_modules(project, source_path)
    result = compile_source(source_path.read_text(encoding="utf-8-sig"), filename=source_path.name,
                            additional_sources=modules)
    resources_root = (project / "resources").resolve()
    image_assets: list[tuple[str, int | None]] = []
    for element in [*result["ui"], *result.get("page_ui", [])]:
        if element["kind"] in {"sprite", "image_button"}:
            image_assets.append((element["text"], element["line"]))
    for module_name, module_source in {"main": source_path.read_text(encoding="utf-8-sig"), **modules}.items():
        try:
            module_tree = ast.parse(module_source, filename=module_name)
        except SyntaxError:
            continue
        for call in ast.walk(module_tree):
            if (isinstance(call, ast.Call) and isinstance(call.func, ast.Attribute)
                    and isinstance(call.func.value, ast.Name) and call.func.value.id == "geodepy"
                    and call.func.attr == "sprite_file" and len(call.args) == 1
                    and isinstance(call.args[0], ast.Constant) and isinstance(call.args[0].value, str)):
                image_assets.append((call.args[0].value, getattr(call, "lineno", None)))
    registered_sprites: list[str] = []
    for image_path, line in image_assets:
        relative = image_path.removeprefix("resources/")
        asset = (resources_root / relative).resolve()
        if resources_root not in asset.parents or not asset.is_file() or asset.suffix.lower() != ".png":
            raise GeodePyError(
                f"Sprite resource not found or unsupported (PNG required): resources/{relative}",
                filename=source_path.name, line=line, code="GPY1107")
        registered_sprites.append("resources/" + relative.replace("\\\\", "/"))
    if resolved_dependencies:
        for resolved in resolved_dependencies:
            for header in resolved.discovered_headers:
                include = f"{resolved.id}/{header}"
                if include not in result["includes"]:
                    result["includes"].append(include)
                    result["cpp"] = result["cpp"].replace(
                        '#include "geodepy_node_ids.hpp"',
                        '#include "geodepy_node_ids.hpp"\n#include <' + include + '>', 1)
                    for mapping in result["source_map"]:
                        if mapping["cpp_line"] > 4:
                            mapping["cpp_line"] += 1
    if result.get("imgui"):
        cmake_path = project / "CMakeLists.txt"
        cmake_text = cmake_path.read_text(encoding="utf-8")
        marker = "# GeodePy ImGui integration (gd-imgui-cocos)"
        setup_line = "setup_geode_mod(${PROJECT_NAME})"
        if setup_line not in cmake_text:
            raise GeodePyError(
                "ImGui support needs setup_geode_mod(${PROJECT_NAME}) in CMakeLists.txt.",
                filename=str(cmake_path), code="GPY2010")
        imgui_cmake = (
            marker + "\n"
            + 'set(GEODEPY_IMGUI_COCOS_COMMIT "934958c68b1f050a8976d893584fa71368c1df1f" CACHE STRING "Pinned gd-imgui-cocos commit")\n'
            + 'set(GEODEPY_IMGUI_VERSION "v1.92.4" CACHE STRING "Dear ImGui version used by GeodePy")\n'
            + 'set(IMGUI_VERSION "${GEODEPY_IMGUI_VERSION}")\n'
            + 'CPMAddPackage("gh:matcool/gd-imgui-cocos#${GEODEPY_IMGUI_COCOS_COMMIT}")\n'
            + 'target_link_libraries(${PROJECT_NAME} imgui-cocos)\n\n'
        )
        if marker in cmake_text:
            managed_start = cmake_text.index(marker)
            managed_end = cmake_text.find(setup_line, managed_start)
            if managed_end < 0:
                raise GeodePyError(
                    "The existing GeodePy ImGui CMake block is missing setup_geode_mod(...).",
                    filename=str(cmake_path), code="GPY2010")
            cmake_text = cmake_text[:managed_start] + imgui_cmake + cmake_text[managed_end:]
        else:
            cmake_text = cmake_text.replace(setup_line, imgui_cmake + setup_line, 1)
        _write_if_changed(cmake_path, cmake_text)
    manifest_path = project / "mod.json"
    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8-sig"))
    except (OSError, json.JSONDecodeError) as error:
        raise GeodePyError(f"Could not read mod.json: {error}", filename=str(manifest_path), code="GPY2003") from error
    if not isinstance(manifest, dict):
        raise GeodePyError("mod.json root must be an object.", filename=str(manifest_path), code="GPY2003")
    icon_path = result["metadata"].get("icon")
    if icon_path is not None:
        if not isinstance(icon_path, str) or icon_path.startswith("/") or "\\" in icon_path or any(part == ".." for part in icon_path.split("/")):
            raise GeodePyError("geodepy.icon must be a relative path such as 'resources/icon.png'.", filename=source_path.name, code="GPY2012")
        icon_source = (project / icon_path).resolve()
        if resources_root not in icon_source.parents or not icon_source.is_file() or icon_source.suffix.lower() != ".png":
            raise GeodePyError("Mod icon must point to an existing PNG inside resources/.", filename=source_path.name, code="GPY2012")
        import shutil
        shutil.copy2(icon_source, project / "logo.png")
    for key, value in result["metadata"].items():
        if key == "icon" or value is None:
            continue
        if key == "settings" and isinstance(value, list):
            # Python authoring uses a convenient list with an explicit "id"
            # field; Geode's mod.json schema requires an object keyed by ID.
            settings_object = {}
            for index, setting in enumerate(value):
                if not isinstance(setting, dict):
                    raise GeodePyError(
                        f"Setting at index {index} must be an object.",
                        filename=str(source_path), code="GPY2011")
                setting_id = setting.get("id")
                if not isinstance(setting_id, str) or not setting_id.strip():
                    raise GeodePyError(
                        f"Setting at index {index} needs a non-empty string 'id'.",
                        filename=str(source_path), code="GPY2011")
                if setting_id in settings_object:
                    raise GeodePyError(
                        f"Duplicate setting ID {setting_id!r}.",
                        filename=str(source_path), code="GPY2011")
                settings_object[setting_id] = {
                    key: item for key, item in setting.items() if key != "id"
                }
            manifest[key] = settings_object
        else:
            manifest[key] = value
    resource_config = manifest.setdefault("resources", {})
    if not isinstance(resource_config, dict):
        raise GeodePyError("mod.json resources must be an object.", filename=str(manifest_path), code="GPY2013")
    sprite_entries = resource_config.setdefault("sprites", [])
    if not isinstance(sprite_entries, list):
        raise GeodePyError("mod.json resources.sprites must be a list.", filename=str(manifest_path), code="GPY2013")
    for sprite_path in registered_sprites:
        if sprite_path not in sprite_entries:
            sprite_entries.append(sprite_path)
    dep_map = manifest.setdefault("dependencies", {})
    if not isinstance(dep_map, dict):
        raise GeodePyError("mod.json dependencies must be an object.", filename=str(manifest_path), code="GPY2004")
    for dep in result["dependencies"]:
        dep_map[dep["id"]] = dep["version"] if dep["required"] else {"version": dep["version"], "required": False}
    _write_if_changed(manifest_path, json.dumps(manifest, indent=4) + "\n")
    # Generated C++ stays separate from hand-written native sources.
    output_dir = project / "compiled"
    output_dir.mkdir(exist_ok=True)
    cpp_path = output_dir / "main.cpp"
    _write_if_changed(cpp_path, result["cpp"])
    _write_if_changed(output_dir / "geodepy_node_ids.hpp", render_cpp_header())
    _write_if_changed(project / ".geodepy-map.json", json.dumps(result["source_map"], indent=2))

    # Remove only legacy files that GeodePy itself generated.
    legacy_cpp = project / "src" / "main.cpp"
    if legacy_cpp.is_file():
        try:
            if legacy_cpp.read_text(encoding="utf-8").startswith("// Generated by GeodePy."):
                legacy_cpp.unlink()
        except (OSError, UnicodeError):
            pass
    legacy_header = project / "src" / "geodepy_node_ids.hpp"
    if legacy_header.is_file():
        try:
            if "Generated by GeodePy" in legacy_header.read_text(encoding="utf-8")[:200]:
                legacy_header.unlink()
        except (OSError, UnicodeError):
            pass

    # Link every generated translation unit into the existing Geode target.
    cmake_path = project / "CMakeLists.txt"
    cmake_text = cmake_path.read_text(encoding="utf-8")
    marker = "# GeodePy generated source integration"
    if marker not in cmake_text:
        setup_line = "setup_geode_mod(${PROJECT_NAME})"
        source_block = (
            marker + "\n"
            + 'file(GLOB_RECURSE GEODEPY_COMPILED_SOURCES CONFIGURE_DEPENDS "${CMAKE_CURRENT_SOURCE_DIR}/compiled/*.cpp")\n'
            + 'target_sources(${PROJECT_NAME} PRIVATE ${GEODEPY_COMPILED_SOURCES})\n'
            + 'target_include_directories(${PROJECT_NAME} PRIVATE "${CMAKE_CURRENT_SOURCE_DIR}/src" "${CMAKE_CURRENT_SOURCE_DIR}/compiled")\n'
        )
        if setup_line in cmake_text:
            cmake_text = cmake_text.replace(setup_line, source_block + setup_line, 1)
        else:
            # Custom CMake projects may omit setup_geode_mod(); append the
            # target configuration after their existing add_library() call.
            cmake_text = cmake_text.rstrip() + "\n\n" + source_block
        _write_if_changed(cmake_path, cmake_text)
    about_path = project / "about.md"
    notice = """# NOTICE

This mod was authored and built using GeodePy, an experimental Python toolkit that lets you create native Geometry Dash Geode mods using Python.

GeodePy is experimental, and mods made with it may contain bugs or unexpected behaviour.

For more information, visit:
https://github.com/OccularPixel-zac/GeodePY .

Thank you."""
    if about_path.is_file():
        about_text = about_path.read_text(encoding="utf-8")
        about_text = re.sub(r"(?im)^Authored with GeodePy\.?\s*\n?", "", about_text)
        if "# NOTICE" not in about_text:
            about_text = about_text.rstrip() + "\n\n" + notice + "\n"
            _write_if_changed(about_path, about_text)

    return cpp_path
