"""Translate the deliberately supported Python function subset into native C++."""
from __future__ import annotations

import ast
import json
import keyword
import re
from dataclasses import dataclass

from geodepy.diagnostics import GeodePyError
from geodepy.node_ids import node_ids as _NODE_IDS

_CPP_RESERVED = {
    "alignas", "alignof", "and", "asm", "auto", "bool", "break", "case", "catch",
    "char", "class", "const", "continue", "default", "delete", "do", "double",
    "else", "enum", "explicit", "export", "extern", "false", "float", "for",
    "friend", "goto", "if", "inline", "int", "long", "namespace", "new",
    "noexcept", "not", "nullptr", "operator", "or", "private", "protected",
    "public", "register", "return", "short", "signed", "sizeof", "static",
    "struct", "switch", "template", "this", "throw", "true", "try", "typedef",
    "typename", "union", "unsigned", "using", "virtual", "void", "volatile",
    "while", "xor",
}


def _cpp_string(value: str) -> str:
    return json.dumps(value, ensure_ascii=True)


@dataclass
class FunctionTranspiler:
    filename: str
    function_name: str
    parameters: tuple[tuple[str, str], ...] = ()
    return_type: str = "void"
    node_id_aliases: frozenset[str] = frozenset()
    known_functions: frozenset[str] = frozenset()

    def __post_init__(self):
        self.locals: dict[str, str] = {}
        self.node_handles: set[str] = set()
        self.declarations: list[tuple[str, str]] = []
        type_map = {
            "bool": "bool", "int": "long long", "float": "double",
            "double": "double", "std::string": "std::string", "std::vector<std::string>": "std::vector<std::string>",
        }
        for name, cpp_type in self.parameters:
            if not name.isidentifier() or keyword.iskeyword(name) or name in _CPP_RESERVED:
                raise GeodePyError(f"Hook parameter name {name!r} is not a safe C++ identifier.",
                                   filename=self.filename, code="GPY1302")
            local_type = cpp_type
            if "&" in local_type and "*" not in local_type:
                local_type = local_type.replace("const", "").replace("volatile", "").replace("&", "").strip()
            normalized_type = local_type.replace("const", "").replace("volatile", "").strip().rstrip("*&").strip()
            self.locals[name] = name
            self.locals[name + "__type"] = type_map.get(normalized_type, local_type)

    def fail(self, message: str, node: ast.AST, code: str = "GPY1200"):
        raise GeodePyError(message, filename=self.filename,
                           line=getattr(node, "lineno", None), code=code)

    def cpp_name(self, name: str) -> str:
        if name not in self.locals:
            if not name.isidentifier() or keyword.iskeyword(name) or name in _CPP_RESERVED:
                self.fail(f"Local name {name!r} cannot be represented safely in C++.", ast.Pass())
            self.locals[name] = "gpy_" + re.sub(r"[^A-Za-z0-9_]", "_", name)
        return self.locals[name]

    def infer_type(self, node: ast.expr) -> str:
        if isinstance(node, (ast.List, ast.Tuple)):
            if not node.elts:
                self.fail("Empty list and tuple literals are not supported yet.", node)
            if all(self.infer_type(item) == "std::string" for item in node.elts):
                return "std::vector<std::string>"
            if all(self.infer_type(item) == "CCNode*" for item in node.elts):
                return "std::vector<CCNode*>"
            self.fail("Expression List and tuple literals currently support homogeneous strings or native CCNode handles only.", node)
        if isinstance(node, ast.Subscript) and isinstance(node.value, ast.Name) and self.locals.get(node.value.id + "__type") == "std::vector<std::string>":
            return "std::string"
        if isinstance(node, ast.Subscript) and isinstance(node.value, ast.Name) and self.locals.get(node.value.id + "__type") == "std::vector<CCNode*>":
            return "CCNode*"
        if isinstance(node, ast.Constant):
            if isinstance(node.value, bool):
                return "bool"
            if isinstance(node.value, int):
                return "long long"
            if isinstance(node.value, float):
                return "double"
            if isinstance(node.value, str):
                return "std::string"
        if isinstance(node, ast.UnaryOp):
            return "bool" if isinstance(node.op, ast.Not) else self.infer_type(node.operand)
        if isinstance(node, ast.BinOp):
            left, right = self.infer_type(node.left), self.infer_type(node.right)
            if "std::string" in {left, right} and isinstance(node.op, ast.Add):
                return "std::string"
            if isinstance(node.op, ast.FloorDiv):
                return "long long"
            if isinstance(node.op, ast.Pow) or isinstance(node.op, ast.Div):
                return "double"
            if isinstance(node.op, ast.Mod) and "double" in {left, right}:
                return "double"
            return "double" if "double" in {left, right} else "long long"
        if isinstance(node, ast.BoolOp) or isinstance(node, ast.Compare):
            return "bool"
        if isinstance(node, ast.JoinedStr):
            return "std::string"
        if isinstance(node, ast.IfExp):
            left, right = self.infer_type(node.body), self.infer_type(node.orelse)
            return "std::string" if "std::string" in {left, right} else ("double" if "double" in {left, right} else left)
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr in {"c_str", "size", "empty"}:
            if node.func.attr == "empty":
                return "bool"
            if node.func.attr == "size":
                return "long long"
            return "const char*"
        if (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
                and isinstance(node.func.value, ast.Attribute) and node.func.value.attr == "servers"
                and isinstance(node.func.value.value, ast.Name) and node.func.value.value.id == "geodepy"):
            return {"register": "long long", "update": "bool", "remove": "bool", "switch_to": "bool",
                    "count": "long long", "id_at": "long long", "current_id": "long long",
                    "name": "std::string", "url": "std::string", "save_dir": "std::string",
                    "audio_fix": "bool", "set_audio_fix": "void"}.get(node.func.attr, "long long")
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and isinstance(node.func.value, ast.Name) and node.func.value.id == "geodepy":
            if node.func.attr in {"read_file", "clipboard_read"}:
                return "std::string"
            if node.func.attr in {"get_mod_name", "get_mod_version", "get_mod_description", "get_game_version", "get_geode_version"}:
                return "std::string"
            if node.func.attr == "get_mod_developers":
                return "std::vector<std::string>"
            if node.func.attr == "get_all_mods_count":
                return "long long"
            if node.func.attr in {"write_file", "clipboard_write"}:
                return "bool"
            if node.func.attr in {"json_parse", "json_object", "json_array", "json_get_value", "json_value_at"}:
                return "matjson::Value"
            if node.func.attr in {"json_get_string", "json_string_at", "json_dump"}:
                return "std::string"
            if node.func.attr == "json_get_number":
                return "double"
            if node.func.attr in {"json_get_int", "json_size"}:
                return "long long"
            if node.func.attr in {"json_get_bool", "json_has"}:
                return "bool"
            if node.func.attr in {"window_width", "window_height", "mouse_x", "mouse_y", "random_float", "center_x", "center_y", "clamp", "lerp", "distance", "get_current_percent", "get_player_x", "get_player_y", "get_player_speed"}:
                return "double"
            if node.func.attr in {"random_int", "get_current_percent_int", "get_int_game_variable", "get_player_icon", "get_player_color", "get_player_trail", "get_player_ship_fire", "get_player_death_effect", "get_player_jetpack"}:
                return "long long"
            if node.func.attr in {"random_chance"}:
                return "bool"
            if node.func.attr == "random_choice":
                return "std::string"
            if node.func.attr in {"is_mod_loaded", "is_mod_installed", "get_launch_flag", "get_game_variable", "is_gameplay_active", "is_practice_mode", "is_player_dead", "is_player_on_ground", "is_player_dashing", "is_player_flying", "is_player_platformer", "get_player_glow", "imgui_begin", "imgui_button", "imgui_checkbox",
                                  "imgui_slider_float", "imgui_slider_int", "imgui_collapsing_header",
                                  "imgui_begin_child", "imgui_input_text", "imgui_combo", "imgui_begin_tab_bar",
                                  "imgui_begin_tab_item", "imgui_begin_table", "imgui_input_text_hint", "imgui_selectable", "imgui_radio_button", "imgui_color_edit3"}:
                return "bool"
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
            name = node.func.id
            if name in {"abs", "min", "max"} and node.args:
                return self.infer_type(node.args[0])
            if name in {"int", "len"}:
                return "long long"
            if name in {"float", "round", "pow"}:
                return "double"
            if name == "str":
                return "std::string"
            if name == "bool":
                return "bool"
        if (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
                and isinstance(node.func.value, ast.Name) and node.func.value.id in self.node_handles
                and node.func.attr in {"get_string", "get_filter", "selected_text"}):
            return "std::string"
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and isinstance(node.func.value, ast.Name) and node.func.value.id == "geodepy" and node.func.attr in {"get_setting", "get_saved"} and len(node.args) == 2:
            return self.infer_type(node.args[1])
        if isinstance(node, ast.Attribute) and self._node_id_value(node) is not None:
            return "std::string"
        if (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
                and node.func.attr == "replace" and self.infer_type(node.func.value) == "std::string"):
            return "std::string"
        if isinstance(node, ast.Call) and self._is_node_id_get(node):
            return "std::string"
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and isinstance(node.func.value, ast.Name) and node.func.value.id == "geodepy" and node.func.attr == "get_node_id":
            return "std::string"
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and isinstance(node.func.value, ast.Name) and node.func.value.id == "geodepy" and node.func.attr == "is_toggled":
            return "bool"
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and isinstance(node.func.value, ast.Name) and node.func.value.id == "geodepy" and node.func.attr in {"node", "nine_slice", "text_input", "scroll_layer", "loading_spinner", "container", "label_node", "sprite_node", "scene_node", "sprite_file", "panel", "search_field", "list_view", "native_list_view", "selector", "slider_node", "button_node"}:
            return "CCNode*"
        if (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
                and isinstance(node.func.value, ast.Name)
                and node.func.value.id in self.node_handles):
            if node.func.attr in {"child_by_id", "child_by_id_recursive", "child_by_tag", "child_at", "child_by_index", "query_selector", "parent", "get_stencil", "get_user_object"}:
                return "CCNode*"
            if node.func.attr in {"has_ancestor", "get_user_flag", "is_ignore_anchor_point_for_position", "is_stealing_touches", "has_touch_clipping", "has_scroll_clipping"}:
                return "bool"
            if node.func.attr == "vertex_z":
                return "double"
            if node.func.attr == "get_id":
                return "std::string"
            if node.func.attr in {"is_toggled", "is_visible", "is_running",
                                  "is_cascade_opacity_enabled", "is_cascade_color_enabled",
                                  "is_sprite", "is_label", "is_text_input", "is_scroll_layer",
                                  "is_menu_item", "is_nine_slice", "is_enabled", "is_focused", "repeat_center", "touch_enabled", "keyboard_enabled", "mouse_enabled", "keypad_enabled", "accelerometer_enabled", "slider_is_enabled", "slider_is_read_only", "slider_has_bypass", "is_flip_x", "is_flip_y", "is_selected", "is_password_mode",
                                  "is_numeric", "is_multiline", "is_wrap"}:
                return "bool"
            if node.func.attr in {"position_x", "position_y", "scale", "scale_x", "scale_y",
                                  "rotation", "rotation_x", "rotation_y", "skew_x", "skew_y",
                                  "content_width", "content_height", "anchor_x", "anchor_y",
                                  "font_scale", "placeholder_scale", "scroll_from_top", "cancel_touch_limit", "inset_top", "inset_right", "inset_bottom", "inset_left", "nine_slice_scale_multiplier", "slider_min", "slider_max", "slider_value", "slider_percent", "slider_snap_step", "text_input_precision", "label_precision", "slider_touch_priority", "button_selected_duration", "button_unselected_duration", "scaled_content_width", "scaled_content_height", "anchor_point_in_points_x", "anchor_point_in_points_y"}:
                return "double"
            if node.func.attr in {"z_order", "opacity", "tag", "children_count", "get_child_count", "max_char_count", "alignment", "overflow_mode", "order_of_arrival", "touch_priority", "cursor_pos"}:
                return "long long"
            if node.func.attr in {"color_red", "color_green", "color_blue"}:
                return "long long"
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and isinstance(node.func.value, ast.Name) and node.func.value.id == "geodepy" and node.func.attr in {"get_setting", "get_saved"} and len(node.args) == 2:
            return self.infer_type(node.args[1])
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
            if node.func.id in {"abs", "min", "max"} and node.args:
                return self.infer_type(node.args[0])
            if node.func.id in {"int", "len"}:
                return "long long"
            if node.func.id in {"float", "round", "pow"}:
                return "double"
            if node.func.id == "str":
                return "std::string"
            if node.func.id == "bool":
                return "bool"
        if isinstance(node, ast.IfExp):
            left, right = self.infer_type(node.body), self.infer_type(node.orelse)
            return "std::string" if "std::string" in {left, right} else ("double" if "double" in {left, right} else left)
        if isinstance(node, ast.Name) and node.id in self.locals:
            return self.locals[node.id + "__type"]
        return "long long"

    def _is_node_handle_expression(self, node: ast.expr) -> bool:
        if (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
                and isinstance(node.func.value, ast.Name)
                and node.func.value.id == "geodepy" and node.func.attr in {"node", "nine_slice", "text_input", "scroll_layer", "loading_spinner", "container", "label_node", "sprite_node", "scene_node", "sprite_file", "panel", "search_field", "list_view", "native_list_view", "selector", "slider_node", "button_node"}):
            return True
        return (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
                and isinstance(node.func.value, ast.Name)
                and node.func.value.id in self.node_handles
                and node.func.attr in {"child_by_id", "child_by_id_recursive", "child_by_tag", "child_at", "child_by_index", "query_selector", "parent", "get_stencil", "get_user_object"})

    def _collect(self, statements: list[ast.stmt]):
        for statement in statements:
            if isinstance(statement, ast.Assign):
                if len(statement.targets) != 1 or not isinstance(statement.targets[0], ast.Name):
                    self.fail("Only simple local-variable assignments are supported.", statement)
                name = statement.targets[0].id
                if self._is_node_handle_expression(statement.value):
                    self.node_handles.add(name)
                if not name.isidentifier() or keyword.iskeyword(name) or name in _CPP_RESERVED:
                    self.fail(f"Local name {name!r} cannot be represented safely in C++.", statement)
                if name not in self.locals:
                    cpp_type = self.infer_type(statement.value)
                    self.locals[name] = "gpy_" + re.sub(r"[^A-Za-z0-9_]", "_", name)
                    self.locals[name + "__type"] = cpp_type
                    self.declarations.append((cpp_type, self.locals[name]))
            elif isinstance(statement, ast.AnnAssign):
                if not isinstance(statement.target, ast.Name) or statement.value is None:
                    self.fail("Annotated assignments must initialize a simple local variable.", statement)
                name = statement.target.id
                if self._is_node_handle_expression(statement.value):
                    self.node_handles.add(name)
                if not name.isidentifier() or keyword.iskeyword(name) or name in _CPP_RESERVED:
                    self.fail(f"Local name {name!r} cannot be represented safely in C++.", statement)
                if name not in self.locals:
                    cpp_type = self.infer_type(statement.value)
                    self.locals[name] = "gpy_" + re.sub(r"[^A-Za-z0-9_]", "_", name)
                    self.locals[name + "__type"] = cpp_type
                    self.declarations.append((cpp_type, self.locals[name]))
            elif isinstance(statement, ast.AugAssign):
                if not isinstance(statement.target, ast.Name):
                    self.fail("Augmented assignment requires a local variable.", statement)
                name = statement.target.id
                if name not in self.locals:
                    self.locals[name] = "gpy_" + re.sub(r"[^A-Za-z0-9_]", "_", name)
                    cpp_type = self.infer_type(statement.value)
                    self.locals[name + "__type"] = cpp_type
                    self.declarations.append((cpp_type, self.locals[name]))
            elif isinstance(statement, ast.For):
                if not isinstance(statement.target, ast.Name):
                    self.fail("For-loop targets must be simple variable names.", statement)
                name = statement.target.id
                if name not in self.locals:
                    if keyword.iskeyword(name) or name in _CPP_RESERVED:
                        self.fail(f"Local name {name!r} cannot be represented safely in C++.", statement)
                    self.locals[name] = "gpy_" + re.sub(r"[^A-Za-z0-9_]", "_", name)
                    self.locals[name + "__type"] = "long long"
                    self.declarations.append(("long long", self.locals[name]))
                if statement.orelse:
                    self.fail("Python for-else is not supported.", statement)
                self._collect(statement.body)
                self._collect(statement.orelse)
            elif isinstance(statement, ast.If):
                self._collect(statement.body)
                self._collect(statement.orelse)
            elif isinstance(statement, ast.While):
                if statement.orelse:
                    self.fail("Python while-else is not supported.", statement)
                self._collect(statement.body)

    def _is_node_id_get(self, node: ast.Call) -> bool:
        if not isinstance(node.func, ast.Attribute) or node.func.attr != "get":
            return False
        base = node.func.value
        if isinstance(base, ast.Attribute) and base.attr == "node_ids":
            return isinstance(base.value, ast.Name) and base.value.id == "geodepy"
        return isinstance(base, ast.Name) and base.id in self.node_id_aliases

    def _node_id_value(self, node: ast.Attribute) -> str | None:
        parts = []
        current: ast.expr = node
        while isinstance(current, ast.Attribute):
            parts.append(current.attr)
            current = current.value
        if not isinstance(current, ast.Name):
            return None
        parts.reverse()
        if current.id == "geodepy" and len(parts) == 3 and parts[0] == "node_ids":
            layer_name, attribute = parts[1], parts[2]
        elif current.id == "geodepy" and len(parts) == 2:
            layer_name, attribute = parts
        elif current.id in self.node_id_aliases and len(parts) == 2:
            layer_name, attribute = parts
        else:
            return None
        try:
            layer = getattr(_NODE_IDS, layer_name)
            return getattr(layer, attribute)
        except AttributeError as error:
            raise GeodePyError(str(error), filename=self.filename,
                               line=getattr(node, "lineno", None), code="GPY1400") from error

    def expression(self, node: ast.expr) -> str:
        if isinstance(node, (ast.List, ast.Tuple)):
            list_type = self.infer_type(node)
            if list_type not in {"std::vector<std::string>", "std::vector<CCNode*>"}:
                self.fail("Only homogeneous string lists or native CCNode lists are supported currently.", node)
            return list_type + "{" + ", ".join(self.expression(item) for item in node.elts) + "}"
        if isinstance(node, ast.Subscript):
            if not isinstance(node.value, ast.Name) or self.locals.get(node.value.id + "__type") != "std::vector<std::string>":
                self.fail("Indexing is currently supported for local string lists only.", node)
            if isinstance(node.slice, ast.Slice):
                self.fail("List slicing is not supported yet.", node)
            if self.infer_type(node.slice) not in {"long long", "double"}:
                self.fail("List indexes must be numeric.", node.slice)
            vector = self.expression(node.value)
            index = self.expression(node.slice)
            return (
                "([&]() -> std::string { "
                "auto const gpySafeIndex = static_cast<std::size_t>(" + index + "); "
                "if (gpySafeIndex >= " + vector + ".size()) { "
                'log::warn("GeodePy: list index out of range ({} >= {})", gpySafeIndex, ' + vector + '.size()); '
                "return std::string{}; "
                "} "
                "return " + vector + "[gpySafeIndex]; "
                "}())"
            )
        if isinstance(node, ast.Attribute):
            value = self._node_id_value(node)
            if value is not None:
                return _cpp_string(value)
        if (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
                and self.infer_type(node.func.value) == "std::string"
                and node.func.attr == "replace"):
            if len(node.args) != 2 or node.keywords:
                self.fail("String replace() expects exactly (old, new).", node)
            source = self.expression(node.func.value)
            old_value = self.expression(node.args[0])
            new_value = self.expression(node.args[1])
            return "([&]() { auto gpyText = " + source + "; auto gpyOld = " + old_value + "; auto gpyNew = " + new_value + "; if (!gpyOld.empty()) { std::size_t gpyPos = 0; while ((gpyPos = gpyText.find(gpyOld, gpyPos)) != std::string::npos) { gpyText.replace(gpyPos, gpyOld.size(), gpyNew); gpyPos += gpyNew.size(); } } return gpyText; }())"
        if isinstance(node, ast.Call) and self._is_node_id_get(node):
            if len(node.args) != 2 or node.keywords or not all(
                isinstance(arg, ast.Constant) and isinstance(arg.value, str) for arg in node.args
            ):
                self.fail("NodeIDs get() expects literal layer and node-ID strings.", node)
            try:
                return _cpp_string(_NODE_IDS.get(node.args[0].value, node.args[1].value))
            except (AttributeError, KeyError) as error:
                self.fail(str(error), node, code="GPY1400")
        if (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
                and isinstance(node.func.value, ast.Name) and node.func.value.id == "geodepy"
                and node.func.attr == "node"):
            if len(node.args) != 1 or node.keywords or not isinstance(node.args[0], ast.Constant) or not isinstance(node.args[0].value, str):
                self.fail("geodepy.node expects one literal node ID.", node)
            return "this->getChildByIDRecursive(" + _cpp_string(node.args[0].value) + ")"
        if (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
                and isinstance(node.func.value, ast.Name)
                and node.func.value.id in self.node_handles):
            variable = self.locals[node.func.value.id]
            getters = {
                "is_toggled": f"(typeinfo_cast<CCMenuItemToggler*>({variable}) && typeinfo_cast<CCMenuItemToggler*>({variable})->isToggled())",
                "button_enabled": f"([&]() {{ auto gpyButton = typeinfo_cast<geode::Button*>({variable}); return gpyButton && gpyButton->isEnabled(); }}())",
                "button_selected": f"([&]() {{ auto gpyButton = typeinfo_cast<geode::Button*>({variable}); return gpyButton && gpyButton->isSelected(); }}())",
                "button_touch_multiplier": f"([&]() {{ auto gpyButton = typeinfo_cast<geode::Button*>({variable}); return gpyButton ? gpyButton->getTouchMultiplier() : 1.f; }}())",
                "button_scale_multiplier": f"([&]() {{ auto gpyButton = typeinfo_cast<geode::Button*>({variable}); return gpyButton ? gpyButton->getScaleMultiplier() : 1.f; }}())",
                "button_touch_priority": f"([&]() {{ auto gpyButton = typeinfo_cast<geode::Button*>({variable}); return gpyButton ? gpyButton->getTouchPriority() : 0; }}())",
                "button_selected_duration": f"([&]() {{ auto gpyButton = typeinfo_cast<geode::Button*>({variable}); return gpyButton ? gpyButton->getSelectedDuration() : 0.f; }}())",
                "button_unselected_duration": f"([&]() {{ auto gpyButton = typeinfo_cast<geode::Button*>({variable}); return gpyButton ? gpyButton->getUnselectedDuration() : 0.f; }}())",
                "is_visible": f"({variable} && {variable}->isVisible())",
                "is_running": f"({variable} && {variable}->isRunning())",
                "is_ignore_anchor_point_for_position": f"({variable} && {variable}->isIgnoreAnchorPointForPosition())",
                "vertex_z": f"({variable} ? {variable}->getVertexZ() : 0.f)",
                "order_of_arrival": f"({variable} ? static_cast<long long>({variable}->getOrderOfArrival()) : 0LL)",
                "inset_top": f"([&]() {{ auto gpySlice = typeinfo_cast<geode::NineSlice*>({variable}); return gpySlice ? gpySlice->getInsetTop() : 0.f; }}())",
                "inset_right": f"([&]() {{ auto gpySlice = typeinfo_cast<geode::NineSlice*>({variable}); return gpySlice ? gpySlice->getInsetRight() : 0.f; }}())",
                "inset_bottom": f"([&]() {{ auto gpySlice = typeinfo_cast<geode::NineSlice*>({variable}); return gpySlice ? gpySlice->getInsetBottom() : 0.f; }}())",
                "inset_left": f"([&]() {{ auto gpySlice = typeinfo_cast<geode::NineSlice*>({variable}); return gpySlice ? gpySlice->getInsetLeft() : 0.f; }}())",
                "nine_slice_scale_multiplier": f"([&]() {{ auto gpySlice = typeinfo_cast<geode::NineSlice*>({variable}); return gpySlice ? gpySlice->getScaleMultiplier() : 1.f; }}())",
                "repeat_center": f"([&]() {{ auto gpySlice = typeinfo_cast<geode::NineSlice*>({variable}); return gpySlice && gpySlice->getRepeatCenter(); }}())",
                "touch_enabled": f"([&]() {{ auto gpyLayer = typeinfo_cast<CCLayer*>({variable}); return gpyLayer && gpyLayer->isTouchEnabled(); }}())",
                "keyboard_enabled": f"([&]() {{ auto gpyLayer = typeinfo_cast<CCLayer*>({variable}); return gpyLayer && gpyLayer->isKeyboardEnabled(); }}())",
                "mouse_enabled": f"([&]() {{ auto gpyLayer = typeinfo_cast<CCLayer*>({variable}); return gpyLayer && gpyLayer->isMouseEnabled(); }}())",
                "keypad_enabled": f"([&]() {{ auto gpyLayer = typeinfo_cast<CCLayer*>({variable}); return gpyLayer && gpyLayer->isKeypadEnabled(); }}())",
                "accelerometer_enabled": f"([&]() {{ auto gpyLayer = typeinfo_cast<CCLayer*>({variable}); return gpyLayer && gpyLayer->isAccelerometerEnabled(); }}())",
                "touch_priority": f"([&]() {{ auto gpyLayer = typeinfo_cast<CCLayer*>({variable}); return gpyLayer ? static_cast<long long>(gpyLayer->getTouchPriority()) : 0LL; }}())",
                "slider_min": f"([&]() {{ auto gpySlider = typeinfo_cast<geode::SliderNode*>({variable}); return gpySlider ? gpySlider->getMin() : 0.f; }}())",
                "slider_max": f"([&]() {{ auto gpySlider = typeinfo_cast<geode::SliderNode*>({variable}); return gpySlider ? gpySlider->getMax() : 0.f; }}())",
                "slider_value": f"([&]() {{ auto gpySlider = typeinfo_cast<geode::SliderNode*>({variable}); return gpySlider ? gpySlider->getValue() : 0.f; }}())",
                "slider_percent": f"([&]() {{ auto gpySlider = typeinfo_cast<geode::SliderNode*>({variable}); return gpySlider ? gpySlider->getPercent() : 0.f; }}())",
                "slider_snap_step": f"([&]() {{ auto gpySlider = typeinfo_cast<geode::SliderNode*>({variable}); return gpySlider ? gpySlider->getSnapStep() : 0.f; }}())",
                "text_input_precision": f"([&]() {{ auto gpySlider = typeinfo_cast<geode::SliderNode*>({variable}); return gpySlider ? static_cast<long long>(gpySlider->getTextInputPrecision()) : 0LL; }}())",
                "label_precision": f"([&]() {{ auto gpySlider = typeinfo_cast<geode::SliderNode*>({variable}); return gpySlider ? static_cast<long long>(gpySlider->getLabelPrecision()) : 0LL; }}())",
                "slider_touch_priority": f"([&]() {{ auto gpySlider = typeinfo_cast<geode::SliderNode*>({variable}); return gpySlider ? static_cast<long long>(gpySlider->getTouchPriority()) : 0LL; }}())",
                "slider_is_enabled": f"([&]() {{ auto gpySlider = typeinfo_cast<geode::SliderNode*>({variable}); return gpySlider && gpySlider->isEnabled(); }}())",
                "slider_is_read_only": f"([&]() {{ auto gpySlider = typeinfo_cast<geode::SliderNode*>({variable}); return gpySlider && gpySlider->isReadOnly(); }}())",
                "slider_has_bypass": f"([&]() {{ auto gpySlider = typeinfo_cast<geode::SliderNode*>({variable}); return gpySlider && gpySlider->hasSliderBypass(); }}())",
                "scaled_content_width": f"({variable} ? {variable}->getScaledContentSize().width : 0.f)",
                "scaled_content_height": f"({variable} ? {variable}->getScaledContentSize().height : 0.f)",
                "anchor_point_in_points_x": f"({variable} ? {variable}->getAnchorPointInPoints().x : 0.f)",
                "anchor_point_in_points_y": f"({variable} ? {variable}->getAnchorPointInPoints().y : 0.f)",
                "is_flip_x": f"([&]() {{ auto gpySprite = typeinfo_cast<CCSprite*>({variable}); return gpySprite && gpySprite->isFlipX(); }}())",
                "is_flip_y": f"([&]() {{ auto gpySprite = typeinfo_cast<CCSprite*>({variable}); return gpySprite && gpySprite->isFlipY(); }}())",
                "is_selected": f"([&]() {{ auto gpyItem = typeinfo_cast<CCMenuItem*>({variable}); return gpyItem && gpyItem->isSelected(); }}())",
                "position_x": f"({variable} ? {variable}->getPositionX() : 0.f)",
                "position_y": f"({variable} ? {variable}->getPositionY() : 0.f)",
                "scale": f"({variable} ? {variable}->getScale() : 1.f)",
                "scale_x": f"({variable} ? {variable}->getScaleX() : 1.f)",
                "scale_y": f"({variable} ? {variable}->getScaleY() : 1.f)",
                "rotation": f"({variable} ? {variable}->getRotation() : 0.f)",
                "rotation_x": f"({variable} ? {variable}->getRotationX() : 0.f)",
                "rotation_y": f"({variable} ? {variable}->getRotationY() : 0.f)",
                "skew_x": f"({variable} ? {variable}->getSkewX() : 0.f)",
                "skew_y": f"({variable} ? {variable}->getSkewY() : 0.f)",
                "content_width": f"({variable} ? {variable}->getContentSize().width : 0.f)",
                "content_height": f"({variable} ? {variable}->getContentSize().height : 0.f)",
                "anchor_x": f"({variable} ? {variable}->getAnchorPoint().x : 0.5f)",
                "anchor_y": f"({variable} ? {variable}->getAnchorPoint().y : 0.5f)",
                "z_order": f"({variable} ? {variable}->getZOrder() : 0)",
                "tag": f"({variable} ? {variable}->getTag() : 0)",
                "children_count": f"({variable} ? {variable}->getChildrenCount() : 0)",
                "opacity": f"([&]() {{ auto gpyRGBA = typeinfo_cast<CCNodeRGBA*>({variable}); return gpyRGBA ? gpyRGBA->getOpacity() : 255; }}())",
                "is_cascade_opacity_enabled": f"([&]() {{ auto gpyRGBA = typeinfo_cast<CCNodeRGBA*>({variable}); return gpyRGBA && gpyRGBA->isCascadeOpacityEnabled(); }}())",
                "is_cascade_color_enabled": f"([&]() {{ auto gpyRGBA = typeinfo_cast<CCNodeRGBA*>({variable}); return gpyRGBA && gpyRGBA->isCascadeColorEnabled(); }}())",
                "get_id": f"({variable} ? std::string({variable}->getID()) : std::string())",
                "get_string": f"([&]() {{ auto gpyInput = typeinfo_cast<geode::TextInput*>({variable}); return gpyInput ? gpyInput->getString() : std::string(); }}())",
                "get_child_count": f"({variable} ? {variable}->getChildrenCount() : 0)",
                "is_sprite": f"(typeinfo_cast<CCSprite*>({variable}) != nullptr)",
                "is_label": f"(typeinfo_cast<CCLabelBMFont*>({variable}) != nullptr)",
                "is_text_input": f"(typeinfo_cast<geode::TextInput*>({variable}) != nullptr)",
                "is_scroll_layer": f"(typeinfo_cast<geode::ScrollLayer*>({variable}) != nullptr)",
                "is_menu_item": f"(typeinfo_cast<CCMenuItem*>({variable}) != nullptr)",
                "is_nine_slice": f"(typeinfo_cast<geode::NineSlice*>({variable}) != nullptr)",
                "is_enabled": f"([&]() {{ auto gpyItem = typeinfo_cast<CCMenuItem*>({variable}); if (gpyItem) return gpyItem->isEnabled(); auto gpyInput = typeinfo_cast<geode::TextInput*>({variable}); return gpyInput ? gpyInput->isEnabled() : false; }}())",
                "color_red": f"([&]() {{ auto gpyRGBA = typeinfo_cast<CCNodeRGBA*>({variable}); return gpyRGBA ? gpyRGBA->getColor().r : 255; }}())",
                "color_green": f"([&]() {{ auto gpyRGBA = typeinfo_cast<CCNodeRGBA*>({variable}); return gpyRGBA ? gpyRGBA->getColor().g : 255; }}())",
                "color_blue": f"([&]() {{ auto gpyRGBA = typeinfo_cast<CCNodeRGBA*>({variable}); return gpyRGBA ? gpyRGBA->getColor().b : 255; }}())",
                "is_password_mode": f"([&]() {{ auto gpyInput = typeinfo_cast<geode::TextInput*>({variable}); return gpyInput && gpyInput->isPasswordMode(); }}())",
                "is_numeric": f"([&]() {{ auto gpyInput = typeinfo_cast<geode::TextInput*>({variable}); return gpyInput && gpyInput->isNumeric(); }}())",
                "is_multiline": f"([&]() {{ auto gpyInput = typeinfo_cast<geode::TextInput*>({variable}); return gpyInput && gpyInput->isMultiline(); }}())",
                "is_wrap": f"([&]() {{ auto gpyInput = typeinfo_cast<geode::TextInput*>({variable}); return gpyInput && gpyInput->isWrap(); }}())",
                "font_scale": f"([&]() {{ auto gpyInput = typeinfo_cast<geode::TextInput*>({variable}); return gpyInput ? gpyInput->getFontScale() : 1.f; }}())",
                "placeholder_scale": f"([&]() {{ auto gpyInput = typeinfo_cast<geode::TextInput*>({variable}); return gpyInput ? gpyInput->getPlaceholderScale() : 1.f; }}())",
                "max_char_count": f"([&]() {{ auto gpyInput = typeinfo_cast<geode::TextInput*>({variable}); return gpyInput ? static_cast<long long>(gpyInput->getMaxCharCount()) : 0LL; }}())",
                "cursor_pos": f"([&]() {{ auto gpyInput = typeinfo_cast<geode::TextInput*>({variable}); return gpyInput ? static_cast<long long>(gpyInput->getCursorPos()) : 0LL; }}())",
                "selected_text": f"([&]() {{ auto gpyInput = typeinfo_cast<geode::TextInput*>({variable}); return gpyInput ? std::string(gpyInput->getSelectedText()) : std::string(); }}())",
                "is_focused": f"([&]() {{ auto gpyInput = typeinfo_cast<geode::TextInput*>({variable}); return gpyInput && gpyInput->isFocused(); }}())",
                "get_filter": f"([&]() {{ auto gpyInput = typeinfo_cast<geode::TextInput*>({variable}); return gpyInput ? gpyInput->getFilter() : std::string(); }}())",
                "alignment": f"([&]() {{ auto gpyInput = typeinfo_cast<geode::TextInput*>({variable}); return gpyInput ? static_cast<long long>(gpyInput->getAlignment()) : 0LL; }}())",
                "overflow_mode": f"([&]() {{ auto gpyInput = typeinfo_cast<geode::TextInput*>({variable}); return gpyInput ? static_cast<long long>(gpyInput->getOverflowMode()) : 0LL; }}())",
                "scroll_from_top": f"([&]() {{ auto gpyScroll = typeinfo_cast<geode::ScrollLayer*>({variable}); return gpyScroll ? gpyScroll->getScrollFromTop() : 0.f; }}())",
                "cancel_touch_limit": f"([&]() {{ auto gpyScroll = typeinfo_cast<geode::ScrollLayer*>({variable}); return gpyScroll ? gpyScroll->getCancelTouchLimit() : 0.f; }}())",
                "is_stealing_touches": f"([&]() {{ auto gpyScroll = typeinfo_cast<geode::ScrollLayer*>({variable}); return gpyScroll && gpyScroll->isStealingTouches(); }}())",
                "has_touch_clipping": f"([&]() {{ auto gpyScroll = typeinfo_cast<geode::ScrollLayer*>({variable}); return gpyScroll && gpyScroll->hasTouchClipping(); }}())",
                "has_scroll_clipping": f"([&]() {{ auto gpyScroll = typeinfo_cast<geode::ScrollLayer*>({variable}); return gpyScroll && gpyScroll->hasScrollClipping(); }}())",
                "get_stencil": f"([&]() -> CCNode* {{ auto gpyScroll = typeinfo_cast<geode::ScrollLayer*>({variable}); return gpyScroll ? gpyScroll->getStencil() : nullptr; }}())",
            }
            if node.func.attr in {"child_by_id", "child_by_id_recursive", "child_by_tag", "child_at", "child_by_index", "query_selector"}:
                if len(node.args) != 1 or node.keywords:
                    self.fail(f"node.{node.func.attr}() expects one positional argument.", node)
                argument = self.expression(node.args[0])
                if node.func.attr == "child_by_id":
                    return f"({variable} ? {variable}->getChildByID({argument}) : nullptr)"
                if node.func.attr == "child_by_id_recursive":
                    return f"({variable} ? {variable}->getChildByIDRecursive({argument}) : nullptr)"
                if node.func.attr == "child_by_tag":
                    return f"({variable} ? {variable}->getChildByTag(static_cast<int>({argument})) : nullptr)"
                if node.func.attr == "child_by_index":
                    return f"({variable} ? {variable}->getChildByIndex(static_cast<int>({argument})) : nullptr)"
                if node.func.attr == "query_selector":
                    return f"({variable} ? {variable}->querySelector({argument}) : nullptr)"
                return f"({variable} && {variable}->getChildren() && static_cast<unsigned long>({argument}) < {variable}->getChildrenCount() ? static_cast<CCNode*>({variable}->getChildren()->objectAtIndex(static_cast<unsigned int>({argument}))) : nullptr)"
            if node.func.attr == "get_user_object":
                if len(node.args) != 1 or node.keywords:
                    self.fail("node.get_user_object() expects one key string.", node)
                return f"({variable} ? typeinfo_cast<CCNode*>({variable}->getUserObject({self.expression(node.args[0])})) : nullptr)"
            if node.func.attr == "parent":
                if node.args or node.keywords:
                    self.fail("node.parent() expects no arguments.", node)
                return f"({variable} ? {variable}->getParent() : nullptr)"
            if node.func.attr == "has_ancestor":
                if len(node.args) != 1 or node.keywords:
                    self.fail("node.has_ancestor() expects one node argument.", node)
                return f"({variable} && {variable}->hasAncestor({self.expression(node.args[0])}))"
            if node.func.attr == "get_user_flag":
                if len(node.args) != 1 or node.keywords:
                    self.fail("node.get_user_flag() expects one positional ID.", node)
                return f"({variable} && {variable}->getUserFlag({self.expression(node.args[0])}))"
            if node.args or node.keywords:
                self.fail("Node handle getter methods take no arguments.", node)
            if node.func.attr not in getters:
                self.fail(f"node.{node.func.attr}() is not a supported getter.", node)
            if node.args or node.keywords:
                self.fail("Node handle getter methods take no arguments.", node)
            return getters[node.func.attr]
        if isinstance(node, ast.Constant):
            if isinstance(node.value, str):
                return _cpp_string(node.value)
            if node.value is True:
                return "true"
            if node.value is False:
                return "false"
            if node.value is None:
                self.fail("None is not supported as a native value; use an explicit pointer check in geodepy.cpp().", node)
            if isinstance(node.value, (int, float)):
                return repr(node.value)
        if isinstance(node, ast.Name):
            if node.id in self.locals:
                return self.locals[node.id]
            if node.id in {"True", "False"}:
                return node.id.lower()
            self.fail(f"Unknown local variable {node.id!r}.", node)
        if isinstance(node, ast.BinOp):
            operators = {ast.Add: "+", ast.Sub: "-", ast.Mult: "*", ast.Div: "/",
                         ast.Mod: "%", ast.BitAnd: "&", ast.BitOr: "|",
                         ast.BitXor: "^", ast.LShift: "<<", ast.RShift: ">>"}
            op = operators.get(type(node.op))
            left, right = self.expression(node.left), self.expression(node.right)
            if isinstance(node.op, ast.Pow):
                return "std::pow(" + left + ", " + right + ")"
            if isinstance(node.op, ast.FloorDiv):
                return "static_cast<long long>(std::floor(static_cast<double>(" + left + ") / static_cast<double>(" + right + ")))"
            if op is None:
                self.fail("This arithmetic operator is not supported yet.", node)
            if isinstance(node.op, ast.Add) and (
                self.infer_type(node.left) == "std::string" or self.infer_type(node.right) == "std::string"
            ) and not (self.infer_type(node.left) == self.infer_type(node.right) == "std::string"):
                self.fail("String concatenation requires two string values.", node)
            if isinstance(node.op, ast.Div):
                return "(static_cast<double>(" + left + ") / static_cast<double>(" + right + "))"
            if isinstance(node.op, ast.Mod) and (
                self.infer_type(node.left) == "double" or self.infer_type(node.right) == "double"
            ):
                return "std::fmod(" + left + ", " + right + ")"
            if isinstance(node.op, ast.Add) and (
                self.infer_type(node.left) == "std::string" or self.infer_type(node.right) == "std::string"
            ):
                if isinstance(node.left, ast.Constant) and isinstance(node.left.value, str):
                    left = "std::string(" + left + ")"
                if isinstance(node.right, ast.Constant) and isinstance(node.right.value, str):
                    right = "std::string(" + right + ")"
            return f"({left} {op} {right})"
        if isinstance(node, ast.UnaryOp):
            operators = {ast.USub: "-", ast.UAdd: "+", ast.Not: "!"}
            op = operators.get(type(node.op))
            if op is None:
                self.fail("Unsupported unary operator.", node)
            return f"({op}{self.expression(node.operand)})"
        if isinstance(node, ast.Compare):
            operators = {ast.Eq: "==", ast.NotEq: "!=", ast.Lt: "<", ast.LtE: "<=",
                         ast.Gt: ">", ast.GtE: ">="}
            if len(node.ops) != 1 or len(node.comparators) != 1:
                self.fail("Chained comparisons are not supported yet.", node)
            op = operators.get(type(node.ops[0]))
            if op is None:
                self.fail("Unsupported comparison operator.", node)
            return f"({self.expression(node.left)} {op} {self.expression(node.comparators[0])})"
        if isinstance(node, ast.BoolOp):
            op = " && " if isinstance(node.op, ast.And) else " || "
            return "(" + op.join(self.expression(value) for value in node.values) + ")"
        if isinstance(node, ast.IfExp):
            return "(" + self.expression(node.test) + " ? " + self.expression(node.body) + " : " + self.expression(node.orelse) + ")"
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr in {"c_str", "size", "empty"}:
            if node.args or node.keywords or self.infer_type(node.func.value) != "std::string":
                self.fail("String methods c_str(), size() and empty() require a string value and no arguments.", node)
            value = self.expression(node.func.value)
            if isinstance(node.func.value, ast.Constant):
                value = "std::string(" + value + ")"
            if node.func.attr == "c_str":
                return value + ".c_str()"
            if node.func.attr == "size":
                return "static_cast<long long>(" + value + ".size())"
            return value + ".empty()"
        if (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
                and isinstance(node.func.value, ast.Attribute) and node.func.value.attr == "servers"
                and isinstance(node.func.value.value, ast.Name) and node.func.value.value.id == "geodepy"):
            name = node.func.attr
            arities = {"register": 3, "update": 4, "remove": 1, "switch_to": 1,
                       "count": 0, "id_at": 1, "current_id": 0, "name": 1, "url": 1, "save_dir": 1,
                       "audio_fix": 0, "set_audio_fix": 1}
            if name not in arities:
                self.fail("Unknown geodepy.servers API. Supported: register, update, remove, switch_to, count, id_at, current_id, name, url, save_dir, audio_fix, set_audio_fix.", node)
            if len(node.args) != arities[name] or node.keywords:
                self.fail(f"geodepy.servers.{name} expects {arities[name]} positional arguments.", node)
            values = [self.expression(arg) for arg in node.args]
            for index, arg in enumerate(node.args):
                value_type = self.infer_type(arg)
                if name == "register" and value_type != "std::string":
                    self.fail("geodepy.servers.register name, URL and save directory arguments must be strings.", arg)
                if name == "update" and index > 0 and value_type != "std::string":
                    self.fail("geodepy.servers.update name, URL and save directory arguments must be strings.", arg)
                if name in {"update", "remove", "switch_to", "id_at", "name", "url", "save_dir"} and index == 0 and value_type != "long long":
                    self.fail(f"geodepy.servers.{name} ID/index must be an integer.", arg)
            if name == "register": return "gpy_servers::registerServer(" + ", ".join(values) + ")"
            if name == "update": return "gpy_servers::updateServer(" + ", ".join(values) + ")"
            if name == "remove": return "gpy_servers::removeServer(" + values[0] + ")"
            if name == "switch_to": return "gpy_servers::switchTo(" + values[0] + ")"
            if name == "count": return "gpy_servers::count()"
            if name == "audio_fix": return "gpy_servers::audioFix()"
            if name == "set_audio_fix":
                if self.infer_type(node.args[0]) != "bool":
                    self.fail("geodepy.servers.set_audio_fix expects a boolean.", node.args[0])
                return "gpy_servers::setAudioFix(" + values[0] + ")"
            if name == "id_at": return "gpy_servers::idAt(" + values[0] + ")"
            if name == "current_id": return "gpy_servers::currentID()"
            field = {"name": 0, "url": 1, "save_dir": 2}[name]
            return "gpy_servers::field(" + values[0] + ", " + str(field) + ")"
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and isinstance(node.func.value, ast.Name) and node.func.value.id == "geodepy":
            name = node.func.attr
            if name == "read_file":
                if len(node.args) not in {1, 2} or node.keywords:
                    self.fail("geodepy.read_file expects a relative path and optional default text.", node)
                path = self.expression(node.args[0])
                fallback = self.expression(node.args[1]) if len(node.args) == 2 else "std::string(\"\")"
                return "([&]() { auto gpyRead = geode::utils::file::readString(Mod::get()->getSaveDir() / " + path + "); return gpyRead.isOk() ? gpyRead.unwrap() : " + fallback + "; }())"
            if name == "write_file":
                if len(node.args) != 2 or node.keywords:
                    self.fail("geodepy.write_file expects a relative path and text contents.", node)
                path, contents = self.expression(node.args[0]), self.expression(node.args[1])
                return "geode::utils::file::writeString(Mod::get()->getSaveDir() / " + path + ", " + contents + ").isOk()"
            if name == "json_object":
                if node.args or node.keywords:
                    self.fail("geodepy.json_object expects no arguments.", node)
                return "matjson::Value::object()"
            if name == "json_array":
                if node.args or node.keywords:
                    self.fail("geodepy.json_array expects no arguments.", node)
                return "matjson::Value::array()"
            if name == "json_get_value":
                if len(node.args) != 2 or node.keywords or not isinstance(node.args[1], ast.Constant) or not isinstance(node.args[1].value, str):
                    self.fail("geodepy.json_get_value expects a JSON object and literal key.", node)
                return self.expression(node.args[0]) + "[" + self.expression(node.args[1]) + "]"
            if name == "json_value_at":
                if len(node.args) != 2 or node.keywords:
                    self.fail("geodepy.json_value_at expects an array and index.", node)
                value, index = self.expression(node.args[0]), self.expression(node.args[1])
                return "([&]() { auto gpyItem = " + value + ".get(static_cast<std::size_t>(" + index + ")); return gpyItem.isOk() ? gpyItem.unwrap() : matjson::Value(); }())"
            if name == "json_parse":
                if len(node.args) != 1 or node.keywords:
                    self.fail("geodepy.json_parse expects one JSON string.", node)
                source = self.expression(node.args[0])
                return "([&]() { auto gpyParsed = matjson::parse(" + source + "); return gpyParsed.isOk() ? gpyParsed.unwrap() : matjson::Value::object(); }())"
            if name in {"json_get_string", "json_get_int", "json_get_number", "json_get_bool"}:
                if len(node.args) not in {2, 3} or node.keywords:
                    self.fail("JSON getters expect a value, literal key and optional default.", node)
                value, key = self.expression(node.args[0]), self.expression(node.args[1])
                if not isinstance(node.args[1], ast.Constant) or not isinstance(node.args[1].value, str):
                    self.fail("JSON getter keys must be literal strings.", node)
                cpp_type = {"json_get_string": "std::string", "json_get_int": "long long", "json_get_number": "double", "json_get_bool": "bool"}[name]
                fallback = self.expression(node.args[2]) if len(node.args) == 3 else {"std::string": 'std::string("")', "long long": "0LL", "double": "0.0", "bool": "false"}[cpp_type]
                return "([&]() { auto gpyField = " + value + ".get(" + key + "); if (!gpyField.isOk()) return " + fallback + "; auto gpyConverted = gpyField.unwrap().as<" + cpp_type + ">(); return gpyConverted.isOk() ? gpyConverted.unwrap() : " + fallback + "; }())"
            if name == "json_has":
                if len(node.args) != 2 or node.keywords or not isinstance(node.args[1], ast.Constant) or not isinstance(node.args[1].value, str):
                    self.fail("geodepy.json_has expects a JSON value and literal key.", node)
                return "(" + self.expression(node.args[0]) + ".contains(" + self.expression(node.args[1]) + "))"
            if name == "json_size":
                if len(node.args) != 1 or node.keywords:
                    self.fail("geodepy.json_size expects one JSON value.", node)
                return "static_cast<long long>(" + self.expression(node.args[0]) + ".size())"
            if name == "json_string_at":
                if len(node.args) not in {2, 3} or node.keywords:
                    self.fail("geodepy.json_string_at expects an array, index and optional default.", node)
                value, index = self.expression(node.args[0]), self.expression(node.args[1])
                fallback = self.expression(node.args[2]) if len(node.args) == 3 else 'std::string("")'
                return "([&]() { auto gpyItem = " + value + ".get(static_cast<std::size_t>(" + index + ")); if (!gpyItem.isOk()) return " + fallback + "; auto gpyConverted = gpyItem.unwrap().as<std::string>(); return gpyConverted.isOk() ? gpyConverted.unwrap() : " + fallback + "; }())"
            if name == "json_dump":
                if len(node.args) not in {1, 2} or node.keywords:
                    self.fail("geodepy.json_dump expects a JSON value and optional indentation.", node)
                indent = self.expression(node.args[1]) if len(node.args) == 2 else "2"
                return "(" + self.expression(node.args[0]) + ".dump(static_cast<int>(" + indent + ")))"
            if name == "scene_node":
                if len(node.args) != 1 or node.keywords or not isinstance(node.args[0], ast.Constant) or not isinstance(node.args[0].value, str):
                    self.fail("geodepy.scene_node expects one literal node ID.", node)
                return "CCDirector::sharedDirector()->getRunningScene()->getChildByIDRecursive(" + _cpp_string(node.args[0].value) + ")"
            if name == "container":
                if node.args or node.keywords:
                    self.fail("geodepy.container expects no arguments.", node)
                return "CCNode::create()"
            if name == "label_node":
                if len(node.args) not in {1, 2} or node.keywords:
                    self.fail("geodepy.label_node expects text and optional font name.", node)
                text_node = node.args[0]
                text_value = self.expression(text_node)
                if self.infer_type(text_node) == "std::string":
                    text_value += ".c_str()"
                font_node = node.args[1] if len(node.args) == 2 else ast.Constant("bigFont.fnt")
                if not isinstance(font_node, ast.Constant) or not isinstance(font_node.value, str):
                    self.fail("geodepy.label_node font must be a literal string.", font_node)
                return "CCLabelBMFont::create(" + text_value + ", " + _cpp_string(font_node.value) + ")"
            if name == "sprite_file":
                if len(node.args) != 1 or node.keywords or not isinstance(node.args[0], ast.Constant) or not isinstance(node.args[0].value, str):
                    self.fail("geodepy.sprite_file expects one literal image path.", node)
                image_path = node.args[0].value.removeprefix("resources/")
                return "CCSprite::create(" + _cpp_string(image_path) + "_spr)"
            if name == "sprite_node":
                if len(node.args) != 1 or node.keywords or not isinstance(node.args[0], ast.Constant) or not isinstance(node.args[0].value, str):
                    self.fail("geodepy.sprite_node expects one literal sprite-frame name.", node)
                return "CCSprite::createWithSpriteFrameName(" + _cpp_string(node.args[0].value) + ")"
            if name == "native_list_view":
                if len(node.args) not in {1, 4} or node.keywords:
                    self.fail("geodepy.native_list_view expects a local list of CCNode handles and optional item height, width and height.", node)
                items = node.args[0]
                if not isinstance(items, ast.Name) or self.locals.get(items.id + "__type") != "std::vector<CCNode*>":
                    self.fail("geodepy.native_list_view items must be a local list containing native CCNode handles.", items)
                item_height, width, height = (self.expression(arg) for arg in node.args[1:]) if len(node.args) == 4 else ("40.0f", "358.0f", "220.0f")
                vector = self.expression(items)
                return "([&]() -> geode::ListView* { auto gpyItems = CCArray::create(); for (auto gpyItem : " + vector + ") { if (gpyItem) gpyItems->addObject(gpyItem); } return geode::ListView::create(gpyItems, static_cast<float>(" + item_height + "), static_cast<float>(" + width + "), static_cast<float>(" + height + ")); }())"
            if name == "button_node":
                if len(node.args) not in {2, 3} or node.keywords:
                    self.fail("geodepy.button_node expects text, an @geodepy.on_button callback and an optional font name.", node)
                callback_node = node.args[1]
                if not isinstance(callback_node, ast.Name):
                    self.fail("geodepy.button_node callback must be a named @geodepy.on_button handler.", callback_node)
                callback = re.sub(r"[^A-Za-z0-9_]", "_", callback_node.id)
                text_value = self.expression(node.args[0])
                if self.infer_type(node.args[0]) == "std::string":
                    text_value += ".c_str()"
                font_node = node.args[2] if len(node.args) == 3 else ast.Constant("bigFont.fnt")
                if not isinstance(font_node, ast.Constant) or not isinstance(font_node.value, str):
                    self.fail("geodepy.button_node font must be a literal string.", font_node)
                return "geode::Button::createWithLabel(std::string(" + text_value + "), " + _cpp_string(font_node.value) + ", [](geode::Button*) { gpy_button_" + callback + "(); })"
            if name == "slider_node":
                if len(node.args) not in {4, 5} or node.keywords:
                    self.fail("geodepy.slider_node expects minimum, maximum, value, @geodepy.on_slider_change callback and optional alt flag.", node)
                callback_node = node.args[3]
                if not isinstance(callback_node, ast.Name):
                    self.fail("geodepy.slider_node callback must be a named @geodepy.on_slider_change handler.", callback_node)
                callback = re.sub(r"[^A-Za-z0-9_]", "_", callback_node.id)
                minimum, maximum, value = (self.expression(arg) for arg in node.args[:3])
                alt = self.expression(node.args[4]) if len(node.args) == 5 else "false"
                return "([&]() { auto gpySlider = geode::SliderNode::create([](geode::SliderNode*, float value) { gpy_slider_change_" + callback + "(value); }, " + alt + "); if (gpySlider) { gpySlider->setMin(static_cast<float>(" + minimum + ")); gpySlider->setMax(static_cast<float>(" + maximum + ")); gpySlider->setValue(static_cast<float>(" + value + ")); } return gpySlider; }())"
            if name == "selector":
                if len(node.args) != 3 or node.keywords:
                    self.fail("geodepy.selector expects width, a local string list and an @geodepy.on_select callback.", node)
                items_node, callback_node = node.args[1], node.args[2]
                if not isinstance(items_node, ast.Name) or self.infer_type(items_node) != "std::vector<std::string>":
                    self.fail("geodepy.selector items must be an existing local string list.", items_node)
                if not isinstance(callback_node, ast.Name):
                    self.fail("geodepy.selector callback must be a named @geodepy.on_select function.", callback_node)
                callback = re.sub(r"[^A-Za-z0-9_]", "_", callback_node.id)
                return ("geode::SelectList<std::string>::create(static_cast<float>(" + self.expression(node.args[0]) +
                        "), " + self.expression(items_node) + ", [](std::string const& value, size_t index) { gpy_select_change_" +
                        callback + "(value, index); })")
            if name == "panel":
                if len(node.args) not in {3, 4} or node.keywords:
                    self.fail("geodepy.panel expects texture, width, height and optional inset.", node)
                texture = node.args[0]
                if not isinstance(texture, ast.Constant) or not isinstance(texture.value, str):
                    self.fail("geodepy.panel texture must be a literal sprite-frame name.", texture)
                inset = self.expression(node.args[3]) if len(node.args) == 4 else "16.0f"
                return ("([&]() -> CCNode* { auto gpyPanel = geode::NineSlice::createWithSpriteFrameName(" +
                        _cpp_string(texture.value) + ", geode::NineSlice::Insets{" + inset + ", " + inset + ", " + inset + ", " + inset +
                        "}); if (gpyPanel) gpyPanel->setContentSize(CCSizeMake(" + self.expression(node.args[1]) + ", " +
                        self.expression(node.args[2]) + ")); return gpyPanel; }())")
            if name == "search_field":
                if len(node.args) not in {1, 2} or node.keywords:
                    self.fail("geodepy.search_field expects width and optional placeholder.", node)
                width = self.expression(node.args[0])
                placeholder = self.expression(node.args[1]) if len(node.args) == 2 else _cpp_string("Search")
                return "geode::TextInput::create(static_cast<float>(" + width + "), " + placeholder + ")"
            if name == "list_view":
                if len(node.args) != 2 or node.keywords:
                    self.fail("geodepy.list_view expects width and height.", node)
                return "geode::ScrollLayer::create(CCSizeMake(" + self.expression(node.args[0]) + ", " + self.expression(node.args[1]) + "))"
            if name == "nine_slice":
                if len(node.args) not in {3, 4} or node.keywords:
                    self.fail("geodepy.nine_slice expects frame, width, height and optional inset.", node)
                frame = node.args[0]
                if not isinstance(frame, ast.Constant) or not isinstance(frame.value, str):
                    self.fail("geodepy.nine_slice frame must be a literal sprite-frame name.", frame)
                inset = self.expression(node.args[3]) if len(node.args) == 4 else "16.0f"
                return ("([&]() -> CCNode* { auto gpyNode = geode::NineSlice::createWithSpriteFrameName(" +
                        _cpp_string(frame.value) + ", geode::NineSlice::Insets{" + inset + ", " + inset + ", " + inset + ", " + inset +
                        "}); if (gpyNode) gpyNode->setContentSize(CCSizeMake(" + self.expression(node.args[1]) + ", " +
                        self.expression(node.args[2]) + ")); return gpyNode; }())")
            if name == "text_input":
                if not 1 <= len(node.args) <= 2 or node.keywords:
                    self.fail("geodepy.text_input expects width and optional placeholder.", node)
                width = self.expression(node.args[0])
                placeholder = self.expression(node.args[1]) if len(node.args) == 2 else _cpp_string("")
                return "geode::TextInput::create(static_cast<float>(" + width + "), " + placeholder + ")"
            if name == "scroll_layer":
                if len(node.args) != 2 or node.keywords:
                    self.fail("geodepy.scroll_layer expects width and height.", node)
                return "geode::ScrollLayer::create(CCSizeMake(" + self.expression(node.args[0]) + ", " + self.expression(node.args[1]) + "))"
            if name == "loading_spinner":
                if len(node.args) > 1 or node.keywords:
                    self.fail("geodepy.loading_spinner accepts an optional size.", node)
                size = self.expression(node.args[0]) if node.args else "32.0f"
                return "geode::LoadingSpinner::create(static_cast<float>(" + size + "))"
            if name == "clipboard_read":
                if node.args or node.keywords:
                    self.fail("geodepy.clipboard_read expects no arguments.", node)
                return "geode::utils::clipboard::read()"
            if name == "clipboard_write":
                if len(node.args) != 1 or node.keywords:
                    self.fail("geodepy.clipboard_write expects one text argument.", node)
                return "geode::utils::clipboard::write(" + self.expression(node.args[0]) + ")"
            if name in {"window_width", "window_height"}:
                if node.args or node.keywords:
                    self.fail(f"geodepy.{name} expects no arguments.", node)
                dimension = "width" if name == "window_width" else "height"
                return f"CCDirector::sharedDirector()->getWinSize().{dimension}"
            if name in {"mouse_x", "mouse_y"}:
                if node.args or node.keywords:
                    self.fail(f"geodepy.{name} expects no arguments.", node)
                component = "x" if name == "mouse_x" else "y"
                return f"geode::cocos::getMousePos().{component}"
            if name in {"random_int", "random_float"}:
                if len(node.args) != 2 or node.keywords:
                    self.fail(f"geodepy.{name} expects minimum and maximum arguments.", node)
                minimum, maximum = (self.expression(arg) for arg in node.args)
                if name == "random_int":
                    return f"({minimum} + (std::rand() % (({maximum}) - ({minimum}) + 1)))"
                return f"({minimum} + (static_cast<double>(std::rand()) / static_cast<double>(RAND_MAX)) * (({maximum}) - ({minimum})))"
            if name in {"center_x", "center_y"}:
                if node.args or node.keywords:
                    self.fail(f"geodepy.{name} expects no arguments.", node)
                dimension = "width" if name == "center_x" else "height"
                return f"(CCDirector::sharedDirector()->getWinSize().{dimension} / 2.0f)"
            if name in {"clamp", "lerp"}:
                if len(node.args) != 3 or node.keywords:
                    self.fail(f"geodepy.{name} expects exactly three numeric arguments.", node)
                a, b, c = (f"static_cast<double>({self.expression(arg)})" for arg in node.args)
                if name == "clamp":
                    return f"std::clamp({a}, {b}, {c})"
                return f"({a} + ({b} - {a}) * {c})"
            if name == "distance":
                if len(node.args) != 4 or node.keywords:
                    self.fail("geodepy.distance expects x1, y1, x2 and y2.", node)
                x1, y1, x2, y2 = (f"static_cast<double>({self.expression(arg)})" for arg in node.args)
                return f"std::hypot(({x2}) - ({x1}), ({y2}) - ({y1}))"
            if name == "random_chance":
                if len(node.args) != 1 or node.keywords:
                    self.fail("geodepy.random_chance expects one percentage from 0 to 100.", node)
                percent = self.expression(node.args[0])
                return f"(static_cast<double>(std::rand()) / (static_cast<double>(RAND_MAX) + 1.0) * 100.0 < std::clamp(static_cast<double>({percent}), 0.0, 100.0))"
            if name == "random_choice":
                if len(node.args) != 1 or node.keywords:
                    self.fail("geodepy.random_choice expects one local string list.", node)
                value = node.args[0]
                if not isinstance(value, ast.Name) or self.locals.get(value.id + "__type") != "std::vector<std::string>":
                    self.fail("geodepy.random_choice expects a local list containing strings.", node)
                vector = self.expression(value)
                return f"([&]() -> std::string {{ if ({vector}.empty()) return std::string{{}}; return {vector}[static_cast<std::size_t>(std::rand()) % {vector}.size()]; }}())"
            if name in {"get_mod_name", "get_mod_version", "get_mod_description", "get_mod_developers"}:
                if len(node.args) != 1 or node.keywords or not isinstance(node.args[0], ast.Constant) or not isinstance(node.args[0].value, str):
                    self.fail(f"geodepy.{name} expects one literal Geode mod ID.", node)
                mod_id = _cpp_string(node.args[0].value)
                getter = {"get_mod_name": "std::string(mod->getName())", "get_mod_version": "mod->getVersion().toVString()", "get_mod_description": "mod->getDescription().value_or(std::string{})", "get_mod_developers": "mod->getDevelopers()"}[name]
                if name == "get_mod_developers":
                    return "([&]() -> std::vector<std::string> { auto mod = Loader::get()->getInstalledMod(" + mod_id + "); return mod ? mod->getDevelopers() : std::vector<std::string>{}; }())"
                return "([&]() -> std::string { auto mod = Loader::get()->getInstalledMod(" + mod_id + "); return mod ? " + getter + " : std::string{}; }())"
            if name == "get_game_version":
                if node.args or node.keywords:
                    self.fail("geodepy.get_game_version expects no arguments.", node)
                return "Loader::get()->getGameVersion()"
            if name == "get_geode_version":
                if node.args or node.keywords:
                    self.fail("geodepy.get_geode_version expects no arguments.", node)
                return "Loader::get()->getVersion().toVString()"
            if name == "get_all_mods_count":
                if node.args or node.keywords:
                    self.fail("geodepy.get_all_mods_count expects no arguments.", node)
                return "static_cast<long long>(Loader::get()->getAllMods().size())"
            if name == "get_launch_flag":
                if len(node.args) != 1 or node.keywords or not isinstance(node.args[0], ast.Constant) or not isinstance(node.args[0].value, str):
                    self.fail("geodepy.get_launch_flag expects one literal launch flag name.", node)
                return "Loader::get()->getLaunchFlag(" + _cpp_string(node.args[0].value) + ")"
            if name in {"get_player_icon", "set_player_icon"}:
                icon_methods = {"cube": "Frame", "ship": "Ship", "ball": "Ball", "ufo": "Bird", "wave": "Dart", "robot": "Robot", "spider": "Spider", "swing": "Swing"}
                if not node.args or not isinstance(node.args[0], ast.Constant) or node.args[0].value not in icon_methods:
                    self.fail(f"geodepy.{name} expects a literal icon type: {', '.join(icon_methods)}.", node)
                method = icon_methods[node.args[0].value]
                if name == "get_player_icon":
                    if len(node.args) != 1 or node.keywords:
                        self.fail("geodepy.get_player_icon expects one icon type.", node)
                    return "GameManager::sharedState()->getPlayer" + method + "()"
                if len(node.args) != 2 or node.keywords:
                    self.fail("geodepy.set_player_icon expects an icon type and icon ID.", node)
                return "GameManager::sharedState()->setPlayer" + method + "(static_cast<int>(" + self.expression(node.args[1]) + "))"
            if name in {"get_player_color", "set_player_color"}:
                if name == "get_player_color":
                    if len(node.args) > 1 or node.keywords:
                        self.fail("geodepy.get_player_color accepts an optional slot (1 or 2).", node)
                    slot = node.args[0] if node.args else ast.Constant(1)
                else:
                    if len(node.args) != 2 or node.keywords:
                        self.fail("geodepy.set_player_color expects a slot (1 or 2) and color ID.", node)
                    slot = node.args[0]
                if not isinstance(slot, ast.Constant) or slot.value not in (1, 2):
                    self.fail("Player color slot must be the literal 1 or 2.", slot)
                method = "Color" if slot.value == 1 else "Color2"
                if name == "get_player_color":
                    return "GameManager::sharedState()->getPlayer" + method + "()"
                return "GameManager::sharedState()->setPlayer" + method + "(static_cast<int>(" + self.expression(node.args[1]) + "))"
            profile_methods = {
                "get_player_glow": ("getPlayerGlow", 0, "bool"),
                "set_player_glow": ("setPlayerGlow", 1, "void"),
                "get_player_trail": ("getPlayerStreak", 0, "int"),
                "set_player_trail": ("setPlayerStreak", 1, "void"),
                "set_player_ship_trail": ("setPlayerShipStreak", 1, "void"),
                "get_player_ship_fire": ("getPlayerShipFire", 0, "int"),
                "get_player_death_effect": ("getPlayerDeathEffect", 0, "int"),
                "set_player_death_effect": ("setPlayerDeathEffect", 1, "void"),
                "get_player_jetpack": ("getPlayerJetpack", 0, "int"),
                "set_player_jetpack": ("setPlayerJetpack", 1, "void"),
            }
            if name in profile_methods:
                method, count, return_type = profile_methods[name]
                if len(node.args) != count or node.keywords:
                    self.fail(f"geodepy.{name} expects {count} positional arguments.", node)
                args = "" if count == 0 else "static_cast<" + ("bool" if name == "set_player_glow" else "int") + ">(" + self.expression(node.args[0]) + ")"
                return "GameManager::sharedState()->" + method + "(" + args + ")"
            if name in {"get_game_variable", "set_game_variable", "get_int_game_variable", "set_int_game_variable"}:
                expected = {"get_game_variable": (1, 2), "set_game_variable": (2, 2), "get_int_game_variable": (1, 2), "set_int_game_variable": (2, 2)}[name]
                if not expected[0] <= len(node.args) <= expected[1] or node.keywords:
                    self.fail(f"geodepy.{name} expects {expected[0]} to {expected[1]} positional arguments.", node)
                key = self.expression(node.args[0])
                key_cpp = "(std::string(" + key + ")).c_str()"
                manager = "GameManager::sharedState()"
                if name == "get_game_variable":
                    default = self.expression(node.args[1]) if len(node.args) == 2 else "false"
                    return manager + "->getGameVariableDefault(" + key_cpp + ", static_cast<bool>(" + default + "))"
                if name == "set_game_variable":
                    return manager + "->setGameVariable(" + key_cpp + ", static_cast<bool>(" + self.expression(node.args[1]) + "))"
                if name == "get_int_game_variable":
                    default = self.expression(node.args[1]) if len(node.args) == 2 else "0"
                    return manager + "->getIntGameVariableDefault(" + key_cpp + ", static_cast<int>(" + default + "))"
                return manager + "->setIntGameVariable(" + key_cpp + ", static_cast<int>(" + self.expression(node.args[1]) + "))"
            if name in {"get_current_percent", "get_current_percent_int", "is_gameplay_active", "is_practice_mode"}:
                if node.args or node.keywords:
                    self.fail(f"geodepy.{name} expects no arguments.", node)
                play = "PlayLayer::get()"
                if name == "get_current_percent":
                    return "([&]() -> double { auto gpyPlayLayer = " + play + "; return gpyPlayLayer ? gpyPlayLayer->getCurrentPercent() : 0.0; }())"
                if name == "get_current_percent_int":
                    return "([&]() -> long long { auto gpyPlayLayer = " + play + "; return gpyPlayLayer ? gpyPlayLayer->getCurrentPercentInt() : 0; }())"
                if name == "is_gameplay_active":
                    return "([&]() -> bool { auto gpyPlayLayer = " + play + "; return gpyPlayLayer && gpyPlayLayer->isGameplayActive(); }())"
                return "([&]() -> bool { auto gpyPlayLayer = " + play + "; return gpyPlayLayer && gpyPlayLayer->m_isPracticeMode; }())"
            if name in {"get_player_x", "get_player_y", "get_player_speed", "is_player_dead", "is_player_on_ground", "is_player_dashing", "is_player_flying", "is_player_platformer"}:
                if len(node.args) > 1 or node.keywords:
                    self.fail(f"geodepy.{name} accepts an optional player index (1 or 2).", node)
                player_index = 1
                if node.args:
                    arg = node.args[0]
                    if not isinstance(arg, ast.Constant) or arg.value not in (1, 2):
                        self.fail(f"geodepy.{name} player index must be the literal 1 or 2.", arg)
                    player_index = arg.value
                member = "m_player1" if player_index == 1 else "m_player2"
                if name in {"get_player_x", "get_player_y", "get_player_speed"}:
                    getter = {"get_player_x": "getPositionX()", "get_player_y": "getPositionY()", "get_player_speed": "m_playerSpeed"}[name]
                    return "([&]() -> double { auto gpyPlayLayer = PlayLayer::get(); auto gpyPlayer = gpyPlayLayer ? gpyPlayLayer->" + member + " : nullptr; return gpyPlayer ? static_cast<double>(gpyPlayer->" + getter + ") : 0.0; }())"
                field = {"is_player_dead": "m_isDead", "is_player_on_ground": "m_isOnGround", "is_player_dashing": "m_isDashing", "is_player_platformer": "m_isPlatformer"}.get(name)
                access = "gpyPlayer->" + field if field else "gpyPlayer->isFlying()"
                return "([&]() -> bool { auto gpyPlayLayer = PlayLayer::get(); auto gpyPlayer = gpyPlayLayer ? gpyPlayLayer->" + member + " : nullptr; return gpyPlayer && " + access + "; }())"
            if name == "get_node_id":
                if len(node.args) != 2 or node.keywords or not all(isinstance(arg, ast.Constant) and isinstance(arg.value, str) for arg in node.args):
                    self.fail("geodepy.get_node_id expects literal layer and node-name strings.", node)
                try:
                    layer = getattr(_NODE_IDS, node.args[0].value)
                    try:
                        resolved = getattr(layer, node.args[1].value)
                    except AttributeError:
                        resolved = layer.get(node.args[1].value)
                    return _cpp_string(resolved)
                except (AttributeError, KeyError) as error:
                    self.fail(str(error), node, "GPY1400")
            if name == "is_mod_loaded":
                if len(node.args) != 1 or node.keywords or not isinstance(node.args[0], ast.Constant) or not isinstance(node.args[0].value, str):
                    self.fail("geodepy.is_mod_loaded expects one literal Geode mod ID.", node)
                return "Loader::get()->isModLoaded(" + _cpp_string(node.args[0].value) + ")"
            if name == "is_mod_installed":
                if len(node.args) != 1 or node.keywords or not isinstance(node.args[0], ast.Constant) or not isinstance(node.args[0].value, str):
                    self.fail("geodepy.is_mod_installed expects one literal Geode mod ID.", node)
                return "Loader::get()->isModInstalled(" + _cpp_string(node.args[0].value) + ")"

            if name == "imgui_begin_child":
                if len(node.args) not in {1, 3, 4} or node.keywords or not isinstance(node.args[0], ast.Constant) or not isinstance(node.args[0].value, str):
                    self.fail("imgui_begin_child expects a literal ID, optional width/height and optional border.", node)
                width = self.expression(node.args[1]) if len(node.args) >= 3 else "0.0f"
                height = self.expression(node.args[2]) if len(node.args) >= 3 else "0.0f"
                border = self.expression(node.args[3]) if len(node.args) == 4 else "false"
                return "ImGui::BeginChild(" + _cpp_string(node.args[0].value) + ", ImVec2(static_cast<float>(" + width + "), static_cast<float>(" + height + ")), (" + border + " ? ImGuiChildFlags_Borders : 0))"
            if name == "imgui_input_text":
                if len(node.args) != 2 or node.keywords or not isinstance(node.args[0], ast.Constant) or not isinstance(node.args[0].value, str):
                    self.fail("imgui_input_text expects a literal label and an existing local string variable.", node)
                value_node = node.args[1]
                if not isinstance(value_node, ast.Name) or self.infer_type(value_node) != "std::string":
                    self.fail("imgui_input_text value must be an existing local string variable.", node)
                variable = self.expression(value_node)
                return ("([&]() -> bool { char gpyBuffer[1024]{}; std::snprintf(gpyBuffer, sizeof(gpyBuffer), \"%s\", " +
                        variable + ".c_str()); bool gpyChanged = ImGui::InputText(" + _cpp_string(node.args[0].value) +
                        ", gpyBuffer, sizeof(gpyBuffer)); if (gpyChanged) " + variable + " = gpyBuffer; return gpyChanged; }())")
            if name == "imgui_input_text_hint":
                if len(node.args) != 3 or node.keywords or not all(isinstance(arg, ast.Constant) and isinstance(arg.value, str) for arg in node.args[:2]):
                    self.fail("imgui_input_text_hint expects literal label, literal hint and an existing local string variable.", node)
                value_node = node.args[2]
                if not isinstance(value_node, ast.Name) or self.infer_type(value_node) != "std::string":
                    self.fail("imgui_input_text_hint value must be an existing local string variable.", node)
                variable = self.expression(value_node)
                return ("([&]() -> bool { char gpyBuffer[1024]{}; std::snprintf(gpyBuffer, sizeof(gpyBuffer), \"%s\", " +
                        variable + ".c_str()); bool gpyChanged = ImGui::InputTextWithHint(" + _cpp_string(node.args[0].value) +
                        ", " + _cpp_string(node.args[1].value) + ", gpyBuffer, sizeof(gpyBuffer)); if (gpyChanged) " +
                        variable + " = gpyBuffer; return gpyChanged; }())")
            if name == "imgui_selectable":
                if len(node.args) not in {1, 2} or node.keywords or not isinstance(node.args[0], ast.Constant) or not isinstance(node.args[0].value, str):
                    self.fail("imgui_selectable expects a literal label and optional selected-state expression.", node)
                selected = self.expression(node.args[1]) if len(node.args) == 2 else "false"
                return "ImGui::Selectable(" + _cpp_string(node.args[0].value) + ", " + selected + ")"
            if name == "imgui_radio_button":
                if len(node.args) != 3 or node.keywords or not isinstance(node.args[0], ast.Constant) or not isinstance(node.args[0].value, str):
                    self.fail("imgui_radio_button expects a literal label, selected-index variable and option value.", node)
                selected = node.args[1]
                if not isinstance(selected, ast.Name) or self.infer_type(selected) != "long long":
                    self.fail("imgui_radio_button selected index must be an existing integer local variable.", selected)
                variable = self.expression(selected)
                value = self.expression(node.args[2])
                return ("([&]() -> bool { int gpySelected = static_cast<int>(" + variable +
                        "); bool gpyChanged = ImGui::RadioButton(" + _cpp_string(node.args[0].value) +
                        ", &gpySelected, static_cast<int>(" + value + ")); if (gpyChanged) " +
                        variable + " = gpySelected; return gpyChanged; }())")
            if name == "imgui_color_edit3":
                if len(node.args) != 4 or node.keywords or not isinstance(node.args[0], ast.Constant) or not isinstance(node.args[0].value, str):
                    self.fail("imgui_color_edit3 expects a literal label and three existing local float variables.", node)
                variables = []
                for value_node in node.args[1:]:
                    if not isinstance(value_node, ast.Name) or self.infer_type(value_node) != "double":
                        self.fail("imgui_color_edit3 RGB values must be existing local float variables.", value_node)
                    variables.append(self.expression(value_node))
                r, g, b = variables
                return ("([&]() -> bool { float gpyColor[3] = {static_cast<float>(" + r +
                        "), static_cast<float>(" + g + "), static_cast<float>(" + b +
                        ")}; bool gpyChanged = ImGui::ColorEdit3(" + _cpp_string(node.args[0].value) +
                        ", gpyColor); if (gpyChanged) { " + r + " = gpyColor[0]; " + g +
                        " = gpyColor[1]; " + b + " = gpyColor[2]; } return gpyChanged; }())")
            if name == "imgui_combo":
                if len(node.args) != 3 or node.keywords or not isinstance(node.args[0], ast.Constant) or not isinstance(node.args[0].value, str):
                    self.fail("imgui_combo expects a literal label, selected-index variable and local string list.", node)
                selected, items = node.args[1], node.args[2]
                if not isinstance(selected, ast.Name) or self.infer_type(selected) != "long long":
                    self.fail("imgui_combo selected index must be an existing integer local variable.", selected)
                if not isinstance(items, ast.Name) or self.infer_type(items) != "std::vector<std::string>":
                    self.fail("imgui_combo items must be an existing local string list.", items)
                selected_cpp, items_cpp = self.expression(selected), self.expression(items)
                return ("([&]() -> bool { int gpySelected = static_cast<int>(" + selected_cpp +
                        "); bool gpyChanged = ImGui::Combo(" + _cpp_string(node.args[0].value) +
                        ", &gpySelected, [](void* data, int index, const char** output) -> bool { auto& values = *static_cast<std::vector<std::string>*>(data); if (index < 0 || index >= static_cast<int>(values.size())) return false; *output = values[static_cast<size_t>(index)].c_str(); return true; }, &" +
                        items_cpp + ", static_cast<int>(" + items_cpp + ".size())); if (gpyChanged) " +
                        selected_cpp + " = gpySelected; return gpyChanged; }())")
            if name in {"imgui_begin_tab_bar", "imgui_begin_tab_item", "imgui_begin_table"}:
                if name == "imgui_begin_table":
                    if len(node.args) != 2 or node.keywords or not isinstance(node.args[0], ast.Constant) or not isinstance(node.args[0].value, str):
                        self.fail("imgui_begin_table expects a literal ID and column count.", node)
                    return "ImGui::BeginTable(" + _cpp_string(node.args[0].value) + ", static_cast<int>(" + self.expression(node.args[1]) + "), ImGuiTableFlags_Borders | ImGuiTableFlags_RowBg)"
                if len(node.args) != 1 or node.keywords or not isinstance(node.args[0], ast.Constant) or not isinstance(node.args[0].value, str):
                    self.fail(f"{name} expects one literal ID or label.", node)
                return ("ImGui::BeginTabBar(" if name == "imgui_begin_tab_bar" else "ImGui::BeginTabItem(") + _cpp_string(node.args[0].value) + ")"
            if name == "imgui_push_style_color":
                if len(node.args) not in {4, 5} or node.keywords or not isinstance(node.args[0], ast.Constant) or not isinstance(node.args[0].value, str):
                    self.fail("geodepy.imgui_push_style_color expects a color name and RGB(A) values.", node)
                colors = {"text":"Text","text_disabled":"TextDisabled","window_bg":"WindowBg","child_bg":"ChildBg","popup_bg":"PopupBg","border":"Border","frame_bg":"FrameBg","frame_bg_hovered":"FrameBgHovered","frame_bg_active":"FrameBgActive","title_bg":"TitleBg","title_bg_active":"TitleBgActive","button":"Button","button_hovered":"ButtonHovered","button_active":"ButtonActive","header":"Header","header_hovered":"HeaderHovered","header_active":"HeaderActive","check_mark":"CheckMark","slider_grab":"SliderGrab","slider_grab_active":"SliderGrabActive","separator":"Separator","scrollbar_bg":"ScrollbarBg","scrollbar_grab":"ScrollbarGrab","table_header_bg":"TableHeaderBg","table_border_strong":"TableBorderStrong","table_border_light":"TableBorderLight","table_row_bg":"TableRowBg","table_row_bg_alt":"TableRowBgAlt","nav_highlight":"NavHighlight","modal_window_dim_bg":"ModalWindowDimBg"}
                color = colors.get(node.args[0].value)
                if not color:
                    self.fail("Unknown ImGui color. Use names such as 'window_bg', 'text', 'button' or 'header_hovered'.", node)
                values = [self.expression(arg) for arg in node.args[1:]]
                if len(values) == 3: values.append("1.0")
                return "ImGui::PushStyleColor(ImGuiCol_" + color + ", ImVec4(" + ", ".join("static_cast<float>(" + value + ")" for value in values) + "))"
            if name == "imgui_pop_style_color":
                if len(node.args) > 1 or node.keywords:
                    self.fail("geodepy.imgui_pop_style_color accepts an optional count.", node)
                count = self.expression(node.args[0]) if node.args else "1"
                return "ImGui::PopStyleColor(static_cast<int>(" + count + "))"
            if name == "imgui_push_style_var":
                if len(node.args) != 2 or node.keywords or not isinstance(node.args[0], ast.Constant) or not isinstance(node.args[0].value, str):
                    self.fail("geodepy.imgui_push_style_var expects a style name and value.", node)
                variables = {"alpha":"Alpha","disabled_alpha":"DisabledAlpha","window_rounding":"WindowRounding","child_rounding":"ChildRounding","frame_rounding":"FrameRounding","popup_rounding":"PopupRounding","scrollbar_rounding":"ScrollbarRounding","grab_rounding":"GrabRounding","window_border_size":"WindowBorderSize","child_border_size":"ChildBorderSize","popup_border_size":"PopupBorderSize","frame_border_size":"FrameBorderSize","indent_spacing":"IndentSpacing","scrollbar_size":"ScrollbarSize","grab_min_size":"GrabMinSize"}
                variable = variables.get(node.args[0].value)
                if not variable:
                    self.fail("Unknown scalar ImGui style variable. See the GeodePy ImGui theming docs.", node)
                return "ImGui::PushStyleVar(ImGuiStyleVar_" + variable + ", static_cast<float>(" + self.expression(node.args[1]) + "))"
            if name == "imgui_push_style_var_vec2":
                if len(node.args) != 3 or node.keywords or not isinstance(node.args[0], ast.Constant) or not isinstance(node.args[0].value, str):
                    self.fail("geodepy.imgui_push_style_var_vec2 expects a style name and X/Y values.", node)
                variables = {"window_padding":"WindowPadding", "frame_padding":"FramePadding",
                             "item_spacing":"ItemSpacing", "item_inner_spacing":"ItemInnerSpacing",
                             "cell_padding":"CellPadding", "touch_extra_padding":"TouchExtraPadding",
                             "button_text_align":"ButtonTextAlign", "selectable_text_align":"SelectableTextAlign"}
                variable = variables.get(node.args[0].value)
                if not variable:
                    self.fail("Unknown two-dimensional ImGui style variable. See the GeodePy ImGui theming docs.", node)
                return "ImGui::PushStyleVar(ImGuiStyleVar_" + variable + ", ImVec2(static_cast<float>(" + self.expression(node.args[1]) + "), static_cast<float>(" + self.expression(node.args[2]) + ")))"
            if name == "imgui_pop_style_var":
                if len(node.args) > 1 or node.keywords:
                    self.fail("geodepy.imgui_pop_style_var accepts an optional count.", node)
                count = self.expression(node.args[0]) if node.args else "1"
                return "ImGui::PopStyleVar(static_cast<int>(" + count + "))"
            if name in {"imgui_set_next_window_pos", "imgui_set_cursor_pos"}:
                if len(node.args) != 2 or node.keywords:
                    self.fail(f"geodepy.{name} expects x and y.", node)
                method = "SetNextWindowPos" if name == "imgui_set_next_window_pos" else "SetCursorPos"
                return "ImGui::" + method + "(ImVec2(static_cast<float>(" + self.expression(node.args[0]) + "), static_cast<float>(" + self.expression(node.args[1]) + ")))"
            if name == "imgui_set_next_window_size_constraints":
                if len(node.args) != 4 or node.keywords:
                    self.fail("imgui_set_next_window_size_constraints expects min width/height and max width/height.", node)
                values = [self.expression(arg) for arg in node.args]
                return "ImGui::SetNextWindowSizeConstraints(ImVec2(static_cast<float>(" + values[0] + "), static_cast<float>(" + values[1] + ")), ImVec2(static_cast<float>(" + values[2] + "), static_cast<float>(" + values[3] + ")))"
            if name == "imgui_begin_disabled":
                if len(node.args) > 1 or node.keywords:
                    self.fail("imgui_begin_disabled accepts an optional bool.", node)
                enabled = self.expression(node.args[0]) if node.args else "true"
                return "ImGui::BeginDisabled(" + enabled + ")"
            if name == "imgui_push_id":
                if len(node.args) != 1 or node.keywords:
                    self.fail("imgui_push_id expects one string value.", node)
                value = self.expression(node.args[0])
                if self.infer_type(node.args[0]) == "std::string" and not (isinstance(node.args[0], ast.Constant) and isinstance(node.args[0].value, str)):
                    value += ".c_str()"
                return "ImGui::PushID(" + value + ")"
            if name == "imgui_set_next_window_bg_alpha":
                if len(node.args) != 1 or node.keywords:
                    self.fail("geodepy.imgui_set_next_window_bg_alpha expects one alpha value.", node)
                return "ImGui::SetNextWindowBgAlpha(static_cast<float>(" + self.expression(node.args[0]) + "))"
            if name == "imgui_text_colored":
                if len(node.args) not in {4, 5} or node.keywords:
                    self.fail("geodepy.imgui_text_colored expects text and RGB(A) values.", node)
                label_node = node.args[0]
                label = self.expression(label_node)
                if self.infer_type(label_node) == "std::string" and not (isinstance(label_node, ast.Constant) and isinstance(label_node.value, str)):
                    label += ".c_str()"
                values = [self.expression(arg) for arg in node.args[1:]]
                if len(values) == 3: values.append("1.0")
                return "ImGui::TextColored(ImVec4(" + ", ".join("static_cast<float>(" + value + ")" for value in values) + "), \"%s\", " + label + ")"
            if name in {"imgui_spacing", "imgui_bullet_text"}:
                if (name == "imgui_spacing" and (node.args or node.keywords)) or (name == "imgui_bullet_text" and (len(node.args) != 1 or node.keywords)):
                    self.fail(f"Invalid arguments for geodepy.{name}.", node)
                if name == "imgui_spacing": return "ImGui::Spacing()"
                label_node = node.args[0]
                label = self.expression(label_node)
                if self.infer_type(label_node) == "std::string" and not (isinstance(label_node, ast.Constant) and isinstance(label_node.value, str)): label += ".c_str()"
                return "ImGui::BulletText(\"%s\", " + label + ")"
            if name in {"imgui_indent", "imgui_unindent"}:
                if len(node.args) > 1 or node.keywords:
                    self.fail(f"geodepy.{name} accepts an optional amount.", node)
                amount = self.expression(node.args[0]) if node.args else "0.0f"
                return "ImGui::" + ("Indent" if name == "imgui_indent" else "Unindent") + "(static_cast<float>(" + amount + "))"
            if name in {"imgui_begin", "imgui_button", "imgui_collapsing_header"}:
                if len(node.args) != 1 or node.keywords:
                    self.fail(f"geodepy.{name} expects one label/title string.", node)
                label_node = node.args[0]
                label = self.expression(label_node)
                if self.infer_type(label_node) == "std::string" and not (
                    isinstance(label_node, ast.Constant) and isinstance(label_node.value, str)
                ):
                    label += ".c_str()"
                return {"imgui_begin": "ImGui::Begin", "imgui_button": "ImGui::Button",
                        "imgui_collapsing_header": "ImGui::CollapsingHeader"}[name] + "(" + label + ")"
            if name in {"imgui_checkbox", "imgui_slider_float", "imgui_slider_int"}:
                expected = 2 if name == "imgui_checkbox" else 4
                if len(node.args) != expected or node.keywords:
                    self.fail(f"geodepy.{name} expects {expected} positional arguments.", node)
                value_node = node.args[1]
                if not isinstance(value_node, ast.Name) or value_node.id not in self.locals:
                    self.fail(f"geodepy.{name} value must be an existing local variable.", node)
                required_type = "bool" if name == "imgui_checkbox" else ("double" if name == "imgui_slider_float" else "long long")
                if self.infer_type(value_node) != required_type:
                    self.fail(f"geodepy.{name} value must be a {required_type} local variable.", node)
                label_node = node.args[0]
                label = self.expression(label_node)
                if self.infer_type(label_node) == "std::string" and not (
                    isinstance(label_node, ast.Constant) and isinstance(label_node.value, str)
                ):
                    label += ".c_str()"
                args = [label, "&" + self.expression(value_node)]
                if name != "imgui_checkbox":
                    args.extend(self.expression(arg) for arg in node.args[2:])
                if name == "imgui_checkbox":
                    return "ImGui::Checkbox(" + ", ".join(args) + ")"
                if name == "imgui_slider_float":
                    local = self.expression(value_node)
                    return ("([&]() { float gpyImGuiValue = static_cast<float>(" + local + "); "
                            "bool gpyImGuiChanged = ImGui::SliderFloat(" + args[0] + ", &gpyImGuiValue, "
                            "static_cast<float>(" + args[2] + "), static_cast<float>(" + args[3] + ")); "
                            "if (gpyImGuiChanged) " + local + " = static_cast<double>(gpyImGuiValue); "
                            "return gpyImGuiChanged; }())")
                local = self.expression(value_node)
                return ("([&]() { int gpyImGuiValue = static_cast<int>(" + local + "); "
                        "bool gpyImGuiChanged = ImGui::SliderInt(" + args[0] + ", &gpyImGuiValue, "
                        "static_cast<int>(" + args[2] + "), static_cast<int>(" + args[3] + ")); "
                        "if (gpyImGuiChanged) " + local + " = static_cast<long long>(gpyImGuiValue); "
                        "return gpyImGuiChanged; }())")
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
            name = node.func.id
            if node.keywords:
                self.fail("Keyword arguments are not supported for native built-in functions.", node)
            args = [self.expression(arg) for arg in node.args]
            if name == "abs" and len(args) == 1:
                return "std::abs(" + args[0] + ")"
            if name in {"min", "max"} and len(args) >= 2:
                result = args[0]
                for value in args[1:]:
                    result = "std::" + name + "(" + result + ", " + value + ")"
                return result
            if name == "round" and len(args) == 1:
                return "std::round(" + args[0] + ")"
            if name == "pow" and len(args) == 2:
                return "std::pow(" + ", ".join(args) + ")"
            if name == "int" and len(args) == 1:
                return "static_cast<long long>(" + args[0] + ")"
            if name == "float" and len(args) == 1:
                return "static_cast<double>(" + args[0] + ")"
            if name == "bool" and len(args) == 1:
                return "static_cast<bool>(" + args[0] + ")"
            if name == "str" and len(args) == 1:
                if self.infer_type(node.args[0]) == "std::string":
                    return args[0]
                return "std::to_string(" + args[0] + ")"
            if name == "len" and len(args) == 1:
                value_type = self.infer_type(node.args[0])
                if value_type in {"std::string", "std::vector<std::string>", "std::vector<CCNode*>"}:
                    value = args[0]
                    if value_type == "std::string":
                        value = "std::string(" + value + ")"
                    return "static_cast<long long>(" + value + ".size())"
                self.fail("len() currently supports strings and GeodePy string/node lists.", node)
            if name in self.known_functions:
                return name + "(" + ", ".join(args) + ")"
            self.fail(f"Unsupported native built-in function: {name}().", node)
        if (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
                and isinstance(node.func.value, ast.Name) and node.func.value.id in self.node_handles
                and node.func.attr == "get_string"):
            if node.args or node.keywords:
                self.fail("node.get_string() expects no arguments.", node)
            return "([&]() { auto gpyInput = typeinfo_cast<geode::TextInput*>(" + self.locals[node.func.value.id] + "); return gpyInput ? gpyInput->getString() : std::string(); }())"
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and isinstance(node.func.value, ast.Name) and node.func.value.id == "geodepy" and node.func.attr in {"get_setting", "get_saved"}:
            name = node.func.attr
            if len(node.args) != 2 or node.keywords or not isinstance(node.args[0], ast.Constant) or not isinstance(node.args[0].value, str):
                self.fail(f"geodepy.{name} expects a literal key and a literal default value.", node)
            default = node.args[1]
            if not isinstance(default, ast.Constant) or not isinstance(default.value, (bool, int, float, str)):
                self.fail(f"geodepy.{name} default must be a literal bool, int, float or string.", node)
            cpp_type = ("bool" if isinstance(default.value, bool) else
                        "long long" if isinstance(default.value, int) else
                        "double" if isinstance(default.value, float) else "std::string")
            key = _cpp_string(node.args[0].value)
            if name == "get_setting":
                return f"(Mod::get()->hasSetting({key}) ? Mod::get()->getSettingValue<{cpp_type}>({key}) : {self.expression(default)})"
            return f"Mod::get()->getSavedValue<{cpp_type}>({key}, {self.expression(default)})"
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and isinstance(node.func.value, ast.Name) and node.func.value.id == "geodepy" and node.func.attr == "is_toggled":
            if len(node.args) != 1 or node.keywords or not isinstance(node.args[0], ast.Constant) or not isinstance(node.args[0].value, str):
                self.fail("geodepy.is_toggled expects one literal toggle ID.", node)
            toggle_id = _cpp_string(node.args[0].value)
            return "(static_cast<CCMenuItemToggler*>(this->getChildByIDRecursive(" + toggle_id + ")) && !static_cast<CCMenuItemToggler*>(this->getChildByIDRecursive(" + toggle_id + "))->isToggled())"
        if isinstance(node, ast.JoinedStr):
            fmt = ""
            args = []
            for value in node.values:
                if isinstance(value, ast.Constant) and isinstance(value.value, str):
                    fmt += value.value.replace("{", "{{").replace("}", "}}")
                elif isinstance(value, ast.FormattedValue):
                    if value.conversion not in {-1, 115}:
                        self.fail("Only default and !s f-string conversions are supported.", value)
                    if value.format_spec is not None:
                        if not isinstance(value.format_spec, ast.JoinedStr) or any(
                            not isinstance(part, ast.Constant) or not isinstance(part.value, str)
                            for part in value.format_spec.values
                        ):
                            self.fail("F-string format specifications must be literal strings.", value)
                        spec = "".join(part.value for part in value.format_spec.values)
                        fmt += "{:" + spec + "}"
                    else:
                        fmt += "{}"
                    args.append(self.expression(value.value))
                else:
                    self.fail("Unsupported f-string component.", value)
            if not args:
                return _cpp_string(fmt)
            return "fmt::format(" + ", ".join([_cpp_string(fmt), *args]) + ")"
        self.fail(f"Expression {type(node).__name__} is not supported by the native compiler.", node)

    def _call(self, call: ast.Call, indent: str, node: ast.AST) -> list[str]:
        # Allow direct chained handles such as geodepy.node("toggle-id").set_toggled(False).
        # The node-handle emitter below intentionally operates on named handles, so
        # materialize the lookup into a unique local and reuse that same code path.
        if (isinstance(call.func, ast.Attribute)
                and isinstance(call.func.value, ast.Call)
                and isinstance(call.func.value.func, ast.Attribute)
                and isinstance(call.func.value.func.value, ast.Name)
                and call.func.value.func.value.id == "geodepy"
                and call.func.value.func.attr == "node"):
            lookup = call.func.value
            if (len(lookup.args) != 1 or lookup.keywords
                    or not isinstance(lookup.args[0], ast.Constant)
                    or not isinstance(lookup.args[0].value, str)):
                self.fail("geodepy.node expects one literal node ID.", lookup)
            handle_name = f"gpyDirectNode_{getattr(node, 'lineno', 0)}"
            suffix = 2
            while handle_name in self.locals:
                handle_name = f"gpyDirectNode_{getattr(node, 'lineno', 0)}_{suffix}"
                suffix += 1
            self.locals[handle_name] = handle_name
            self.node_handles.add(handle_name)
            original_value = call.func.value
            call.func.value = ast.copy_location(ast.Name(id=handle_name, ctx=ast.Load()), original_value)
            try:
                emitted = self._call(call, indent, node)
            finally:
                call.func.value = original_value
                self.node_handles.discard(handle_name)
                self.locals.pop(handle_name, None)
            node_id = _cpp_string(lookup.args[0].value)
            return [indent + f"auto* {handle_name} = this->getChildByIDRecursive({node_id});", *emitted]
        if (isinstance(call.func, ast.Attribute) and isinstance(call.func.value, ast.Name)
                and call.func.value.id in self.node_handles):
            variable = self.locals[call.func.value.id]
            method = call.func.attr
            if method == "set_focus_callback":
                if len(call.args) != 1 or not isinstance(call.args[0], ast.Name):
                    self.fail("TextInput set_focus_callback expects a named @geodepy.on_text_focus function.", node)
                callback = re.sub(r"[^A-Za-z0-9_]", "_", call.args[0].id)
                return [indent + f"if ({variable}) {{ if (auto gpyInput = typeinfo_cast<geode::TextInput*>({variable})) gpyInput->setFocusCallback([](geode::TextInput::FocusState state) {{ gpy_text_focus_{callback}(state == geode::TextInput::FocusState::Focused); }}); }}"]
            if method in {"set_callback", "set_enter_callback"}:
                if len(call.args) != 1 or not isinstance(call.args[0], ast.Name):
                    self.fail(f"TextInput {method} expects a named @geodepy.on_text_change function.", node)
                callback = re.sub(r"[^A-Za-z0-9_]", "_", call.args[0].id)
                setter = "setCallback" if method == "set_callback" else "setEnterCallback"
                return [indent + f"if ({variable}) {{ if (auto gpyInput = typeinfo_cast<geode::TextInput*>({variable})) gpyInput->{setter}([](std::string const& value) {{ gpy_text_change_{callback}(value); }}); }}"]
            args = [self.expression(value) for value in call.args]
            if call.keywords:
                self.fail("Node handle methods do not accept keyword arguments.", node)
            expected = {"set_position": 2, "set_scale_xy": 2, "set_anchor": 2,
                        "set_content_size": 2, "set_color": 3, "move_to": 3,
                        "move_by": 3, "fade_to": 2, "scale_to": 2,
                        "scale_by": 2, "rotate_to": 2, "rotate_by": 2,
                        "tint_to": 4, "blink": 2, "jump_to": 5, "jump_by": 5,
                        "set_row_layout": 2, "set_column_layout": 2, "set_skew": 2,
                        "move_to_eased": 4, "move_by_eased": 4, "scale_to_eased": 3,
                        "fade_to_eased": 3, "rotate_to_eased": 3, "rotate_by_eased": 3,
                        "tint_to_eased": 5, "set_flip": 2, "set_flip_x": 1,
                        "set_flip_y": 1, "set_sprite_frame": 1, "set_label_text": 1,
                        "set_toggled": 1, "set_font_scale": 1,
                        "scale_by_eased": 3, "fade_in_eased": 2, "fade_out_eased": 2,
                        "set_text_color": 4, "set_placeholder_color": 4,
                        "set_caret_color": 4, "set_selection_color": 4,
                        "set_padding": 2, "set_caret_width": 1,
                        "set_alignment": 1, "set_common_filter": 1,
                        "set_placeholder": 1, "set_label": 1, "set_numeric_mode": 1,
                        "set_overflow_mode": 1, "set_stencil": 1,
                        "set_multiline": 1, "set_wrap": 1, "set_password_mode": 1,
                        "set_display_emojis": 1, "set_placeholder_scale": 1,
                        "set_scale_multiplier": 1, "set_button_touch_priority": 1, "set_touch_multiplier": 1, "set_button_selected_duration": 1, "set_button_unselected_duration": 1, "set_swallow_touches": 1, "set_drag_cancel_distance": 1, "set_move_offset": 2, "set_button_animation": 1, "set_button_enabled": 1, "set_list_primary_color": 3, "set_list_secondary_color": 3, "set_list_cell_opacity": 1, "set_list_border_color": 4, "set_keyboard_enabled": 1, "set_mouse_enabled": 1, "set_keypad_enabled": 1, "set_accelerometer_enabled": 1, "set_touch_priority": 1, "set_accelerometer_interval": 1, "set_cursor_pos": 1, "set_selection": 2, "set_inset_top": 1, "set_inset_right": 1, "set_inset_bottom": 1, "set_inset_left": 1, "set_nine_slice_scale_multiplier": 1, "set_slider_min": 1, "set_slider_max": 1, "set_slider_value": 1, "set_slider_percent": 1, "set_slider_snap_step": 1, "set_text_input_precision": 1, "set_label_precision": 1, "set_slider_touch_priority": 1, "link_text_input": 2, "link_label": 2, "set_slider_enabled": 1, "set_slider_read_only": 1, "set_slider_bypass": 1, "set_order_of_arrival": 1, "set_label_alignment": 1, "set_label_width": 1, "set_line_break_without_space": 1, "set_user_object": 2, "enable_touch_clipping": 1,
                        "enable_scroll_clipping": 1, "set_stealing_touches": 1,
                        "set_cancel_touch_limit": 1}.get(method, 1)
            if method in {"remove", "stop_actions", "focus", "unfocus", "unlink_text_input", "unlink_label", "scroll_to_top", "remove_all_children", "update_layout", "sort_children", "cleanup", "hide_background"}:
                expected = 0
            if method in {"fade_in", "fade_out", "scroll_to_from_top", "set_string", "set_filter", "set_max_char_count", "set_repeat_center", "enable_scroll_wheel", "set_default_list_layout", "set_placeholder", "set_label", "set_enabled", "set_numeric_mode", "set_multiline", "set_wrap", "set_password_mode", "set_display_emojis", "set_font_scale", "set_placeholder_scale", "set_scale_multiplier", "enable_touch_clipping", "enable_scroll_clipping", "set_stealing_touches", "set_cancel_touch_limit", "remove_child", "remove_child_by_tag", "remove_child_by_id", "set_user_flag", "set_scale_x", "set_scale_y", "set_rotation_x", "set_rotation_y", "set_skew_x", "set_skew_y", "set_tag", "set_cascade_opacity", "set_cascade_color", "set_position_x", "set_position_y", "set_vertex_z", "apply_scale", "ignore_anchor_point_for_position"}:
                expected = 1
            if method == "add_child":
                if len(args) not in {1, 2, 3}:
                    self.fail("node.add_child() expects child, optional z-order and optional tag.", node)
                expected = len(args)
            if method in {"add_scroll_child", "set_default_list_layout", "set_callback", "set_id"}:
                expected = 1
            if method in {"reorder_child", "insert_before", "insert_after"}:
                expected = 2
            if method == "set_user_flag":
                if len(args) not in {1, 2}:
                    self.fail("node.set_user_flag() expects an ID and optional enabled state.", node)
                expected = len(args)
            if method in {"set_scroll_content_size", "offset_position"}:
                expected = 2
            if len(args) != expected:
                self.fail(f"node.{method}() expects {expected} argument(s).", node)
            if method in {"set_touch_enabled", "set_keyboard_enabled", "set_mouse_enabled", "set_keypad_enabled", "set_accelerometer_enabled", "set_touch_priority", "set_accelerometer_interval"}:
                setters = {"set_touch_enabled": "setTouchEnabled", "set_keyboard_enabled": "setKeyboardEnabled", "set_mouse_enabled": "setMouseEnabled", "set_keypad_enabled": "setKeypadEnabled", "set_accelerometer_enabled": "setAccelerometerEnabled", "set_touch_priority": "setTouchPriority", "set_accelerometer_interval": "setAccelerometerInterval"}
                code = f"if (auto gpyLayer = typeinfo_cast<CCLayer*>({variable})) gpyLayer->{setters[method]}({args[0]});"
            elif method in {"set_inset_top", "set_inset_right", "set_inset_bottom", "set_inset_left", "set_nine_slice_scale_multiplier"}:
                setters = {"set_inset_top": "setInsetTop", "set_inset_right": "setInsetRight", "set_inset_bottom": "setInsetBottom", "set_inset_left": "setInsetLeft", "set_nine_slice_scale_multiplier": "setScaleMultiplier"}
                code = f"if (auto gpySlice = typeinfo_cast<geode::NineSlice*>({variable})) gpySlice->{setters[method]}(static_cast<float>({args[0]}));"
            elif method in {"set_text_input_precision", "set_label_precision", "set_slider_touch_priority"}:
                setters = {"set_text_input_precision": "setTextInputPrecision", "set_label_precision": "setLabelPrecision", "set_slider_touch_priority": "setTouchPriority"}
                code = f"if (auto gpySlider = typeinfo_cast<geode::SliderNode*>({variable})) gpySlider->{setters[method]}({args[0]});"
            elif method in {"link_text_input", "link_label"}:
                target_type = "geode::TextInput" if method == "link_text_input" else "geode::Label"
                setter = "linkTextInput" if method == "link_text_input" else "linkLabel"
                code = f"if (auto gpySlider = typeinfo_cast<geode::SliderNode*>({variable})) if (auto gpyTarget = typeinfo_cast<{target_type}*>({args[0]})) gpySlider->{setter}(gpyTarget, static_cast<unsigned int>({args[1]}));"
            elif method in {"set_slider_min", "set_slider_max", "set_slider_value", "set_slider_percent", "set_slider_snap_step", "set_slider_enabled", "set_slider_read_only", "set_slider_bypass"}:
                setters = {"set_slider_min": "setMin", "set_slider_max": "setMax", "set_slider_value": "setValue", "set_slider_percent": "setPercent", "set_slider_snap_step": "setSnapStep", "set_slider_enabled": "setEnabled", "set_slider_read_only": "setReadOnly", "set_slider_bypass": "setSliderBypass"}
                code = f"if (auto gpySlider = typeinfo_cast<geode::SliderNode*>({variable})) gpySlider->{setters[method]}({args[0]});"
            elif method == "set_cursor_pos":
                code = f"if (auto gpyInput = typeinfo_cast<geode::TextInput*>({variable})) gpyInput->setCursorPos(static_cast<int>({args[0]}));"
            elif method == "set_selection":
                code = f"if (auto gpyInput = typeinfo_cast<geode::TextInput*>({variable})) gpyInput->setSelection(static_cast<int>({args[0]}), static_cast<int>({args[1]}));"
            elif method == "unlink_text_input":
                code = f"if (auto gpySlider = typeinfo_cast<geode::SliderNode*>({variable})) gpySlider->unlinkTextInput();"
            elif method == "unlink_label":
                code = f"if (auto gpySlider = typeinfo_cast<geode::SliderNode*>({variable})) gpySlider->unlinkLabel();"
            elif method == "set_order_of_arrival":
                code = f"{variable}->setOrderOfArrival(static_cast<unsigned int>({args[0]}));"
            elif method == "set_label_alignment":
                alignment_node = call.args[0]
                alignments = {"left": "kCCTextAlignmentLeft", "center": "kCCTextAlignmentCenter", "right": "kCCTextAlignmentRight"}
                if not isinstance(alignment_node, ast.Constant) or alignment_node.value not in alignments:
                    self.fail("node.set_label_alignment() expects 'left', 'center', or 'right'.", node)
                code = f"if (auto gpyLabel = typeinfo_cast<CCLabelBMFont*>({variable})) gpyLabel->setAlignment({alignments[alignment_node.value]});"
            elif method == "set_label_width":
                code = f"if (auto gpyLabel = typeinfo_cast<CCLabelBMFont*>({variable})) gpyLabel->setWidth(static_cast<float>({args[0]}));"
            elif method == "set_line_break_without_space":
                code = f"if (auto gpyLabel = typeinfo_cast<CCLabelBMFont*>({variable})) gpyLabel->setLineBreakWithoutSpace({args[0]});"
            elif method == "set_user_object":
                key = args[0]
                if self.infer_type(call.args[0]) == "std::string":
                    key = "std::string(" + key + ")"
                code = f"if ({args[1]}) {variable}->setUserObject({key}, static_cast<CCObject*>({args[1]}));"
            elif method == "set_position":
                code = f"{variable}->setPosition(CCPointMake({args[0]}, {args[1]}));"
            elif method == "set_position_x":
                code = f"{variable}->setPositionX(static_cast<float>({args[0]}));"
            elif method == "set_position_y":
                code = f"{variable}->setPositionY(static_cast<float>({args[0]}));"
            elif method == "set_vertex_z":
                code = f"{variable}->setVertexZ(static_cast<float>({args[0]}));"
            elif method == "offset_position":
                code = f"{variable}->offsetPosition(static_cast<float>({args[0]}), static_cast<float>({args[1]}));"
            elif method == "apply_scale":
                code = f"{variable}->applyScale(static_cast<float>({args[0]}));"
            elif method == "ignore_anchor_point_for_position":
                code = f"{variable}->ignoreAnchorPointForPosition({args[0]});"
            elif method == "set_scale":
                code = f"{variable}->setScale({args[0]});"
            elif method == "set_scale_xy":
                code = f"{variable}->setScaleX({args[0]}); {variable}->setScaleY({args[1]});"
            elif method == "set_scale_x":
                code = f"{variable}->setScaleX({args[0]});"
            elif method == "set_scale_y":
                code = f"{variable}->setScaleY({args[0]});"
            elif method == "set_rotation_x":
                code = f"{variable}->setRotationX({args[0]});"
            elif method == "set_rotation_y":
                code = f"{variable}->setRotationY({args[0]});"
            elif method == "set_rotation":
                code = f"{variable}->setRotation({args[0]});"
            elif method == "set_visible":
                code = f"{variable}->setVisible({args[0]});"
            elif method == "set_anchor":
                code = f"{variable}->setAnchorPoint(CCPointMake({args[0]}, {args[1]}));"
            elif method == "set_content_size":
                code = f"{variable}->setContentSize(CCSizeMake({args[0]}, {args[1]}));"
            elif method == "set_z_order":
                code = f"{variable}->setZOrder({args[0]});"
            elif method == "set_opacity":
                code = f"if (auto gpyRGBA = typeinfo_cast<CCNodeRGBA*>({variable})) gpyRGBA->setOpacity(static_cast<GLubyte>({args[0]}));"
            elif method == "set_color":
                code = f"if (auto gpyRGBA = typeinfo_cast<CCNodeRGBA*>({variable})) gpyRGBA->setColor(ccColor3B{{static_cast<GLubyte>({args[0]}), static_cast<GLubyte>({args[1]}), static_cast<GLubyte>({args[2]})}});"
            elif method == "set_enabled":
                code = f"if (auto gpyInput = typeinfo_cast<geode::TextInput*>({variable})) gpyInput->setEnabled({args[0]}); else if (auto gpyItem = typeinfo_cast<CCMenuItem*>({variable})) gpyItem->setEnabled({args[0]});"
            elif method == "set_text":
                value = args[0]
                if isinstance(call.args[0], ast.Constant) and isinstance(call.args[0].value, str):
                    value = "std::string(" + value + ").c_str()"
                elif self.infer_type(call.args[0]) == "std::string":
                    value += ".c_str()"
                code = f"static_cast<CCLabelBMFont*>({variable})->setString({value});"
            elif method == "move_to":
                code = f"{variable}->runAction(CCMoveTo::create({args[0]}, CCPointMake({args[1]}, {args[2]})));"
            elif method == "move_by":
                code = f"{variable}->runAction(CCMoveBy::create({args[0]}, CCPointMake({args[1]}, {args[2]})));"
            elif method == "scale_to":
                code = f"{variable}->runAction(CCScaleTo::create({args[0]}, {args[1]}));"
            elif method == "scale_by":
                code = f"{variable}->runAction(CCScaleBy::create({args[0]}, {args[1]}));"
            elif method == "rotate_to":
                code = f"{variable}->runAction(CCRotateTo::create({args[0]}, {args[1]}));"
            elif method == "rotate_by":
                code = f"{variable}->runAction(CCRotateBy::create({args[0]}, {args[1]}));"
            elif method == "fade_to":
                code = f"{variable}->runAction(CCFadeTo::create({args[0]}, static_cast<GLubyte>({args[1]})));"
            elif method == "tint_to":
                code = f"{variable}->runAction(CCTintTo::create({args[0]}, static_cast<GLubyte>({args[1]}), static_cast<GLubyte>({args[2]}), static_cast<GLubyte>({args[3]})));"
            elif method == "blink":
                code = f"{variable}->runAction(CCBlink::create({args[0]}, {args[1]}));"
            elif method == "jump_to":
                code = f"{variable}->runAction(CCJumpTo::create({args[0]}, CCPointMake({args[1]}, {args[2]}), {args[3]}, {args[4]}));"
            elif method == "jump_by":
                code = f"{variable}->runAction(CCJumpBy::create({args[0]}, CCPointMake({args[1]}, {args[2]}), {args[3]}, {args[4]}));"
            elif method == "fade_in":
                code = f"{variable}->runAction(CCFadeIn::create({args[0]}));"
            elif method == "fade_out":
                code = f"{variable}->runAction(CCFadeOut::create({args[0]}));"
            elif method == "set_id":
                value = args[0] + (".c_str()" if self.infer_type(call.args[0]) == "std::string" else "")
                code = f"{variable}->setID({value});"
            elif method == "remove_all_children":
                code = f"{variable}->removeAllChildrenWithCleanup(true);"
            elif method == "add_child":
                if len(args) == 1:
                    code = f"if ({args[0]}) {variable}->addChild({args[0]});"
                elif len(args) == 2:
                    code = f"if ({args[0]}) {variable}->addChild({args[0]}, static_cast<int>({args[1]}));"
                else:
                    code = f"if ({args[0]}) {variable}->addChild({args[0]}, static_cast<int>({args[1]}), static_cast<int>({args[2]}));"
            elif method == "remove_child":
                code = f"if ({args[0]}) {variable}->removeChild({args[0]}, true);"
            elif method == "remove_child_by_tag":
                code = f"{variable}->removeChildByTag(static_cast<int>({args[0]}), true);"
            elif method == "remove_child_by_id":
                code = f"{variable}->removeChildByID({args[0]});"
            elif method == "insert_before":
                code = f"if ({args[0]}) {variable}->insertBefore({args[0]}, {args[1]});"
            elif method == "insert_after":
                code = f"if ({args[0]}) {variable}->insertAfter({args[0]}, {args[1]});"
            elif method == "set_user_flag":
                state = args[1] if len(args) == 2 else "true"
                code = f"{variable}->setUserFlag({args[0]}, {state});"
            elif method == "reorder_child":
                code = f"if ({args[0]}) {variable}->reorderChild({args[0]}, static_cast<int>({args[1]}));"
            elif method == "sort_children":
                code = f"{variable}->sortAllChildren();"
            elif method == "cleanup":
                code = f"{variable}->cleanup();"
            elif method == "add_scroll_child":
                code = f"if (auto gpyScroll = typeinfo_cast<geode::ScrollLayer*>({variable})) if (gpyScroll->m_contentLayer && {args[0]}) gpyScroll->m_contentLayer->addChild({args[0]});"
            elif method == "set_default_list_layout":
                code = f"if (auto gpyScroll = typeinfo_cast<geode::ScrollLayer*>({variable})) if (gpyScroll->m_contentLayer) gpyScroll->m_contentLayer->setLayout(geode::ScrollLayer::createDefaultListLayout(static_cast<float>({args[0]})));"
            elif method == "set_scroll_content_size":
                code = f"if (auto gpyScroll = typeinfo_cast<geode::ScrollLayer*>({variable})) if (gpyScroll->m_contentLayer) gpyScroll->m_contentLayer->setContentSize(CCSizeMake({args[0]}, {args[1]}));"
            elif method == "set_string":
                value = args[0] + (".c_str()" if self.infer_type(call.args[0]) == "std::string" else "")
                code = f"if (auto gpyInput = typeinfo_cast<geode::TextInput*>({variable})) gpyInput->setString({value});"
            elif method == "set_filter":
                value = args[0] + (".c_str()" if self.infer_type(call.args[0]) == "std::string" else "")
                code = f"if (auto gpyInput = typeinfo_cast<geode::TextInput*>({variable})) gpyInput->setFilter({value});"
            elif method == "set_max_char_count":
                code = f"if (auto gpyInput = typeinfo_cast<geode::TextInput*>({variable})) gpyInput->setMaxCharCount(static_cast<size_t>({args[0]}));"
            elif method == "focus":
                code = f"if (auto gpyInput = typeinfo_cast<geode::TextInput*>({variable})) gpyInput->focus();"
            elif method == "unfocus":
                code = f"if (auto gpyInput = typeinfo_cast<geode::TextInput*>({variable})) gpyInput->unfocus();"
            elif method == "scroll_to_top":
                code = f"if (auto gpyScroll = typeinfo_cast<geode::ScrollLayer*>({variable})) gpyScroll->scrollToTop();"
            elif method == "scroll_to_from_top":
                code = f"if (auto gpyScroll = typeinfo_cast<geode::ScrollLayer*>({variable})) gpyScroll->scrollToFromTop({args[0]});"
            elif method == "enable_scroll_wheel":
                code = f"if (auto gpyScroll = typeinfo_cast<geode::ScrollLayer*>({variable})) gpyScroll->enableScrollWheel({args[0]});"
            elif method == "set_repeat_center":
                code = f"if (auto gpyNineSlice = typeinfo_cast<geode::NineSlice*>({variable})) gpyNineSlice->setRepeatCenter({args[0]});"
            elif method == "stop_actions":
                code = f"{variable}->stopAllActions();"
            elif method == "remove":
                code = f"{variable}->removeFromParentAndCleanup(true);"
            elif method == "set_row_layout":
                code = f"{variable}->setLayout(geode::RowLayout::create()->setGap(static_cast<float>({args[0]}))->setGrowCrossAxis({args[1]})); {variable}->updateLayout();"
            elif method == "set_column_layout":
                code = f"{variable}->setLayout(geode::ColumnLayout::create()->setGap(static_cast<float>({args[0]}))->setGrowCrossAxis({args[1]})); {variable}->updateLayout();"
            elif method == "update_layout":
                code = f"{variable}->updateLayout();"
            elif method == "set_skew":
                code = f"{variable}->setSkewX(static_cast<float>({args[0]})); {variable}->setSkewY(static_cast<float>({args[1]}));"
            elif method == "set_tag":
                code = f"{variable}->setTag(static_cast<int>({args[0]}));"
            elif method == "move_to_eased":
                code = f"{variable}->runAction(CCEaseInOut::create(CCMoveTo::create(static_cast<float>({args[0]}), CCPointMake({args[1]}, {args[2]})), static_cast<float>({args[3]})));"
            elif method == "move_by_eased":
                code = f"{variable}->runAction(CCEaseInOut::create(CCMoveBy::create(static_cast<float>({args[0]}), CCPointMake({args[1]}, {args[2]})), static_cast<float>({args[3]})));"
            elif method == "scale_to_eased":
                code = f"{variable}->runAction(CCEaseInOut::create(CCScaleTo::create(static_cast<float>({args[0]}), static_cast<float>({args[1]})), static_cast<float>({args[2]})));"
            elif method == "fade_to_eased":
                code = f"{variable}->runAction(CCEaseInOut::create(CCFadeTo::create(static_cast<float>({args[0]}), static_cast<GLubyte>({args[1]})), static_cast<float>({args[2]})));"
            elif method == "rotate_to_eased":
                code = f"{variable}->runAction(CCEaseInOut::create(CCRotateTo::create(static_cast<float>({args[0]}), static_cast<float>({args[1]})), static_cast<float>({args[2]})));"
            elif method == "rotate_by_eased":
                code = f"{variable}->runAction(CCEaseInOut::create(CCRotateBy::create(static_cast<float>({args[0]}), static_cast<float>({args[1]})), static_cast<float>({args[2]})));"
            elif method == "tint_to_eased":
                code = f"{variable}->runAction(CCEaseInOut::create(CCTintTo::create(static_cast<float>({args[0]}), static_cast<GLubyte>({args[1]}), static_cast<GLubyte>({args[2]}), static_cast<GLubyte>({args[3]})), static_cast<float>({args[4]})));"
            elif method == "fade_in":
                code = f"{variable}->runAction(CCFadeIn::create(static_cast<float>({args[0]})));"
            elif method == "fade_out":
                code = f"{variable}->runAction(CCFadeOut::create(static_cast<float>({args[0]})));"
            elif method == "set_flip":
                code = f"if (auto gpySprite = typeinfo_cast<CCSprite*>({variable})) {{ gpySprite->setFlipX({args[0]}); gpySprite->setFlipY({args[1]}); }}"
            elif method == "set_flip_x":
                code = f"if (auto gpySprite = typeinfo_cast<CCSprite*>({variable})) gpySprite->setFlipX({args[0]});"
            elif method == "set_flip_y":
                code = f"if (auto gpySprite = typeinfo_cast<CCSprite*>({variable})) gpySprite->setFlipY({args[0]});"
            elif method == "set_sprite_frame":
                frame = args[0] + (".c_str()" if self.infer_type(call.args[0]) == "std::string" else "")
                code = f"if (auto gpySprite = typeinfo_cast<CCSprite*>({variable})) {{ auto gpyFrame = CCSpriteFrameCache::sharedSpriteFrameCache()->spriteFrameByName({frame}); if (gpyFrame) gpySprite->setDisplayFrame(gpyFrame); }}"
            elif method == "set_label_text":
                value = args[0] + (".c_str()" if self.infer_type(call.args[0]) == "std::string" else "")
                code = f"if (auto gpyLabel = typeinfo_cast<CCLabelBMFont*>({variable})) gpyLabel->setString({value});"
            elif method == "set_toggled":
                code = f"if (auto gpyToggle = typeinfo_cast<CCMenuItemToggler*>({variable})) gpyToggle->toggle({args[0]});"
            elif method == "set_font_scale":
                code = f"if (auto gpyInput = typeinfo_cast<geode::TextInput*>({variable})) gpyInput->setFontScale(static_cast<float>({args[0]}));"
            elif method in {"set_text_color", "set_placeholder_color", "set_caret_color", "set_selection_color"}:
                setter = {"set_text_color": "setTextColor", "set_placeholder_color": "setPlaceholderColor", "set_caret_color": "setCaretColor", "set_selection_color": "setSelectionColor"}[method]
                code = f"if (auto gpyInput = typeinfo_cast<geode::TextInput*>({variable})) gpyInput->{setter}(ccColor4B{{static_cast<GLubyte>({args[0]}), static_cast<GLubyte>({args[1]}), static_cast<GLubyte>({args[2]}), static_cast<GLubyte>({args[3]})}});"
            elif method == "set_padding":
                code = f"if (auto gpyInput = typeinfo_cast<geode::TextInput*>({variable})) gpyInput->setPadding(CCPointMake(static_cast<float>({args[0]}), static_cast<float>({args[1]})));"
            elif method == "set_caret_width":
                code = f"if (auto gpyInput = typeinfo_cast<geode::TextInput*>({variable})) gpyInput->setCaretWidth(static_cast<float>({args[0]}));"
            elif method == "set_alignment":
                alignment_node = call.args[0]
                alignments = {"left": "Left", "center": "Center", "right": "Right", "justify": "Justify"}
                if not isinstance(alignment_node, ast.Constant) or alignment_node.value not in alignments:
                    self.fail("node.set_alignment() expects 'left', 'center', 'right', or 'justify'.", node)
                code = f"if (auto gpyInput = typeinfo_cast<geode::TextInput*>({variable})) gpyInput->setAlignment(geode::Label::Alignment::{alignments[alignment_node.value]});"
            elif method == "set_common_filter":
                filter_node = call.args[0]
                filters = {"none": "None", "uint": "Uint", "lowercase": "Lowercase", "uppercase": "Uppercase", "latin": "Latin", "cyrillic": "Cyrillic", "greek": "Greek", "emoji": "Emoji", "hex": "Hex", "hyphen": "Hyphen", "dot": "Dot", "underscore": "Underscore", "space": "Space", "plus": "Plus", "slash": "Slash", "equals": "Equals", "printable": "Printable", "printable_ext": "PrintableExt", "int": "Int", "ufloat": "UFloat", "float": "Float", "alphabetic": "Alphabetic", "alphanumeric": "Alphanumeric", "id": "ID", "name": "Name", "base64_normal": "Base64Normal", "base64_url": "Base64URL", "text": "Text", "text_emojis": "TextEmojis", "any": "Any"}
                if not isinstance(filter_node, ast.Constant) or filter_node.value not in filters:
                    self.fail("node.set_common_filter() expects a supported filter name such as 'text', 'int', or 'alphanumeric'.", node)
                code = f"if (auto gpyInput = typeinfo_cast<geode::TextInput*>({variable})) gpyInput->setCommonFilter(geode::CommonFilter::{filters[filter_node.value]});"
            elif method == "hide_background":
                code = f"if (auto gpyInput = typeinfo_cast<geode::TextInput*>({variable})) gpyInput->hideBG();"
            elif method == "set_overflow_mode":
                mode_node = call.args[0]
                modes = {"clip": "Clip", "scale": "Scale"}
                if not isinstance(mode_node, ast.Constant) or mode_node.value not in modes:
                    self.fail("node.set_overflow_mode() expects 'clip' or 'scale'.", node)
                code = f"if (auto gpyInput = typeinfo_cast<geode::TextInput*>({variable})) gpyInput->setOverflowMode(geode::TextInput::OverflowMode::{modes[mode_node.value]});"
            elif method == "set_stencil":
                code = f"if (auto gpyScroll = typeinfo_cast<geode::ScrollLayer*>({variable})) gpyScroll->setStencil({args[0]});"
            elif method == "set_placeholder":
                value = args[0] + (".c_str()" if self.infer_type(call.args[0]) == "std::string" else "")
                code = f"if (auto gpyInput = typeinfo_cast<geode::TextInput*>({variable})) gpyInput->setPlaceholder({value});"
            elif method == "set_label":
                value = args[0] + (".c_str()" if self.infer_type(call.args[0]) == "std::string" else "")
                code = f"if (auto gpyInput = typeinfo_cast<geode::TextInput*>({variable})) gpyInput->setLabel({value});"
            elif method == "set_numeric_mode":
                code = f"if (auto gpyInput = typeinfo_cast<geode::TextInput*>({variable})) gpyInput->setNumericMode({args[0]});"
            elif method == "set_multiline":
                code = f"if (auto gpyInput = typeinfo_cast<geode::TextInput*>({variable})) gpyInput->setMultiline({args[0]});"
            elif method == "set_wrap":
                code = f"if (auto gpyInput = typeinfo_cast<geode::TextInput*>({variable})) gpyInput->setWrap({args[0]});"
            elif method == "set_password_mode":
                code = f"if (auto gpyInput = typeinfo_cast<geode::TextInput*>({variable})) gpyInput->setPasswordMode({args[0]});"
            elif method == "set_display_emojis":
                code = f"if (auto gpyInput = typeinfo_cast<geode::TextInput*>({variable})) gpyInput->setDisplayEmojis({args[0]});"
            elif method == "set_placeholder_scale":
                code = f"if (auto gpyInput = typeinfo_cast<geode::TextInput*>({variable})) gpyInput->setPlaceholderScale(static_cast<float>({args[0]}));"
            elif method == "set_scale_multiplier":
                code = f"if (auto gpyButton = typeinfo_cast<geode::Button*>({variable})) gpyButton->setScaleMultiplier(static_cast<float>({args[0]}));"
            elif method in {"set_button_touch_priority", "set_touch_multiplier", "set_button_selected_duration", "set_button_unselected_duration", "set_swallow_touches", "set_drag_cancel_distance", "set_button_enabled"}:
                setters = {"set_button_touch_priority": "setTouchPriority", "set_touch_multiplier": "setTouchMultiplier", "set_button_selected_duration": "setSelectedDuration", "set_button_unselected_duration": "setUnselectedDuration", "set_swallow_touches": "setSwallowTouches", "set_drag_cancel_distance": "setDragCancelDistance", "set_button_enabled": "setEnabled"}
                code = f"if (auto gpyButton = typeinfo_cast<geode::Button*>({variable})) gpyButton->{setters[method]}({args[0]});"
            elif method == "set_move_offset":
                code = f"if (auto gpyButton = typeinfo_cast<geode::Button*>({variable})) gpyButton->setMoveOffset(CCPointMake(static_cast<float>({args[0]}), static_cast<float>({args[1]})));"
            elif method in {"set_list_primary_color", "set_list_secondary_color"}:
                setter = "setPrimaryCellColor" if method == "set_list_primary_color" else "setSecondaryCellColor"
                code = f"if (auto gpyList = typeinfo_cast<geode::ListView*>({variable})) gpyList->{setter}(ccColor3B{{static_cast<GLubyte>({args[0]}), static_cast<GLubyte>({args[1]}), static_cast<GLubyte>({args[2]})}});"
            elif method == "set_list_cell_opacity":
                code = f"if (auto gpyList = typeinfo_cast<geode::ListView*>({variable})) gpyList->setCellOpacity(static_cast<GLubyte>({args[0]}));"
            elif method == "set_list_border_color":
                code = f"if (auto gpyList = typeinfo_cast<geode::ListView*>({variable})) gpyList->setCellBorderColor(ccColor4B{{static_cast<GLubyte>({args[0]}), static_cast<GLubyte>({args[1]}), static_cast<GLubyte>({args[2]}), static_cast<GLubyte>({args[3]})}});"
            elif method == "set_button_animation":
                animation_node = call.args[0]
                animations = {"none": "geode::Button::AnimationType::None", "scale": "geode::Button::AnimationType::Scale", "move": "geode::Button::AnimationType::Move"}
                if not isinstance(animation_node, ast.Constant) or animation_node.value not in animations:
                    self.fail("node.set_button_animation() expects 'none', 'scale', or 'move'.", node)
                code = f"if (auto gpyButton = typeinfo_cast<geode::Button*>({variable})) gpyButton->setAnimationType({animations[animation_node.value]});"
            elif method == "enable_touch_clipping":
                code = f"if (auto gpyScroll = typeinfo_cast<geode::ScrollLayer*>({variable})) gpyScroll->enableTouchClipping({args[0]});"
            elif method == "enable_scroll_clipping":
                code = f"if (auto gpyScroll = typeinfo_cast<geode::ScrollLayer*>({variable})) gpyScroll->enableScrollClipping({args[0]});"
            elif method == "set_stealing_touches":
                code = f"if (auto gpyScroll = typeinfo_cast<geode::ScrollLayer*>({variable})) gpyScroll->setStealingTouches({args[0]});"
            elif method == "set_cancel_touch_limit":
                code = f"if (auto gpyScroll = typeinfo_cast<geode::ScrollLayer*>({variable})) gpyScroll->setCancelTouchLimit(static_cast<float>({args[0]}));"
            elif method == "scale_by_eased":
                code = f"{variable}->runAction(CCEaseInOut::create(CCScaleBy::create(static_cast<float>({args[0]}), static_cast<float>({args[1]})), static_cast<float>({args[2]})));"
            elif method == "fade_in_eased":
                code = f"{variable}->runAction(CCEaseInOut::create(CCFadeIn::create(static_cast<float>({args[0]})), static_cast<float>({args[1]})));"
            elif method == "fade_out_eased":
                code = f"{variable}->runAction(CCEaseInOut::create(CCFadeOut::create(static_cast<float>({args[0]})), static_cast<float>({args[1]})));"
            
            elif method == "set_cascade_color":
                code = f"if (auto gpyRGBA = typeinfo_cast<CCNodeRGBA*>({variable})) gpyRGBA->setCascadeColorEnabled({args[0]});"
            elif method == "set_cascade_opacity":
                code = f"if (auto gpyRGBA = typeinfo_cast<CCNodeRGBA*>({variable})) gpyRGBA->setCascadeOpacityEnabled({args[0]});"
            elif method == "set_tag":
                code = f"{variable}->setTag(static_cast<int>({args[0]}));"
            elif method == "set_skew_x":
                code = f"{variable}->setSkewX(static_cast<float>({args[0]}));"
            elif method == "set_skew_y":
                code = f"{variable}->setSkewY(static_cast<float>({args[0]}));"
            else:
                self.fail(f"node.{method}() is not a supported Cocos2d operation.", node)
            return [indent + f"if ({variable}) {{ {code} }}"]
        if isinstance(call.func, ast.Name) and call.func.id in self.known_functions:
            return [indent + self.expression(call) + ";"]
        if (isinstance(call.func, ast.Attribute) and isinstance(call.func.value, ast.Attribute)
                and call.func.value.attr == "servers" and isinstance(call.func.value.value, ast.Name)
                and call.func.value.value.id == "geodepy"):
            return [indent + self.expression(call) + ";"]
        if not isinstance(call.func, ast.Attribute) or not isinstance(call.func.value, ast.Name) or call.func.value.id != "geodepy":
            self.fail("Only supported GeodePy API calls, compiled helper functions and node handle methods are allowed in callbacks.", node, code="GPY1004")
        name = call.func.attr
        if name in {
            "get_game_variable", "set_game_variable", "get_int_game_variable", "set_int_game_variable",
            "get_current_percent", "get_current_percent_int", "is_gameplay_active", "is_practice_mode",
            "get_player_x", "get_player_y", "get_player_speed", "is_player_dead",
            "is_player_on_ground", "is_player_dashing", "is_player_flying", "is_player_platformer", "get_player_icon", "set_player_icon", "get_player_color", "set_player_color", "get_player_glow", "set_player_glow", "get_player_trail", "set_player_trail", "set_player_ship_trail", "get_player_ship_fire", "get_player_death_effect", "set_player_death_effect", "get_player_jetpack", "set_player_jetpack",
        }:
            return [indent + self.expression(call) + ";"]
        if name == "set_mouse_position":
            if len(call.args) != 2 or call.keywords:
                self.fail("geodepy.set_mouse_position expects x and y coordinates.", node)
            x, y = (self.expression(value) for value in call.args)
            return [indent + f"geode::cocos::setMousePos(CCPointMake({x}, {y}));"]
        if name == "clipboard_write":
            if len(call.args) != 1 or call.keywords:
                self.fail("geodepy.clipboard_write expects one text argument.", node)
            return [indent + "geode::utils::clipboard::write(" + self.expression(call.args[0]) + ");"]
        if name in {"exit_game", "restart_game"}:
            if len(call.args) > 1 or call.keywords:
                self.fail(f"geodepy.{name} accepts one optional save flag.", node)
            save = self.expression(call.args[0]) if call.args else "true"
            action = "exit" if name == "exit_game" else "restart"
            return [indent + f"geode::utils::game::{action}({save});"]
        if name in {"json_set", "json_set_string", "json_set_int", "json_set_number", "json_set_bool"}:
            if len(call.args) != 3 or call.keywords or not isinstance(call.args[1], ast.Constant) or not isinstance(call.args[1].value, str):
                self.fail(f"geodepy.{name} expects a JSON object, literal key and value.", node)
            value, key, item = (self.expression(arg) for arg in call.args)
            return [indent + value + "[" + key + "] = " + item + ";"]
        if name == "json_push":
            if len(call.args) != 2 or call.keywords:
                self.fail("geodepy.json_push expects a JSON array and value.", node)
            return [indent + self.expression(call.args[0]) + ".push(" + self.expression(call.args[1]) + ");"]
        if name == "preload_sound":
            if len(call.args) != 1 or call.keywords or not isinstance(call.args[0], ast.Constant) or not isinstance(call.args[0].value, str):
                self.fail("preload_sound expects one literal resource path.", node)
            return [indent + "FMODAudioEngine::sharedEngine()->preloadEffect(" + self.expression(call.args[0]) + ");"]
        if name == "preload_music":
            if not 1 <= len(call.args) <= 3 or call.keywords or not isinstance(call.args[0], ast.Constant) or not isinstance(call.args[0].value, str):
                self.fail("preload_music expects a literal path and optional no_release and music_id.", node)
            values = [self.expression(arg) for arg in call.args]
            values += ["false", "0"][len(values)-1:]
            return [indent + "FMODAudioEngine::sharedEngine()->preloadMusic(" + ", ".join(values) + ");"]
        if name == "play_music":
            if not 1 <= len(call.args) <= 4 or call.keywords or not isinstance(call.args[0], ast.Constant) or not isinstance(call.args[0].value, str):
                self.fail("play_music expects a literal path and optional loop, fade_in and channel.", node)
            values = [self.expression(arg) for arg in call.args]
            values += ["true", "0.0f", "0"][len(values)-1:]
            return [indent + "FMODAudioEngine::sharedEngine()->playMusic(" + ", ".join(values) + ");"]
        if name == "stop_music":
            if len(call.args) > 1 or call.keywords:
                self.fail("stop_music accepts an optional channel ID.", node)
            channel = self.expression(call.args[0]) if call.args else "0"
            return [indent + "FMODAudioEngine::sharedEngine()->stopMusic(static_cast<int>(" + channel + "));"]
        if name in {"set_music_volume", "set_sound_volume"}:
            if len(call.args) != 1 or call.keywords:
                self.fail(f"{name} expects one volume value.", node)
            method = "setBackgroundMusicVolume" if name == "set_music_volume" else "setEffectsVolume"
            return [indent + "FMODAudioEngine::sharedEngine()->" + method + "(static_cast<float>(" + self.expression(call.args[0]) + "));"]
        if name == "load_sprite_sheet":
            if len(call.args) != 1 or call.keywords or not isinstance(call.args[0], ast.Constant) or not isinstance(call.args[0].value, str):
                self.fail("load_sprite_sheet expects one literal plist path.", node)
            return [indent + "CCSpriteFrameCache::sharedSpriteFrameCache()->addSpriteFramesWithFile(" + self.expression(call.args[0]) + ");"]
        if name == "markdown_popup":
            if len(call.args) != 5 or call.keywords or not isinstance(call.args[2], ast.Name):
                self.fail("markdown_popup expects title, markdown, named @geodepy.on_confirm callback, confirm label and cancel label.", node)
            if not all(isinstance(value, ast.Constant) and isinstance(value.value, str) for value in (call.args[3], call.args[4])):
                self.fail("Markdown popup button labels must be literal strings.", node)
            title = self.expression(call.args[0])
            if self.infer_type(call.args[0]) == "std::string" and not (isinstance(call.args[0], ast.Constant) and isinstance(call.args[0].value, str)):
                title += ".c_str()"
            callback = re.sub(r"[^A-Za-z0-9_]", "_", call.args[2].id)
            return [indent + "geode::MDPopup::create(" + title + ", " + self.expression(call.args[1]) +
                    ", " + self.expression(call.args[4]) + ", " + self.expression(call.args[3]) +
                    ", [](bool confirmed) { gpy_confirm_" + callback + "(confirmed); })->show();"]
        if name == "confirm":
            if len(call.args) not in {3, 5} or call.keywords:
                self.fail("geodepy.confirm expects title, message, callback and optional confirm/cancel button labels.", node)
            title_node, message_node, callback_node = call.args[:3]
            if not isinstance(callback_node, ast.Name):
                self.fail("confirm callback must be a named @geodepy.on_confirm handler.", callback_node)
            if len(call.args) == 5:
                confirm_node, cancel_node = call.args[3], call.args[4]
            else:
                confirm_node, cancel_node = ast.Constant("Confirm"), ast.Constant("Cancel")
            if not all(isinstance(value, ast.Constant) and isinstance(value.value, str) for value in (confirm_node, cancel_node)):
                self.fail("Confirmation button labels must be literal strings.", node)
            title = self.expression(title_node)
            if self.infer_type(title_node) == "std::string" and not (isinstance(title_node, ast.Constant) and isinstance(title_node.value, str)):
                title += ".c_str()"
            message = self.expression(message_node)
            callback = re.sub(r"[^A-Za-z0-9_]", "_", callback_node.id)
            return [indent + "geode::createQuickPopup(" + title + ", " + message + ", " +
                    self.expression(cancel_node) + ", " + self.expression(confirm_node) +
                    ", [](FLAlertLayer*, bool confirmed) { gpy_confirm_" + callback + "(confirmed); });"]
        if name == "pick_file":
            if len(call.args) not in {1, 2} or call.keywords or not isinstance(call.args[0], ast.Name):
                self.fail("geodepy.pick_file expects a named @geodepy.on_file_picked callback and optional literal mode.", node)
            mode_node = call.args[1] if len(call.args) == 2 else ast.Constant("open")
            if not isinstance(mode_node, ast.Constant) or mode_node.value not in {"open", "save", "folder"}:
                self.fail("File picker mode must be 'open', 'save' or 'folder'.", mode_node)
            mode = {"open": "OpenFile", "save": "SaveFile", "folder": "OpenFolder"}[mode_node.value]
            callback = re.sub(r"[^A-Za-z0-9_]", "_", call.args[0].id)
            return [
                indent + "gpyFilePickerTask.spawn(geode::utils::file::pick(geode::utils::file::PickMode::" + mode + ", {}),",
                indent + "    [](geode::utils::file::PickResult gpyResult) {",
                indent + "        if (!gpyResult.isOk()) { gpy_file_picked_" + callback + "(std::string(), false); return; }",
                indent + "        auto gpyPicked = gpyResult.unwrap();",
                indent + "        if (gpyPicked) gpy_file_picked_" + callback + "(gpyPicked->string(), true);",
                indent + "        else gpy_file_picked_" + callback + "(std::string(), false);",
                indent + "    });",
            ]
        if name == "web_request_ex":
            if len(call.args) not in {8, 9} or call.keywords:
                self.fail("web_request_ex expects request ID, method, URL, body, headers, params, timeout, response callback and optional progress callback.", node)
            request_id, method_node, url_node, body_node, headers_node, params_node, timeout_node, response_node = call.args[:8]
            progress_node = call.args[8] if len(call.args) == 9 else ast.Constant(None)
            if not isinstance(request_id, ast.Constant) or not isinstance(request_id.value, str) or not request_id.value:
                self.fail("web_request_ex request ID must be a non-empty literal string.", request_id)
            if not isinstance(method_node, ast.Constant) or not isinstance(method_node.value, str):
                self.fail("web_request_ex method must be a literal string.", method_node)
            method = method_node.value.upper()
            if method not in {"GET", "POST", "PUT", "PATCH", "DELETE", "HEAD", "OPTIONS"}:
                self.fail("web_request_ex method must be GET, POST, PUT, PATCH or DELETE.", method_node)
            if not isinstance(response_node, ast.Name):
                self.fail("web_request_ex response callback must be a named @geodepy.on_web_response handler.", response_node)
            if not isinstance(headers_node, ast.Dict) or not isinstance(params_node, ast.Dict):
                self.fail("web_request_ex headers and params must be literal dictionaries.", node)
            if self.infer_type(body_node) != "std::string":
                self.fail("web_request_ex body must be a string.", body_node)
            if self.infer_type(timeout_node) not in {"double", "long long"}:
                self.fail("web_request_ex timeout must be a numeric value in seconds.", timeout_node)
            url = self.expression(url_node)
            body = self.expression(body_node)
            timeout = self.expression(timeout_node)
            if self.infer_type(url_node) == "std::string" and not (isinstance(url_node, ast.Constant) and isinstance(url_node.value, str)):
                url += ".c_str()"
            header_lines = []
            for key, value in zip(headers_node.keys, headers_node.values):
                if not isinstance(key, ast.Constant) or not isinstance(key.value, str):
                    self.fail("HTTP header names must be literal strings.", key)
                if self.infer_type(value) != "std::string":
                    self.fail("HTTP header values must be strings.", value)
                header_lines.append(".header(" + self.expression(key) + ", " + self.expression(value) + ")")
            param_lines = []
            for key, value in zip(params_node.keys, params_node.values):
                if not isinstance(key, ast.Constant) or not isinstance(key.value, str):
                    self.fail("HTTP parameter names must be literal strings.", key)
                value_type = self.infer_type(value)
                if value_type not in {"std::string", "long long", "double"}:
                    self.fail("HTTP query parameter values must be strings or numbers.", value)
                value_expression = self.expression(value)
                if value_type == "double":
                    value_expression = "std::to_string(" + value_expression + ")"
                param_lines.append(".param(" + self.expression(key) + ", " + value_expression + ")")
            progress = ""
            if not (isinstance(progress_node, ast.Constant) and progress_node.value is None):
                if not isinstance(progress_node, ast.Name):
                    self.fail("Progress callback must be a named @geodepy.on_web_progress handler or None.", progress_node)
                progress_name = re.sub(r"[^A-Za-z0-9_]", "_", progress_node.id)
                progress = ".onProgress([](geode::utils::web::WebProgress const& p) { gpy_web_progress_" + progress_name + "(p.downloadProgress().value_or(-1.f), p.uploadProgress().value_or(-1.f)); })"
            callback = re.sub(r"[^A-Za-z0-9_]", "_", response_node.id)
            request_key = _cpp_string(request_id.value)
            lines = [indent + "{",
                     indent + "    auto& gpyTask = gpyWebTasks[" + request_key + "];",
                     indent + "    gpyTask.spawn(geode::utils::web::WebRequest()"]
            for part in header_lines + param_lines:
                lines.append(indent + "        " + part)
            lines.extend([
                indent + "        .timeout(asp::Duration::fromSecs(static_cast<double>(" + timeout + ")))",
                indent + "        .bodyString(" + body + ")" + progress + ".send(" + _cpp_string(method) + ", " + url + "),",
                indent + "        [](geode::utils::web::WebResponse gpyResponse) {",
                indent + "            auto gpyResult = gpyResponse.string();",
                indent + "            std::string gpyBody = gpyResult.isOk() ? gpyResult.unwrap() : std::string();",
                indent + "            gpy_web_response_" + callback + "(std::move(gpyBody), gpyResponse.code());",
                indent + "        });",
                indent + "}",
            ])
            return lines
        if name == "cancel_web_request":
            if len(call.args) != 1 or call.keywords or not isinstance(call.args[0], ast.Constant) or not isinstance(call.args[0].value, str) or not call.args[0].value:
                self.fail("cancel_web_request expects one non-empty literal request ID.", node)
            return [indent + "if (auto gpyTask = gpyWebTasks.find(" + _cpp_string(call.args[0].value) + "); gpyTask != gpyWebTasks.end()) gpyTask->second.cancel();"]
        if name == "web_request":
            if len(call.args) != 4 or call.keywords or not isinstance(call.args[0], ast.Constant) or not isinstance(call.args[0].value, str) or not isinstance(call.args[3], ast.Name):
                self.fail("geodepy.web_request expects literal method, URL, body and a named response callback.", node)
            method = call.args[0].value.upper()
            if method not in {"GET", "POST", "PUT", "PATCH", "DELETE"}:
                self.fail("web_request method must be GET, POST, PUT, PATCH or DELETE.", call.args[0])
            url = self.expression(call.args[1])
            body = self.expression(call.args[2])
            if self.infer_type(call.args[1]) == "std::string":
                url += ".c_str()"
            if self.infer_type(call.args[2]) == "std::string":
                body += ".c_str()"
            callback = re.sub(r"[^A-Za-z0-9_]", "_", call.args[3].id)
            return [
                indent + "geode::async::spawn(geode::utils::web::WebRequest().bodyString(" + body + ").send(" + _cpp_string(method) + ", " + url + "),",
                indent + "    [](geode::utils::web::WebResponse gpyResponse) {",
                indent + "        auto gpyResult = gpyResponse.string();",
                indent + "        std::string gpyBody = gpyResult.isOk() ? gpyResult.unwrap() : std::string();",
                indent + "        gpy_web_response_" + callback + "(std::move(gpyBody), gpyResponse.code());",
                indent + "    });",
            ]
        if name == "web_get":
            if len(call.args) != 2 or call.keywords or not isinstance(call.args[1], ast.Name):
                self.fail("geodepy.web_get expects a URL and a named @geodepy.on_web_response callback.", node)
            url = self.expression(call.args[0])
            if self.infer_type(call.args[0]) == "std::string":
                url += ".c_str()"
            callback = re.sub(r"[^A-Za-z0-9_]", "_", call.args[1].id)
            return [
                indent + "geode::async::spawn(geode::utils::web::WebRequest().get(" + url + "),",
                indent + "    [](geode::utils::web::WebResponse gpyResponse) {",
                indent + "        auto gpyResult = gpyResponse.string();",
                indent + "        std::string gpyBody = gpyResult.isOk() ? gpyResult.unwrap() : std::string();",
                indent + "        gpy_web_response_" + callback + "(std::move(gpyBody), gpyResponse.code());",
                indent + "    });",
            ]
        if name == "open_url":
            if len(call.args) != 1 or call.keywords:
                self.fail("geodepy.open_url expects one URL.", node)
            url = self.expression(call.args[0])
            if self.infer_type(call.args[0]) == "std::string":
                url += ".c_str()"
            return [indent + "geode::utils::web::openLinkInBrowser(" + url + ");"]
        if name == "change_page":
            if len(call.args) != 1 or call.keywords or not isinstance(call.args[0], ast.Constant) or not isinstance(call.args[0].value, str):
                self.fail("geodepy.change_page expects one literal menu class name or Cocos2d node ID.", node, code="GPY1611")
            target = call.args[0].value
            if not target:
                self.fail("geodepy.change_page node ID/menu class target cannot be empty.", node, code="GPY1611")
            # These targets have verified native constructors/navigation entry points
            # in the Geometry Dash 2.2091 bindings or Geode's public UI API.
            scene_factories = {
                "GJGarageLayer": "GJGarageLayer::scene()",
                "CreatorLayer": "CreatorLayer::scene()",
                "SecretLayer": "SecretLayer::scene()",
                "SecretRewardsLayer": "SecretRewardsLayer::scene(false)",
                "GauntletSelectLayer": "GauntletSelectLayer::scene(0)",
                "LevelSelectLayer": "LevelSelectLayer::scene(0)",
                "LevelSearchLayer": "LevelSearchLayer::scene(0)",
            }
            if target == "ModsLayer":
                return [
                    indent + "geode::openModsList();",
                ]
            if target in {"RewardsPage", "ChallengesPage", "MoreOptionsLayer"}:
                return [
                    indent + "if (auto gpyPopup = " + target + "::create()) {",
                    indent + "    gpyPopup->show();",
                    indent + "}",
                ]
            if target in {"OptionsLayer", "AccountLayer", "AchievementsLayer"}:
                return [
                    indent + "if (auto gpyMenu = " + target + "::create()) {",
                    indent + "    if (auto gpyScene = CCDirector::sharedDirector()->getRunningScene()) {",
                    indent + "        gpyScene->addChild(gpyMenu, 1000);",
                    indent + "    }",
                    indent + "}",
                ]
            if target in scene_factories:
                return [
                    indent + "if (auto gpyTargetScene = " + scene_factories[target] + ") {",
                    indent + "    CCDirector::sharedDirector()->replaceScene(CCTransitionFade::create(0.5f, gpyTargetScene));",
                    indent + "}",
                ]
            node_id = _cpp_string(target)
            return [
                indent + "if (auto gpyScene = CCDirector::sharedDirector()->getRunningScene()) {",
                indent + "    if (auto gpyTargetNode = gpyScene->getChildByIDRecursive(" + node_id + ")) {",
                indent + "        if (auto gpyTargetItem = typeinfo_cast<CCMenuItem*>(gpyTargetNode)) {",
                indent + "            gpyTargetItem->activate();",
                indent + "        } else if (auto gpyParent = gpyTargetNode->getParent()) {",
                indent + "            auto gpySiblings = gpyParent->getChildren();",
                indent + "            for (unsigned int gpyIndex = 0; gpySiblings && gpyIndex < gpySiblings->count(); ++gpyIndex) {",
                indent + "                if (auto gpySibling = typeinfo_cast<CCNode*>(gpySiblings->objectAtIndex(gpyIndex))) {",
                indent + "                    gpySibling->setVisible(gpySibling == gpyTargetNode);",
                indent + "                }",
                indent + "            }",
                indent + "        } else {",
                indent + "            gpyTargetNode->setVisible(true);",
                indent + "        }",
                indent + "    } else {",
                indent + '        log::warn("GeodePy: no registered menu factory or node ID named \'{}\' exists.", ' + node_id + ");",
                indent + "    }",
                indent + "} else {",
                indent + '    log::warn("GeodePy: no running scene; cannot change page.");',
                indent + "}",
            ]

        if name == "open_game_menu":
            if len(call.args) != 1 or call.keywords or not isinstance(call.args[0], ast.Constant) or not isinstance(call.args[0].value, str):
                self.fail("geodepy.open_game_menu expects one literal target name or Cocos2d node ID.", node, code="GPY1610")
            target = call.args[0].value
            if not target:
                self.fail("geodepy.open_game_menu target cannot be empty.", node, code="GPY1610")
            if target in {"settings", "video_settings"}:
                video = "true" if target == "video_settings" else "false"
                return [
                    indent + "if (auto gpyScene = CCDirector::sharedDirector()->getRunningScene()) {",
                    indent + "    if (auto gpyMenuLayer = gpyScene->getChildByType<MenuLayer>(0)) {",
                    indent + "        gpyMenuLayer->openOptions(" + video + ");",
                    indent + "    } else {",
                    indent + '        log::warn("GeodePy: the main-menu layer is not active; cannot open the Settings menu.");',
                    indent + "    }",
                    indent + "} else {",
                    indent + '    log::warn("GeodePy: no running scene; cannot open the Settings menu.");',
                    indent + "}",
                ]
            node_id = _cpp_string(target)
            return [
                indent + "if (auto gpyScene = CCDirector::sharedDirector()->getRunningScene()) {",
                indent + "    if (auto gpyTargetNode = gpyScene->getChildByIDRecursive(" + node_id + ")) {",
                indent + "        if (auto gpyTargetItem = typeinfo_cast<CCMenuItem*>(gpyTargetNode)) {",
                indent + "            gpyTargetItem->activate();",
                indent + "        } else {",
                indent + "            gpyTargetNode->setVisible(true);",
                indent + "        }",
                indent + "    } else {",
                indent + '        log::warn("GeodePy: no node with the requested ID exists in the running scene.");',
                indent + "    }",
                indent + "} else {",
                indent + '    log::warn("GeodePy: no running scene; cannot open the requested node.");',
                indent + "}",
            ]
        if name in {"open_page", "close_page"}:
            if len(call.args) != 1 or call.keywords or not isinstance(call.args[0], ast.Constant) or not isinstance(call.args[0].value, str):
                self.fail(f"geodepy.{name} expects one literal page ID.", node)
            helper = "gpy_open_page" if name == "open_page" else "gpy_close_page"
            return [indent + helper + "(" + _cpp_string(call.args[0].value) + ");"]
        if name in {"imgui_end", "imgui_text", "imgui_text_wrapped", "imgui_separator",
                    "imgui_same_line", "imgui_set_next_window_size", "imgui_progress_bar",
                    "imgui_end_child", "imgui_end_tab_item", "imgui_end_tab_bar",
                    "imgui_set_tooltip", "imgui_set_next_item_width", "imgui_table_next_row",
                    "imgui_table_next_column", "imgui_end_table", "imgui_text_disabled", "imgui_dummy",
                    "imgui_push_style_color", "imgui_pop_style_color", "imgui_push_style_var",
                    "imgui_push_style_var_vec2", "imgui_pop_style_var", "imgui_set_next_window_pos",
                    "imgui_set_next_window_bg_alpha", "imgui_set_next_window_size_constraints", "imgui_begin_disabled", "imgui_push_id", "imgui_text_colored", "imgui_spacing",
                    "imgui_indent", "imgui_unindent", "imgui_bullet_text", "imgui_set_cursor_pos", "imgui_end_disabled", "imgui_pop_id"}:
            if name in {"imgui_push_style_color", "imgui_pop_style_color", "imgui_push_style_var",
                        "imgui_push_style_var_vec2", "imgui_pop_style_var", "imgui_set_next_window_pos",
                        "imgui_set_next_window_bg_alpha", "imgui_set_next_window_size_constraints", "imgui_begin_disabled", "imgui_push_id", "imgui_text_colored", "imgui_spacing",
                        "imgui_indent", "imgui_unindent", "imgui_bullet_text", "imgui_set_cursor_pos"}:
                cpp_call = self.expression(call)
            elif name in {"imgui_end", "imgui_separator", "imgui_same_line", "imgui_end_child",
                         "imgui_end_tab_item", "imgui_end_tab_bar", "imgui_table_next_row",
                         "imgui_table_next_column", "imgui_end_table", "imgui_end_disabled", "imgui_pop_id"}:
                if call.args or call.keywords:
                    self.fail(f"geodepy.{name} expects no arguments.", node)
                methods = {"imgui_end": "End", "imgui_separator": "Separator",
                           "imgui_same_line": "SameLine", "imgui_end_child": "EndChild",
                           "imgui_end_tab_item": "EndTabItem", "imgui_end_tab_bar": "EndTabBar",
                           "imgui_table_next_row": "TableNextRow", "imgui_table_next_column": "TableNextColumn",
                           "imgui_end_table": "EndTable", "imgui_end_disabled": "EndDisabled", "imgui_pop_id": "PopID"}
                cpp_call = "ImGui::" + methods[name] + "()"
            elif name in {"imgui_set_tooltip", "imgui_text_disabled"}:
                if len(call.args) != 1 or call.keywords:
                    self.fail(f"geodepy.{name} expects one text argument.", node)
                value_node = call.args[0]
                value = self.expression(value_node)
                if self.infer_type(value_node) == "std::string" and not (isinstance(value_node, ast.Constant) and isinstance(value_node.value, str)):
                    value += ".c_str()"
                cpp_call = ("ImGui::SetTooltip(\"%s\", " if name == "imgui_set_tooltip" else "ImGui::TextDisabled(\"%s\", ") + value + ")"
            elif name == "imgui_set_next_item_width":
                if len(call.args) != 1 or call.keywords:
                    self.fail("geodepy.imgui_set_next_item_width expects one width.", node)
                cpp_call = "ImGui::SetNextItemWidth(static_cast<float>(" + self.expression(call.args[0]) + "))"
            elif name == "imgui_dummy":
                if len(call.args) != 2 or call.keywords:
                    self.fail("geodepy.imgui_dummy expects width and height.", node)
                cpp_call = "ImGui::Dummy(ImVec2(static_cast<float>(" + self.expression(call.args[0]) + "), static_cast<float>(" + self.expression(call.args[1]) + ")))"
            elif name in {"imgui_text", "imgui_text_wrapped"}:
                if len(call.args) != 1 or call.keywords:
                    self.fail(f"geodepy.{name} expects one text argument.", node)
                value = self.expression(call.args[0])
                if self.infer_type(call.args[0]) == "std::string" and not (
                    isinstance(call.args[0], ast.Constant) and isinstance(call.args[0].value, str)
                ):
                    value += ".c_str()"
                cpp_call = ("ImGui::TextUnformatted(" + value + ")" if name == "imgui_text"
                            else "ImGui::TextWrapped(\"%s\", " + value + ")")
            elif name == "imgui_set_next_window_size":
                if len(call.args) != 2 or call.keywords:
                    self.fail("geodepy.imgui_set_next_window_size expects width and height.", node)
                cpp_call = "ImGui::SetNextWindowSize(ImVec2(" + self.expression(call.args[0]) + ", " + self.expression(call.args[1]) + "))"
            else:
                if not 1 <= len(call.args) <= 3 or call.keywords:
                    self.fail("geodepy.imgui_progress_bar expects fraction and optional width/height.", node)
                values = [self.expression(arg) for arg in call.args]
                if len(values) == 1:
                    values.append("ImVec2(-1.0f, 0.0f)")
                else:
                    width = values[1]
                    height = values[2] if len(values) == 3 else "0.0f"
                    values = [values[0], "ImVec2(" + width + ", " + height + ")"]
                cpp_call = "ImGui::ProgressBar(" + ", ".join(values) + ")"
            return [indent + cpp_call + ";"]
        if name == "play_sound":
            if len(call.args) != 1 or call.keywords:
                self.fail("geodepy.play_sound expects one sound resource name.", node)
            sound = call.args[0]
            if not isinstance(sound, ast.Constant) or not isinstance(sound.value, str):
                self.fail("geodepy.play_sound currently requires a literal sound resource name.", node)
            return [indent + "FMODAudioEngine::sharedEngine()->playEffect(" + _cpp_string(sound.value) + ");"]
        if name == "notify":
            if not 1 <= len(call.args) <= 3:
                self.fail("geodepy.notify expects message, optional icon and optional duration.", node)
            values = {"message": call.args[0]}
            for key, value in zip(("icon", "duration"), call.args[1:]):
                values[key] = value
            for keyword in call.keywords:
                if keyword.arg not in {"message", "icon", "duration"} or keyword.arg is None:
                    self.fail("geodepy.notify keyword arguments must be message, icon or duration.", node)
                if keyword.arg in values:
                    self.fail(f"geodepy.notify received {keyword.arg!r} more than once.", node)
                values[keyword.arg] = keyword.value
            icon_node = values.get("icon", ast.Constant("info"))
            if not isinstance(icon_node, ast.Constant) or not isinstance(icon_node.value, str):
                self.fail("geodepy.notify icon must be a literal string.", icon_node)
            icons = {"none": "None", "loading": "Loading", "success": "Success",
                     "warning": "Warning", "error": "Error", "info": "Info"}
            icon = icons.get(icon_node.value.lower())
            if icon is None:
                self.fail("Notification icon must be none, loading, success, warning, error or info.", icon_node)
            message_node = values["message"]
            message = self.expression(message_node)
            if self.infer_type(message_node) == "std::string" and not (
                isinstance(message_node, ast.Constant) and isinstance(message_node.value, str)
            ):
                message += ".c_str()"
            duration_node = values.get("duration", ast.Constant(1.8))
            if self.infer_type(duration_node) not in {"double", "long long"}:
                self.fail("geodepy.notify duration must be a number.", duration_node)
            duration = self.expression(duration_node)
            return [indent + "if (auto gpyNotification = geode::Notification::create(" + message +
                    ", geode::NotificationIcon::" + icon + ", static_cast<float>(" + duration +
                    "))) gpyNotification->show();"]
        if name in {"log", "debug", "warn", "error"}:
            if len(call.args) != 1 or call.keywords:
                self.fail(f"geodepy.{name} expects one message argument.", node)
            value = call.args[0]
            level = {"log": "info", "debug": "debug", "warn": "warn", "error": "error"}[name]
            if isinstance(value, ast.Constant) and isinstance(value.value, str):
                return [indent + "log::" + level + "(" + _cpp_string(value.value) + ");"]
            if isinstance(value, ast.JoinedStr):
                return [indent + "log::" + level + "(" + self.expression(value) + ");"]
            return [indent + "log::" + level + "(\"{}\", " + self.expression(value) + ");"]
        if name == "alert":
            # Accept both ordinary positional calls and idiomatic Python keyword
            # arguments. Keep the native Geode signature in title/message/button
            # order regardless of how the call was authored.
            if len(call.args) > 3:
                self.fail("geodepy.alert accepts title, message and optional button text.", node)
            keyword_values = {}
            for keyword in call.keywords:
                if keyword.arg not in {"title", "message", "button", "button_text"} or keyword.arg is None:
                    self.fail("geodepy.alert keyword arguments must be title, message, or button/button_text.", node)
                key = "button" if keyword.arg == "button_text" else keyword.arg
                if key in keyword_values:
                    self.fail(f"geodepy.alert received {key!r} more than once.", node)
                keyword_values[key] = keyword.value

            ordered = {}
            for key, argument in zip(("title", "message", "button"), call.args):
                ordered[key] = argument
            for key, argument in keyword_values.items():
                if key in ordered:
                    self.fail(f"geodepy.alert received {key!r} both positionally and by keyword.", node)
                ordered[key] = argument
            if "title" not in ordered or "message" not in ordered:
                self.fail("geodepy.alert requires title and message.", node)

            values = []
            for key in ("title", "message", "button"):
                argument = ordered.get(key)
                if argument is None:
                    continue
                value = self.expression(argument)
                if not (isinstance(argument, ast.Constant) and isinstance(argument.value, str)) and self.infer_type(argument) == "std::string":
                    value += ".c_str()"
                values.append(value)
            if len(values) == 2:
                values.append(_cpp_string("OK"))
            return [indent + "FLAlertLayer::create(" + ", ".join(values) + ")->show();"]
        if name == "cpp":
            if len(call.args) != 1 or call.keywords:
                self.fail("geodepy.cpp expects one C++ string or f-string.", node)
            native = call.args[0]
            if isinstance(native, ast.Constant) and isinstance(native.value, str):
                code = native.value
            elif isinstance(native, ast.JoinedStr):
                parts = []
                for value in native.values:
                    if isinstance(value, ast.Constant) and isinstance(value.value, str):
                        parts.append(value.value)
                    elif isinstance(value, ast.FormattedValue) and value.conversion == -1 and value.format_spec is None:
                        parts.append(self.expression(value.value))
                    else:
                        self.fail("C++ escape f-strings support only plain expression interpolation.", value)
                code = "".join(parts)
            else:
                self.fail("geodepy.cpp expects a literal C++ string or f-string.", node)
            return [indent + line for line in code.splitlines()]
        if name in {"set_setting", "set_saved"}:
            if len(call.args) != 2 or call.keywords or not isinstance(call.args[0], ast.Constant) or not isinstance(call.args[0].value, str):
                self.fail(f"geodepy.{name} expects a literal key and a value.", node)
            value_node = call.args[1]
            value_type = self.infer_type(value_node)
            if value_type not in {"bool", "long long", "double", "std::string"}:
                self.fail(f"geodepy.{name} supports bool, integer, float and string values.", node)
            key = _cpp_string(call.args[0].value)
            value = self.expression(value_node)
            if value_type == "std::string" and isinstance(value_node, ast.Constant):
                value = "std::string(" + value + ")"
            method = "setSettingValue" if name == "set_setting" else "setSavedValue"
            return [indent + f"Mod::get()->{method}<{value_type}>({key}, {value});"]
        state_operations = {"set_visible", "set_scale", "set_text", "set_position",
                             "set_rotation", "set_opacity", "set_color", "set_enabled", "set_toggled",
                             "set_anchor", "set_scale_xy", "set_content_size", "set_z_order",
                             "set_cascade_opacity", "remove_node"}
        if name in state_operations:
            expected = {"set_position": 3, "set_color": 4, "set_anchor": 3,
                        "set_scale_xy": 3, "set_content_size": 3, "remove_node": 1}.get(name, 2)
            if len(call.args) != expected or call.keywords or not isinstance(call.args[0], ast.Constant) or not isinstance(call.args[0].value, str):
                self.fail(f"geodepy.{name} expects a literal UI ID and {expected - 1} value argument(s).", node)
            element_id = _cpp_string(call.args[0].value)
            values = [self.expression(arg) for arg in call.args[1:]]
            if name == "set_toggled":
                return [indent + f'if (auto* gpyToggle = static_cast<CCMenuItemToggler*>(this->getChildByIDRecursive({element_id}))) gpyToggle->toggle({values[0]});']
            if name == "remove_node":
                return [indent + f'if (auto* gpyNode = this->getChildByIDRecursive({element_id})) gpyNode->removeFromParentAndCleanup(true);']
            if name == "set_anchor":
                return [indent + f'if (auto* gpyNode = this->getChildByIDRecursive({element_id})) gpyNode->setAnchorPoint(CCPointMake({values[0]}, {values[1]}));']
            if name == "set_scale_xy":
                return [indent + f'if (auto* gpyNode = this->getChildByIDRecursive({element_id})) {{ gpyNode->setScaleX({values[0]}); gpyNode->setScaleY({values[1]}); }}']
            if name == "set_content_size":
                return [indent + f'if (auto* gpyNode = this->getChildByIDRecursive({element_id})) gpyNode->setContentSize(CCSizeMake({values[0]}, {values[1]}));']
            if name == "set_z_order":
                return [indent + f'if (auto* gpyNode = this->getChildByIDRecursive({element_id})) gpyNode->setZOrder({values[0]});']
            if name == "set_cascade_opacity":
                return [indent + f'if (auto* gpyNode = static_cast<CCNodeRGBA*>(this->getChildByIDRecursive({element_id}))) gpyNode->setCascadeOpacityEnabled({values[0]});']
            if name == "set_enabled":
                return [indent + f'if (auto* gpyItem = static_cast<CCMenuItem*>(this->getChildByIDRecursive({element_id}))) gpyItem->setEnabled({values[0]});']
            if name == "set_visible":
                return [indent + f'if (auto* gpyNode = this->getChildByIDRecursive({element_id})) gpyNode->setVisible({values[0]});']
            if name == "set_scale":
                return [indent + f'if (auto* gpyNode = this->getChildByIDRecursive({element_id})) gpyNode->setScale({values[0]});']
            if name == "set_rotation":
                return [indent + f'if (auto* gpyNode = this->getChildByIDRecursive({element_id})) gpyNode->setRotation({values[0]});']
            if name == "set_position":
                return [indent + f'if (auto* gpyNode = this->getChildByIDRecursive({element_id})) gpyNode->setPosition(CCPointMake({values[0]}, {values[1]}));']
            if name == "set_opacity":
                return [indent + f'if (auto* gpyNode = static_cast<CCNodeRGBA*>(this->getChildByIDRecursive({element_id}))) gpyNode->setOpacity(static_cast<GLubyte>({values[0]}));']
            if name == "set_color":
                color = ", ".join(f"static_cast<GLubyte>({value})" for value in values)
                return [indent + f'if (auto* gpyNode = static_cast<CCNodeRGBA*>(this->getChildByIDRecursive({element_id}))) gpyNode->setColor(ccColor3B{{{color}}});']
            value_node = call.args[1]
            if self.infer_type(value_node) == "std::string" and not (isinstance(value_node, ast.Constant) and isinstance(value_node.value, str)):
                values[0] += ".c_str()"
            return [indent + f'if (auto* gpyLabel = static_cast<CCLabelBMFont*>(this->getChildByIDRecursive({element_id}))) gpyLabel->setString({values[0]});']
        self.fail(f"geodepy.{name}() is not supported in callbacks.", node)

    def statements(self, body: list[ast.stmt], level: int = 0) -> list[str]:
        lines: list[str] = []
        indent = "    " * level
        for statement in body:
            if isinstance(statement, ast.Pass):
                continue
            if isinstance(statement, ast.Assign):
                name = statement.targets[0].id
                lines.append(indent + self.cpp_name(name) + " = " + self.expression(statement.value) + ";")
            elif isinstance(statement, ast.AnnAssign):
                lines.append(indent + self.cpp_name(statement.target.id) + " = " + self.expression(statement.value) + ";")
            elif isinstance(statement, ast.AugAssign):
                operators = {ast.Add: "+=", ast.Sub: "-=", ast.Mult: "*=", ast.Div: "/=", ast.Mod: "%="}
                op = operators.get(type(statement.op))
                if op is None:
                    self.fail("Unsupported augmented assignment operator.", statement)
                lines.append(indent + self.cpp_name(statement.target.id) + " " + op + " " + self.expression(statement.value) + ";")
            elif isinstance(statement, ast.Expr) and isinstance(statement.value, ast.Call):
                lines.extend(self._call(statement.value, indent, statement))
            elif isinstance(statement, ast.If):
                lines.append(indent + "if (" + self.expression(statement.test) + ") {")
                lines.extend(self.statements(statement.body, level + 1))
                if statement.orelse:
                    lines.append(indent + "} else {")
                    lines.extend(self.statements(statement.orelse, level + 1))
                lines.append(indent + "}")
            elif isinstance(statement, ast.While):
                lines.append(indent + "while (" + self.expression(statement.test) + ") {")
                lines.extend(self.statements(statement.body, level + 1))
                lines.append(indent + "}")
            elif isinstance(statement, ast.For):
                if not isinstance(statement.iter, ast.Call) or not isinstance(statement.iter.func, ast.Name) or statement.iter.func.id != "range":
                    self.fail("For loops currently require range(...).", statement)
                args = [self.expression(arg) for arg in statement.iter.args]
                if not 1 <= len(args) <= 3:
                    self.fail("range() requires one, two or three arguments.", statement)
                start, stop = ("0", args[0]) if len(args) == 1 else (args[0], args[1])
                step_node = statement.iter.args[2] if len(args) == 3 else ast.Constant(1)
                target = self.cpp_name(statement.target.id)
                if len(args) < 3:
                    lines.append(indent + f"for ({target} = {start}; {target} < {stop}; {target} += 1) {{")
                    lines.extend(self.statements(statement.body, level + 1))
                    lines.append(indent + "}")
                elif (isinstance(step_node, ast.Constant) and isinstance(step_node.value, int)) or (
                        isinstance(step_node, ast.UnaryOp) and isinstance(step_node.op, ast.USub)
                        and isinstance(step_node.operand, ast.Constant) and isinstance(step_node.operand.value, int)):
                    literal_step = -step_node.operand.value if isinstance(step_node, ast.UnaryOp) else step_node.value
                    if literal_step == 0:
                        self.fail("range() step cannot be zero.", statement)
                    step_value = abs(literal_step)
                    comparator = ">" if literal_step < 0 else "<"
                    increment = (" -= " if literal_step < 0 else " += ") + str(step_value)
                    lines.append(indent + f"for ({target} = {start}; {target} {comparator} {stop}; {target}{increment}) {{")
                    lines.extend(self.statements(statement.body, level + 1))
                    lines.append(indent + "}")
                else:
                    step_name = f"gpyRangeStep{len(lines)}"
                    lines.append(indent + "{")
                    lines.append(indent + f"    const long long {step_name} = static_cast<long long>({args[2]});")
                    lines.append(indent + f"    if ({step_name} != 0) {{")
                    lines.append(indent + f"        for ({target} = {start}; ({step_name} > 0 ? {target} < {stop} : {target} > {stop}); {target} += {step_name}) {{")
                    lines.extend(self.statements(statement.body, level + 3))
                    lines.append(indent + "        }")
                    lines.append(indent + "    } else {")
                    lines.append(indent + '        log::warn("GeodePy: range() step cannot be zero.");')
                    lines.append(indent + "    }")
                    lines.append(indent + "}")
            elif isinstance(statement, ast.Return):
                if statement.value is None:
                    if self.return_type != "void":
                        self.fail("This native hook must return a value.", statement, code="GPY1303")
                    lines.append(indent + "return;")
                else:
                    if self.return_type == "void":
                        self.fail("Void lifecycle and click callbacks cannot return a value.", statement)
                    lines.append(indent + "return " + self.expression(statement.value) + ";")
            elif isinstance(statement, ast.Break):
                lines.append(indent + "break;")
            elif isinstance(statement, ast.Continue):
                lines.append(indent + "continue;")
            else:
                self.fail(f"Statement {type(statement).__name__} is not supported by the native compiler.", statement)
        return lines

    def compile(self, function: ast.FunctionDef, base_indent: int = 0) -> list[str]:
        self._collect(function.body)
        indent = "    " * base_indent
        lines = [indent + cpp_type + " " + name + "{};" for cpp_type, name in self.declarations]
        lines.extend(self.statements(function.body, base_indent))
        return lines


def compile_function_body(
    function: ast.FunctionDef,
    filename: str,
    base_indent: int = 0,
    parameters: tuple[tuple[str, str], ...] = (),
    return_type: str = "void",
    node_id_aliases: frozenset[str] = frozenset(),
    known_functions: frozenset[str] = frozenset(),
) -> list[str]:
    return FunctionTranspiler(filename, function.name, parameters, return_type, node_id_aliases, known_functions).compile(function, base_indent)
