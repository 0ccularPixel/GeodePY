"""GeodePy: a Python-first framework for native Geode mod development."""
from geodepy.compiler import compile_project, compile_source, resolve_project_dependencies
from geodepy.diagnostics import GeodePyError
from geodepy.dsl import Mod, alert, cpp, include, log, on_load, on_menu, on_click, on_button, button_node, native_list_view, on_update, on_imgui, on_keybind, page, open_page, close_page, change_page, open_game_menu, use, set_visible, set_scale, set_text, debug, warn, error, is_toggled, set_toggled, hook, get_setting, set_setting, get_saved, set_saved, set_position, set_rotation, set_opacity, set_color, set_enabled, play_sound, notify, window_width, window_height, mouse_x, mouse_y, set_mouse_position, random_int, random_float, center_x, center_y, clamp, lerp, distance, random_chance, random_choice, set_anchor, set_scale_xy, set_content_size, set_z_order, set_cascade_opacity, remove_node, node, get_node_id, is_mod_loaded, is_mod_installed, get_mod_name, get_mod_version, get_mod_description, get_mod_developers, get_game_version, get_geode_version, get_all_mods_count, get_launch_flag, get_game_variable, set_game_variable, get_int_game_variable, set_int_game_variable, get_current_percent, get_current_percent_int, is_gameplay_active, is_practice_mode, get_player_x, get_player_y, get_player_speed, is_player_dead, is_player_on_ground, is_player_dashing, is_player_flying, is_player_platformer, get_player_icon, set_player_icon, get_player_color, set_player_color, get_player_glow, set_player_glow, get_player_trail, set_player_trail, get_player_ship_trail, set_player_ship_trail, get_player_ship_fire, set_player_ship_fire, get_player_death_effect, set_player_death_effect, get_player_jetpack, set_player_jetpack, imgui_begin, imgui_end, imgui_text, imgui_text_wrapped, imgui_button, imgui_checkbox, imgui_slider_float, imgui_slider_int, imgui_separator, imgui_same_line, imgui_collapsing_header, imgui_set_next_window_size, imgui_progress_bar, imgui_push_style_color, imgui_pop_style_color, imgui_push_style_var, imgui_pop_style_var, imgui_set_next_window_pos, imgui_set_next_window_bg_alpha, imgui_text_colored, imgui_spacing, imgui_indent, imgui_unindent, imgui_bullet_text, imgui_set_cursor_pos, panel, search_field, list_view, imgui_begin_child, imgui_end_child, imgui_input_text, imgui_combo, imgui_begin_tab_bar, imgui_begin_tab_item, imgui_end_tab_item, imgui_end_tab_bar, imgui_set_tooltip, imgui_set_next_item_width, imgui_begin_table, imgui_table_next_row, imgui_table_next_column, imgui_end_table, imgui_text_disabled, imgui_dummy, imgui_push_style_var_vec2, imgui_input_text_hint, imgui_selectable, imgui_radio_button, imgui_color_edit3, imgui_set_next_window_size_constraints, imgui_begin_disabled, imgui_end_disabled, imgui_push_id, imgui_pop_id, open_url, nine_slice, text_input, scroll_layer, loading_spinner, on_web_response, on_web_request, on_slider_change, slider_node, on_text_change, on_web_progress, on_select, selector, web_request_ex, cancel_web_request, on_confirm, confirm, markdown_popup, on_file_picked, pick_file, on_keyboard, on_text_focus, on_game_event, on_scene_change, json_object, json_array, json_get_value, json_value_at, json_set, json_set_string, json_set_int, json_set_number, json_set_bool, json_push, preload_sound, preload_music, play_music, stop_music, set_music_volume, set_sound_volume, load_sprite_sheet, sprite_file, web_get, container, label_node, sprite_node, web_request, scene_node, json_parse, json_get_string, json_get_int, json_get_number, json_get_bool, json_has, json_size, json_string_at, json_dump, read_file, write_file, clipboard_read, clipboard_write, exit_game, restart_game
from geodepy.dependencies import Deps, DependencySpec, dependency, DependencyResolver, ResolvedDependency
from geodepy.builtins import BUILTIN_APIS, COMMON_DEPENDENCIES, NODE_IDS_DEPENDENCY, NodeIDsIntegration, find_dependency, get_api
from geodepy.index import GeodeIndexError, GeodeWebsiteClient, IndexClient, IndexMod, extract_source_repository
from geodepy.sdk import ClangASTScanner, SDKScanner
from geodepy.project import init_project
from geodepy.node_ids import NODE_ID_CATALOG, NODE_ID_SOURCES, NODE_IDS_VERSION, NodeIDCatalog, NodeIDLayer, render_cpp_header
import geodepy.node_ids as node_ids
from geodepy.ui import button, image_button, label, sprite, toggle, info_button

def __getattr__(name: str):
    """Expose NodeIDs layers directly (for example geodepy.PauseLayer.play_button)."""
    from geodepy import node_ids as _node_ids_module
    try:
        return getattr(_node_ids_module, name)
    except AttributeError:
        raise AttributeError(f"module 'geodepy' has no attribute {name!r}") from None


def __dir__():
    from geodepy import node_ids as _node_ids_module
    return sorted(set(globals()) | set(dir(_node_ids_module)))


__version__ = "0.8.0"
API_CATALOG = BUILTIN_APIS
name: str | None = None
icon: str | None = None
id: str | None = None
desc: str | None = None
version: str | None = None
developer: str | None = None
developers: list[str] | None = None
geode: str | None = None
gd: dict[str, str] | str | None = None
repository: str | None = None
links: dict | None = None
issues: dict | None = None
incompatibilities: dict | None = None
tags: list[str] | None = None
settings: list[dict] | None = None
resources: dict | None = None
early_load: bool | None = None
api: dict | None = None

__all__ = [
    "API_CATALOG", "BUILTIN_APIS", "COMMON_DEPENDENCIES", "ClangASTScanner",
    "Deps", "DependencySpec", "dependency", "DependencyResolver", "ResolvedDependency", "find_dependency", "get_api", "GeodeIndexError", "GeodePyError", "IndexClient",
    "IndexMod", "GeodeWebsiteClient", "extract_source_repository", "Mod", "NODE_IDS_DEPENDENCY", "NODE_ID_CATALOG", "NODE_ID_SOURCES", "NODE_IDS_VERSION", "NodeIDCatalog", "NodeIDLayer", "NodeIDsIntegration", "render_cpp_header", "SDKScanner",
    "compile_project", "compile_source", "resolve_project_dependencies", "alert", "cpp", "include", "use", "on_menu", "on_click", "on_button", "button_node", "native_list_view", "on_update", "on_imgui", "on_keybind", "page", "open_page", "close_page", "change_page", "open_game_menu", "get_node_id", "is_mod_loaded", "is_mod_installed", "get_mod_name", "get_mod_version", "get_mod_description", "get_mod_developers", "get_game_version", "get_geode_version", "get_all_mods_count", "get_launch_flag", "get_game_variable", "set_game_variable", "get_int_game_variable", "set_int_game_variable", "get_current_percent", "get_current_percent_int", "is_gameplay_active", "is_practice_mode", "get_player_x", "get_player_y", "get_player_speed", "is_player_dead", "is_player_on_ground", "is_player_dashing", "is_player_flying", "is_player_platformer", "get_player_icon", "set_player_icon", "get_player_color", "set_player_color", "get_player_glow", "set_player_glow", "get_player_trail", "set_player_trail", "get_player_ship_trail", "set_player_ship_trail", "get_player_ship_fire", "set_player_ship_fire", "get_player_death_effect", "set_player_death_effect", "get_player_jetpack", "set_player_jetpack", "imgui_begin", "imgui_end", "imgui_text", "imgui_text_wrapped", "imgui_button", "imgui_checkbox", "imgui_slider_float", "imgui_slider_int", "imgui_separator", "imgui_same_line", "imgui_collapsing_header", "imgui_set_next_window_size", "imgui_progress_bar", "imgui_push_style_color", "imgui_pop_style_color", "imgui_push_style_var", "imgui_pop_style_var", "imgui_set_next_window_pos", "imgui_set_next_window_bg_alpha", "imgui_text_colored", "imgui_spacing", "imgui_indent", "imgui_unindent", "imgui_bullet_text", "imgui_set_cursor_pos", "imgui_input_text_hint", "imgui_selectable", "imgui_radio_button", "imgui_color_edit3", "imgui_set_next_window_size_constraints", "imgui_begin_disabled", "imgui_end_disabled", "imgui_push_id", "imgui_pop_id", "open_url", "nine_slice", "text_input", "scroll_layer", "loading_spinner", "on_web_response", "on_web_request", "on_slider_change", "slider_node", "on_text_change", "on_web_progress", "web_request_ex", "cancel_web_request", "on_confirm", "confirm", "markdown_popup", "on_file_picked", "pick_file", "on_keyboard", "on_text_focus", "on_game_event", "on_scene_change", "json_object", "json_array", "json_get_value", "json_value_at", "json_set", "json_set_string", "json_set_int", "json_set_number", "json_set_bool", "json_push", "preload_sound", "preload_music", "play_music", "stop_music", "set_music_volume", "set_sound_volume", "load_sprite_sheet", "sprite_file", "web_get", "container", "label_node", "sprite_node", "web_request", "scene_node", "json_parse", "json_get_string", "json_get_int", "json_get_number", "json_get_bool", "json_has", "json_size", "json_string_at", "json_dump", "read_file", "write_file", "clipboard_read", "clipboard_write", "exit_game", "restart_game", "button", "image_button", "label", "sprite", "toggle", "info_button", "hook", "is_toggled", "set_toggled", "get_setting", "set_setting", "get_saved", "set_saved", "set_position", "set_rotation", "set_opacity", "set_color", "set_enabled", "play_sound", "notify", "window_width", "window_height", "mouse_x", "mouse_y", "set_mouse_position", "random_int", "random_float", "center_x", "center_y", "clamp", "lerp", "distance", "random_chance", "random_choice", "set_anchor", "set_scale_xy", "set_content_size", "set_z_order", "set_cascade_opacity", "remove_node", "node", "set_visible", "set_scale", "set_text", "debug", "warn", "error", "developer", "developers", "desc",
    "early_load", "geode", "gd", "id", "issues", "incompatibilities", "init_project", "log",
    "name", "icon", "node_ids", "on_load", "repository", "links", "resources", "settings", "tags", "api", "version",
]
