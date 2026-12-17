"""Curated, versioned metadata for commonly used Geode APIs."""
from __future__ import annotations
from typing import Any

BUILTIN_APIS: dict[str, dict[str, Any]] = {
    "geode.log": {
        "kind": "namespace", "cpp": "geode::log",
        "description": "Geode logging utilities.",
        "members": {
            "info": {"kind": "function", "cpp": "geode::log::info", "signature": "info(message)", "supported_by_prototype": True},
            "warn": {"kind": "function", "cpp": "geode::log::warn", "signature": "warn(message)"},
            "error": {"kind": "function", "cpp": "geode::log::error", "signature": "error(message)"},
            "debug": {"kind": "function", "cpp": "geode::log::debug", "signature": "debug(message)"},
        },
        "source": "https://docs.geode-sdk.org/",
    },
    "geode.Mod": {"kind": "class", "cpp": "geode::Mod", "description": "Loaded Geode mod instance and metadata APIs.", "source": "https://docs.geode-sdk.org/"},
    "geode.Loader": {"kind": "class", "cpp": "geode::Loader", "description": "Geode loader and installed-mod discovery APIs.", "source": "https://docs.geode-sdk.org/"},
    "geode.EventListener": {"kind": "class", "cpp": "geode::EventListener", "description": "Geode event listener base type.", "source": "https://docs.geode-sdk.org/"},
    "geode.hooks": {"kind": "concept", "cpp": "Geode $modify / $override", "description": "Compile-time hook and modification system; requires SDK-aware native lowering.", "source": "https://docs.geode-sdk.org/"},
    "geode.events": {"kind": "concept", "cpp": "geode::EventListener", "description": "Event listeners and event propagation.", "source": "https://docs.geode-sdk.org/"},
    "cocos2d.CCNode": {
        "kind": "class", "cpp": "cocos2d::CCNode",
        "description": "Base scene-graph node with stable string-ID lookup.",
        "members": {
            "getID": {"kind": "method", "signature": "getID() -> std::string"},
            "setID": {"kind": "method", "signature": "setID(std::string)"},
            "getChildByID": {"kind": "method", "signature": "getChildByID(id) -> CCNode*"},
            "getPositionX": {"kind": "method", "signature": "getPositionX() -> float"},
            "getPositionY": {"kind": "method", "signature": "getPositionY() -> float"},
            "getContentSize": {"kind": "method", "signature": "getContentSize() -> CCSize"},
            "getAnchorPoint": {"kind": "method", "signature": "getAnchorPoint() -> CCPoint"},
            "getScale": {"kind": "method", "signature": "getScale() -> float"},
            "getRotation": {"kind": "method", "signature": "getRotation() -> float"},
            "getZOrder": {"kind": "method", "signature": "getZOrder() -> int"},
        },
        "source": "https://docs.geode-sdk.org/tutorials/nodetree/",
    },
    "geode.node_ids": {
        "kind": "namespace", "cpp": "geode::node_ids",
        "description": "Helpers for assigning stable IDs to nodes in Geode-registered layers.",
        "members": {
            "setIDSafe": {"kind": "function", "signature": "setIDSafe(node, index, id)"},
            "setIDs": {"kind": "function", "signature": "setIDs(node, startIndex, ids...)"},
        },
        "source": "https://github.com/geode-sdk/geode/blob/main/loader/include/Geode/utils/NodeIDs.hpp",
    },
    "geodepy.node_ids": {
        "kind": "catalog", "cpp": "geodepy::node_ids",
        "description": "Versioned Python and generated C++ constants for common Geometry Dash layer IDs.",
        "source": "https://github.com/geode-sdk/NodeIDs",
    },
    "cocos2d.CCLayer": {"kind": "class", "cpp": "cocos2d::CCLayer", "description": "Base layer node.", "source": "https://docs.geode-sdk.org/"},
    "cocos2d.CCSprite": {"kind": "class", "cpp": "cocos2d::CCSprite", "description": "2D sprite node.", "source": "https://docs.geode-sdk.org/"},
    "cocos2d.CCLabelBMFont": {"kind": "class", "cpp": "cocos2d::CCLabelBMFont", "description": "Bitmap-font label node.", "source": "https://docs.geode-sdk.org/"},
    "cocos2d.CCScene": {"kind": "class", "cpp": "cocos2d::CCScene", "description": "Root scene node used by the Cocos2d scene director.", "source": "https://docs.geode-sdk.org/"},
    "cocos2d.CCDirector": {"kind": "class", "cpp": "cocos2d::CCDirector", "description": "Scene director and window/view-size access.", "source": "https://docs.geode-sdk.org/"},
    "cocos2d.CCMenu": {"kind": "class", "cpp": "cocos2d::CCMenu", "description": "Interactive menu container for menu items.", "source": "https://docs.geode-sdk.org/"},
    "cocos2d.CCMenuItem": {"kind": "class", "cpp": "cocos2d::CCMenuItem", "description": "Base class for clickable Cocos2d menu items.", "source": "https://docs.geode-sdk.org/"},
    "geode.CCMenuItemSpriteExtra": {"kind": "class", "cpp": "geode::CCMenuItemSpriteExtra", "description": "Geode menu item with sprite-based visuals and a selector callback.", "source": "https://docs.geode-sdk.org/"},
    "cocos2d.CCMenuItemToggler": {"kind": "class", "cpp": "cocos2d::CCMenuItemToggler", "description": "Two-state menu item commonly used for checkbox controls.", "source": "https://docs.geode-sdk.org/"},
    "cocos2d.CCAction": {"kind": "class", "cpp": "cocos2d::CCAction", "description": "Base class for timed and sequence-based node actions.", "source": "https://docs.geode-sdk.org/"},
    "cocos2d.CCScheduler": {"kind": "class", "cpp": "cocos2d::CCScheduler", "description": "Schedules callbacks and timed updates on the Cocos2d thread.", "source": "https://docs.geode-sdk.org/"},
    "geodepy.notify": {
        "kind": "function", "cpp": "geode::Notification::create",
        "description": "Show a small queued Geode toast notification.",
        "signature": 'notify(message: str, icon: str = "info", duration: float = 1.8) -> None',
        "supported_by_prototype": True,
        "source": "https://github.com/geode-sdk/geode/blob/v6.1.0/loader/include/Geode/ui/Notification.hpp",
    },
    "geodepy.is_mod_loaded": {
        "kind": "function", "cpp": "geode::Loader::isModLoaded",
        "description": "Check whether an optional Geode dependency is currently loaded.",
        "signature": "is_mod_loaded(mod_id: str) -> bool",
        "supported_by_prototype": True,
        "source": "https://docs.geode-sdk.org/",
    },
    "geodepy.is_mod_installed": {
        "kind": "function", "cpp": "geode::Loader::isModInstalled",
        "description": "Check whether an optional Geode dependency is installed, whether or not it is loaded.",
        "signature": "is_mod_installed(mod_id: str) -> bool",
        "supported_by_prototype": True,
        "source": "https://docs.geode-sdk.org/",
    },
    "api.geode.custom_keybinds": {
        "kind": "external_dependency", "mod_id": "geode.custom-keybinds",
        "description": "Geode's cross-platform custom keybind settings and input integration.",
        "source": "https://github.com/geode-sdk/CustomKeybinds",
    },
    "api.imgui": {
        "kind": "external_library", "cpp": "ImGui",
        "description": "Immediate-mode UI through matcool/gd-imgui-cocos; available in @geodepy.on_imgui handlers.",
        "header": "imgui-cocos.hpp",
        "source": "https://github.com/matcool/gd-imgui-cocos",
    },
    "api.geode.texture_loader": {
        "kind": "external_dependency", "mod_id": "geode.texture-loader",
        "header": "geode.texture-loader/include/TextureLoader.hpp",
        "description": "Texture Loader public API for pack discovery and application.",
        "members": ["isLoaded", "getAvailablePacks", "getAppliedPacks", "openPopup"],
        "source": "https://github.com/geode-sdk/textureldr",
    },
    "api.hjfod.gmd_api": {
        "kind": "external_dependency", "mod_id": "hjfod.gmd-api",
        "header": "hjfod.gmd-api/include/GMD.hpp",
        "description": "GMD file API distributed as a Geode Index dependency.",
        "source": "https://docs.geode-sdk.org/mods/dependencies/",
    },
    "geodepy.web_get": {
        "kind": "function", "cpp": "geode::utils::web::WebRequest / geode::async::spawn",
        "description": "Perform a non-blocking GET request and dispatch the response body and HTTP status to a native callback on the main thread.",
        "signature": "web_get(url, callback)",
        "supported_by_prototype": True,
        "source": "https://github.com/geode-sdk/geode/blob/v6.1.0/loader/include/Geode/utils/web.hpp",
    },
    "geodepy.open_url": {
        "kind": "function", "cpp": "geode::utils::web::openLinkInBrowser",
        "description": "Open a safe HTTP, HTTPS or mailto URL in the system browser.",
        "signature": "open_url(url: str) -> None",
        "supported_by_prototype": True,
        "source": "https://github.com/geode-sdk/geode/blob/v6.1.0/loader/include/Geode/utils/web.hpp",
    },
    "geodepy.nine_slice": {
        "kind": "factory", "cpp": "geode::NineSlice",
        "description": "Create a resizable native nine-slice sprite node.",
        "signature": "nine_slice(frame, width, height, inset=16)",
        "supported_by_prototype": True,
        "source": "https://github.com/geode-sdk/geode/blob/v6.1.0/loader/include/Geode/ui/NineSlice.hpp",
    },
    "geodepy.text_input": {
        "kind": "factory", "cpp": "geode::TextInput",
        "description": "Create a native Geode text input field.",
        "signature": "text_input(width, placeholder='')",
        "supported_by_prototype": True,
        "source": "https://github.com/geode-sdk/geode/blob/v6.1.0/loader/include/Geode/ui/TextInput.hpp",
    },
    "geodepy.scroll_layer": {
        "kind": "factory", "cpp": "geode::ScrollLayer",
        "description": "Create a native vertical scroll layer with clipping.",
        "signature": "scroll_layer(width, height)",
        "supported_by_prototype": True,
        "source": "https://github.com/geode-sdk/geode/blob/v6.1.0/loader/include/Geode/ui/ScrollLayer.hpp",
    },
    "geodepy.loading_spinner": {
        "kind": "factory", "cpp": "geode::LoadingSpinner",
        "description": "Create a native Geode loading spinner.",
        "signature": "loading_spinner(size=32)",
        "supported_by_prototype": True,
        "source": "https://github.com/geode-sdk/geode/blob/v6.1.0/loader/include/Geode/ui/LoadingSpinner.hpp",
    },
    "geodepy.on_keybind": {
        "kind": "decorator", "cpp": "listenForKeybindSettingPresses",
        "description": "Connect a parameterless Python handler to a user-configurable Geode keybind setting.",
        "signature": "@on_keybind(setting_id)",
        "source": "https://github.com/geode-sdk/docs/blob/main/mods/settings.md",
    },
    "geodepy.page": {
        "kind": "decorator", "cpp": "CCLayer",
        "description": "Declare a separate Cocos2d page layer whose instance and controls are constructed on demand.",
        "signature": "@page(page_id)",
        "source": "https://docs.geode-sdk.org/",
    },
    "geodepy.open_page": {
        "kind": "function", "cpp": "CCDirector / CCLayer",
        "description": "Create and open a declared page layer, reusing an already-open instance.",
        "signature": "open_page(page_id: str) -> None",
        "supported_by_prototype": True,
        "source": "https://docs.geode-sdk.org/",
    },
    "geodepy.change_page": {
        "kind": "function", "cpp": "CCNode / CCMenuItem",
        "description": "Switch to an existing menu/page node by Cocos2d node ID; activates menu items or shows the target while hiding sibling pages.",
        "signature": "change_page(node_id: str) -> None",
        "supported_by_prototype": True,
        "source": "https://docs.geode-sdk.org/",
    },
    "geodepy.open_game_menu": {
        "kind": "function", "cpp": "MenuLayer::openOptions",
        "description": "Open Settings or Video Settings, or activate/show a Cocos2d node by its node ID.",
        "signature": "open_game_menu(target: str) -> None",
        "supported_by_prototype": True,
        "source": "https://gd.tcbot.pro/2.2091/win/GeometryDash.exe/broma/fn/MenuLayer%3A%3AopenOptions",
    },
    "geodepy.close_page": {
        "kind": "function", "cpp": "CCNode::removeFromParentAndCleanup",
        "description": "Remove a declared page layer from the running scene.",
        "signature": "close_page(page_id: str) -> None",
        "supported_by_prototype": True,
        "source": "https://docs.geode-sdk.org/",
    },
}


def get_api(name: str) -> dict[str, Any] | None:
    """Return built-in API metadata by dotted Python-facing name."""
    return BUILTIN_APIS.get(name)


# Native SDK surface additions for dynamic catalogue construction
BUILTIN_APIS.update({
    "geodepy.container": {"kind": "factory", "cpp": "cocos2d::CCNode::create", "signature": "container() -> CCNode*", "supported_by_prototype": True},
    "geodepy.label_node": {"kind": "factory", "cpp": "cocos2d::CCLabelBMFont::create", "signature": "label_node(text, font='bigFont.fnt') -> CCNode*", "supported_by_prototype": True},
    "geodepy.sprite_node": {"kind": "factory", "cpp": "cocos2d::CCSprite::createWithSpriteFrameName", "signature": "sprite_node(frame) -> CCNode*", "supported_by_prototype": True},
    "geodepy.web_request": {"kind": "function", "cpp": "geode::utils::web::WebRequest / geode::async::spawn", "signature": "web_request(method, url, body, callback)", "supported_by_prototype": True},
})


BUILTIN_APIS.update({
    "geodepy.on_text_change": {
        "kind": "decorator",
        "cpp": "geode::TextInput::setCallback",
        "description": "Register a native TextInput change handler that receives the new text.",
        "signature": "@on_text_change def changed(value: str): ...",
        "supported_by_prototype": True,
        "source": "https://github.com/geode-sdk/geode/blob/v6.1.0/loader/include/Geode/ui/TextInput.hpp",
    },
    "geodepy.scene_node": {
        "kind": "function",
        "cpp": "CCDirector::sharedDirector()->getRunningScene()->getChildByIDRecursive",
        "description": "Find a node by ID in the running Cocos2d scene.",
        "signature": "scene_node(node_id: str) -> CCNode*",
        "supported_by_prototype": True,
        "source": "https://github.com/geode-sdk/geode/blob/v6.1.0/loader/include/Geode/cocos/base_nodes/CCNode.h",
    },
})


BUILTIN_APIS.update({
    "geodepy.json_parse": {"kind": "function", "cpp": "matjson::parse", "signature": "json_parse(source: str) -> matjson::Value", "description": "Parse JSON text with Geode's matjson library; invalid input returns an empty object.", "supported_by_prototype": True, "source": "https://github.com/geode-sdk/json/blob/main/include/matjson.hpp"},
    "geodepy.json_get_string": {"kind": "function", "cpp": "matjson::Value::get / as<std::string>", "signature": "json_get_string(value, key, default='') -> str", "supported_by_prototype": True},
    "geodepy.json_get_int": {"kind": "function", "cpp": "matjson::Value::get / as<long long>", "signature": "json_get_int(value, key, default=0) -> int", "supported_by_prototype": True},
    "geodepy.json_get_number": {"kind": "function", "cpp": "matjson::Value::get / as<double>", "signature": "json_get_number(value, key, default=0.0) -> float", "supported_by_prototype": True},
    "geodepy.json_get_bool": {"kind": "function", "cpp": "matjson::Value::get / as<bool>", "signature": "json_get_bool(value, key, default=False) -> bool", "supported_by_prototype": True},
    "geodepy.json_has": {"kind": "function", "cpp": "matjson::Value::contains", "signature": "json_has(value, key) -> bool", "supported_by_prototype": True},
    "geodepy.json_size": {"kind": "function", "cpp": "matjson::Value::size", "signature": "json_size(value) -> int", "supported_by_prototype": True},
    "geodepy.json_string_at": {"kind": "function", "cpp": "matjson::Value::get(index) / as<std::string>", "signature": "json_string_at(value, index, default='') -> str", "supported_by_prototype": True},
    "geodepy.json_dump": {"kind": "function", "cpp": "matjson::Value::dump", "signature": "json_dump(value, indentation=2) -> str", "supported_by_prototype": True},
})

BUILTIN_APIS.update({
    "geodepy.read_file": {"kind": "function", "cpp": "geode::utils::file::readString / Mod::getSaveDir", "signature": "read_file(path, default='') -> str", "description": "Read UTF-8 text from the mod-private save directory.", "supported_by_prototype": True, "source": "https://github.com/geode-sdk/geode/blob/v6.1.0/loader/include/Geode/utils/file.hpp"},
    "geodepy.write_file": {"kind": "function", "cpp": "geode::utils::file::writeString / Mod::getSaveDir", "signature": "write_file(path, contents) -> bool", "description": "Write UTF-8 text to the mod-private save directory.", "supported_by_prototype": True, "source": "https://github.com/geode-sdk/geode/blob/v6.1.0/loader/include/Geode/utils/file.hpp"},
})

BUILTIN_APIS.update({
    "geodepy.node.set_enter_callback": {"kind": "method", "cpp": "geode::TextInput::setEnterCallback", "signature": "field.set_enter_callback(handler)", "description": "Call a text-change handler when Enter is pressed in a TextInput.", "supported_by_prototype": True, "source": "https://github.com/geode-sdk/geode/blob/v6.1.0/loader/include/Geode/ui/TextInput.hpp"},
})


BUILTIN_APIS.update({
    "geodepy.web_request_ex": {"kind": "function", "cpp": "geode::utils::web::WebRequest / geode::async::TaskHolder", "signature": "web_request_ex(request_id, method, url, body, headers, params, timeout, callback, progress_callback=None)", "description": "Send a configured asynchronous HTTP request with headers, URL parameters, timeout, progress and cancellation.", "supported_by_prototype": True, "source": "https://github.com/geode-sdk/geode/blob/v6.1.0/loader/include/Geode/utils/web.hpp"},
    "geodepy.cancel_web_request": {"kind": "function", "cpp": "geode::async::TaskHolder::cancel", "signature": "cancel_web_request(request_id) -> None", "description": "Cancel a pending configured HTTP request.", "supported_by_prototype": True, "source": "https://github.com/geode-sdk/geode/blob/v6.1.0/loader/include/Geode/utils/async.hpp"},
    "geodepy.on_web_progress": {"kind": "decorator", "cpp": "geode::utils::web::WebRequest::onProgress", "signature": "@on_web_progress def callback(download_percent, upload_percent)", "description": "Receive HTTP download and upload progress percentages.", "supported_by_prototype": True, "source": "https://github.com/geode-sdk/geode/blob/v6.1.0/loader/include/Geode/utils/web.hpp"},
    "geodepy.confirm": {"kind": "function", "cpp": "geode::createQuickPopup", "signature": "confirm(title, message, callback, confirm_text='Confirm', cancel_text='Cancel')", "description": "Show a native two-button confirmation popup.", "supported_by_prototype": True, "source": "https://github.com/geode-sdk/geode/blob/v6.1.0/loader/include/Geode/ui/Popup.hpp"},
    "geodepy.markdown_popup": {"kind": "function", "cpp": "geode::MDPopup::create", "signature": "markdown_popup(title, markdown, callback, confirm_text='OK', cancel_text='Cancel')", "description": "Show a native Markdown popup.", "supported_by_prototype": True, "source": "https://github.com/geode-sdk/geode/blob/v6.1.0/loader/include/Geode/ui/MDPopup.hpp"},
    "geodepy.pick_file": {"kind": "function", "cpp": "geode::utils::file::pick / geode::async::TaskHolder", "signature": "pick_file(callback, mode='open')", "description": "Open the native file picker for a file, save target, or folder.", "supported_by_prototype": True, "source": "https://github.com/geode-sdk/geode/blob/v6.1.0/loader/include/Geode/utils/file.hpp"},
    "geodepy.on_file_picked": {"kind": "decorator", "cpp": "geode::utils::file::PickResult", "signature": "@on_file_picked def callback(path, selected)", "description": "Receive the selected path or a cancellation/failure result.", "supported_by_prototype": True, "source": "https://github.com/geode-sdk/geode/blob/v6.1.0/loader/include/Geode/utils/file.hpp"},
    "geodepy.on_keyboard": {"kind": "decorator", "cpp": "geode::KeyboardInputEvent", "signature": "@on_keyboard def callback(key, action, modifiers)", "description": "Listen to global Geode keyboard input without consuming it.", "supported_by_prototype": True, "source": "https://github.com/geode-sdk/geode/blob/v6.1.0/loader/include/Geode/utils/Keyboard.hpp"},
    "geodepy.on_text_focus": {"kind": "decorator", "cpp": "geode::TextInput::setFocusCallback", "signature": "@on_text_focus def callback(focused)", "description": "Receive TextInput focus and unfocus changes.", "supported_by_prototype": True, "source": "https://github.com/geode-sdk/geode/blob/v6.1.0/loader/include/Geode/ui/TextInput.hpp"},
    "geodepy.on_game_event": {"kind": "decorator", "cpp": "$on_game / geode::GameEvent", "signature": "@on_game_event('ModsLoaded')", "description": "Listen to one of Geode's built-in game lifecycle events.", "supported_by_prototype": True, "source": "https://github.com/geode-sdk/geode/blob/v6.1.0/loader/include/Geode/loader/GameEvent.hpp"},
    "geodepy.on_scene_change": {"kind": "decorator", "cpp": "geode::SceneEvent", "signature": "@on_scene_change", "description": "Receive a notification before the running scene is switched.", "supported_by_prototype": True, "source": "https://github.com/geode-sdk/geode/blob/v6.1.0/loader/include/Geode/ui/SceneEvent.hpp"},
    "geodepy.json_object": {"kind": "function", "cpp": "matjson::Value::object", "signature": "json_object() -> matjson::Value", "description": "Create a mutable JSON object.", "supported_by_prototype": True},
    "geodepy.json_array": {"kind": "function", "cpp": "matjson::Value::array", "signature": "json_array() -> matjson::Value", "description": "Create a mutable JSON array.", "supported_by_prototype": True},
    "geodepy.json_get_value": {"kind": "function", "cpp": "matjson::Value::operator[]", "signature": "json_get_value(value, key) -> matjson::Value", "description": "Read a nested JSON object value.", "supported_by_prototype": True},
    "geodepy.json_value_at": {"kind": "function", "cpp": "matjson::Value::get", "signature": "json_value_at(value, index) -> matjson::Value", "description": "Read a nested JSON array value by index.", "supported_by_prototype": True},
    "geodepy.json_set": {"kind": "function", "cpp": "matjson::Value::operator[]", "signature": "json_set(value, key, item) -> None", "description": "Set an object property to another JSON value.", "supported_by_prototype": True},
    "geodepy.json_set_string": {"kind": "function", "cpp": "matjson::Value::operator[]", "signature": "json_set_string(value, key, item) -> None", "description": "Set a JSON string property.", "supported_by_prototype": True},
    "geodepy.json_set_int": {"kind": "function", "cpp": "matjson::Value::operator[]", "signature": "json_set_int(value, key, item) -> None", "description": "Set a JSON integer property.", "supported_by_prototype": True},
    "geodepy.json_set_number": {"kind": "function", "cpp": "matjson::Value::operator[]", "signature": "json_set_number(value, key, item) -> None", "description": "Set a JSON numeric property.", "supported_by_prototype": True},
    "geodepy.json_set_bool": {"kind": "function", "cpp": "matjson::Value::operator[]", "signature": "json_set_bool(value, key, item) -> None", "description": "Set a JSON boolean property.", "supported_by_prototype": True},
    "geodepy.json_push": {"kind": "function", "cpp": "matjson::Value::push", "signature": "json_push(value, item) -> None", "description": "Append a JSON value to an array.", "supported_by_prototype": True},
    "geodepy.preload_sound": {"kind": "function", "cpp": "FMODAudioEngine::preloadEffect", "signature": "preload_sound(sound) -> None", "description": "Preload a Geometry Dash sound effect.", "supported_by_prototype": True},
    "geodepy.preload_music": {"kind": "function", "cpp": "FMODAudioEngine::preloadMusic", "signature": "preload_music(path, no_release=False, music_id=0) -> None", "description": "Preload a music resource.", "supported_by_prototype": True},
    "geodepy.play_music": {"kind": "function", "cpp": "FMODAudioEngine::playMusic", "signature": "play_music(path, loop=True, fade_in=0.0, channel=0) -> None", "description": "Play music on an FMOD channel.", "supported_by_prototype": True},
    "geodepy.stop_music": {"kind": "function", "cpp": "FMODAudioEngine::stopMusic", "signature": "stop_music(channel=0) -> None", "description": "Stop music on an FMOD channel.", "supported_by_prototype": True},
    "geodepy.set_music_volume": {"kind": "function", "cpp": "FMODAudioEngine::setBackgroundMusicVolume", "signature": "set_music_volume(volume) -> None", "description": "Set Geometry Dash background music volume.", "supported_by_prototype": True},
    "geodepy.set_sound_volume": {"kind": "function", "cpp": "FMODAudioEngine::setEffectsVolume", "signature": "set_sound_volume(volume) -> None", "description": "Set Geometry Dash sound-effects volume.", "supported_by_prototype": True},
    "geodepy.load_sprite_sheet": {"kind": "function", "cpp": "CCSpriteFrameCache::addSpriteFramesWithFile", "signature": "load_sprite_sheet(plist) -> None", "description": "Load a Cocos2d sprite sheet and its frame metadata.", "supported_by_prototype": True},
    "geodepy.sprite_file": {"kind": "function", "cpp": "CCSprite::create", "signature": "sprite_file(path) -> CCSprite*", "description": "Create a sprite directly from an image file path.", "supported_by_prototype": True},
    "geodepy.node.set_row_layout": {"kind": "method", "cpp": "CCNode::setLayout / geode::RowLayout", "signature": "node.set_row_layout(gap, grow_cross_axis) -> None", "description": "Apply a native Geode row layout to a container.", "supported_by_prototype": True},
    "geodepy.node.set_column_layout": {"kind": "method", "cpp": "CCNode::setLayout / geode::ColumnLayout", "signature": "node.set_column_layout(gap, grow_cross_axis) -> None", "description": "Apply a native Geode column layout to a container.", "supported_by_prototype": True},
    "geodepy.node.move_to_eased": {"kind": "method", "cpp": "CCEaseInOut::create / CCMoveTo::create", "signature": "node.move_to_eased(duration, x, y, rate)", "description": "Move a node using an eased Cocos2d action.", "supported_by_prototype": True},
    "geodepy.node.fade_to_eased": {"kind": "method", "cpp": "CCEaseInOut::create / CCFadeTo::create", "signature": "node.fade_to_eased(duration, opacity, rate)", "description": "Fade a node using an eased Cocos2d action.", "supported_by_prototype": True},
})


# Expanded native widget/node-handle bindings verified against Geode 6.1.0 headers.
BUILTIN_APIS.update({
    "geodepy.node.is_sprite": {"kind": "method", "cpp": "typeinfo_cast<CCSprite*>", "signature": "node.is_sprite() -> bool", "description": "Check whether a node is a CCSprite.", "supported_by_prototype": True},
    "geodepy.node.is_label": {"kind": "method", "cpp": "typeinfo_cast<CCLabelBMFont*>", "signature": "node.is_label() -> bool", "description": "Check whether a node is a bitmap-font label.", "supported_by_prototype": True},
    "geodepy.node.is_text_input": {"kind": "method", "cpp": "typeinfo_cast<geode::TextInput*>", "signature": "node.is_text_input() -> bool", "description": "Check whether a node is a Geode TextInput.", "supported_by_prototype": True},
    "geodepy.node.is_scroll_layer": {"kind": "method", "cpp": "typeinfo_cast<geode::ScrollLayer*>", "signature": "node.is_scroll_layer() -> bool", "description": "Check whether a node is a Geode ScrollLayer.", "supported_by_prototype": True},
    "geodepy.node.is_menu_item": {"kind": "method", "cpp": "typeinfo_cast<CCMenuItem*>", "signature": "node.is_menu_item() -> bool", "description": "Check whether a node is a Cocos2d menu item.", "supported_by_prototype": True},
    "geodepy.node.is_nine_slice": {"kind": "method", "cpp": "typeinfo_cast<geode::NineSlice*>", "signature": "node.is_nine_slice() -> bool", "description": "Check whether a node is a Geode NineSlice.", "supported_by_prototype": True},
    "geodepy.node.set_sprite_frame": {"kind": "method", "cpp": "CCSprite::setDisplayFrame", "signature": "node.set_sprite_frame(frame: str)", "description": "Replace a CCSprite's current frame by sprite-frame name.", "supported_by_prototype": True},
    "geodepy.node.set_label_text": {"kind": "method", "cpp": "CCLabelBMFont::setString", "signature": "node.set_label_text(text: str)", "description": "Replace the text of a bitmap-font label.", "supported_by_prototype": True},
    "geodepy.node.set_toggled": {"kind": "method", "cpp": "CCMenuItemToggler::toggle", "signature": "node.set_toggled(value: bool)", "description": "Set a native toggle's selected state.", "supported_by_prototype": True},
    "geodepy.node.set_placeholder": {"kind": "method", "cpp": "geode::TextInput::setPlaceholder", "signature": "node.set_placeholder(text: str)", "description": "Set a TextInput placeholder.", "supported_by_prototype": True},
    "geodepy.node.set_label": {"kind": "method", "cpp": "geode::TextInput::setLabel", "signature": "node.set_label(text: str)", "description": "Set the label above a TextInput.", "supported_by_prototype": True},
    "geodepy.node.set_numeric_mode": {"kind": "method", "cpp": "geode::TextInput::setNumericMode", "signature": "node.set_numeric_mode(enabled: bool)", "description": "Configure numeric keyboard mode for a TextInput.", "supported_by_prototype": True},
    "geodepy.node.set_multiline": {"kind": "method", "cpp": "geode::TextInput::setMultiline", "signature": "node.set_multiline(enabled: bool)", "description": "Enable multiline TextInput input.", "supported_by_prototype": True},
    "geodepy.node.set_wrap": {"kind": "method", "cpp": "geode::TextInput::setWrap", "signature": "node.set_wrap(enabled: bool)", "description": "Configure multiline TextInput line wrapping.", "supported_by_prototype": True},
    "geodepy.node.set_password_mode": {"kind": "method", "cpp": "geode::TextInput::setPasswordMode", "signature": "node.set_password_mode(enabled: bool)", "description": "Mask TextInput contents as password characters.", "supported_by_prototype": True},
    "geodepy.node.set_display_emojis": {"kind": "method", "cpp": "geode::TextInput::setDisplayEmojis", "signature": "node.set_display_emojis(enabled: bool)", "description": "Configure emoji rendering in a TextInput.", "supported_by_prototype": True},
    "geodepy.node.set_common_filter": {"kind": "method", "cpp": "geode::TextInput::setCommonFilter", "signature": "node.set_common_filter(name: str)", "description": "Apply a named Geode CommonFilter preset.", "supported_by_prototype": True},
    "geodepy.node.set_alignment": {"kind": "method", "cpp": "geode::TextInput::setAlignment", "signature": "node.set_alignment(name: str)", "description": "Set TextInput text alignment.", "supported_by_prototype": True},
    "geodepy.node.set_text_color": {"kind": "method", "cpp": "geode::TextInput::setTextColor", "signature": "node.set_text_color(r, g, b, a)", "description": "Set TextInput text RGBA color.", "supported_by_prototype": True},
    "geodepy.node.set_placeholder_color": {"kind": "method", "cpp": "geode::TextInput::setPlaceholderColor", "signature": "node.set_placeholder_color(r, g, b, a)", "description": "Set TextInput placeholder RGBA color.", "supported_by_prototype": True},
    "geodepy.node.set_caret_color": {"kind": "method", "cpp": "geode::TextInput::setCaretColor", "signature": "node.set_caret_color(r, g, b, a)", "description": "Set TextInput caret RGBA color.", "supported_by_prototype": True},
    "geodepy.node.set_selection_color": {"kind": "method", "cpp": "geode::TextInput::setSelectionColor", "signature": "node.set_selection_color(r, g, b, a)", "description": "Set TextInput selection RGBA color.", "supported_by_prototype": True},
    "geodepy.node.set_padding": {"kind": "method", "cpp": "geode::TextInput::setPadding", "signature": "node.set_padding(x, y)", "description": "Set TextInput inner padding.", "supported_by_prototype": True},
    "geodepy.node.set_caret_width": {"kind": "method", "cpp": "geode::TextInput::setCaretWidth", "signature": "node.set_caret_width(width)", "description": "Set TextInput caret width.", "supported_by_prototype": True},
    "geodepy.node.hide_background": {"kind": "method", "cpp": "geode::TextInput::hideBG", "signature": "node.hide_background()", "description": "Hide the TextInput background sprite.", "supported_by_prototype": True},
    "geodepy.node.enable_touch_clipping": {"kind": "method", "cpp": "geode::ScrollLayer::enableTouchClipping", "signature": "node.enable_touch_clipping(enabled)", "description": "Configure ScrollLayer touch clipping.", "supported_by_prototype": True},
    "geodepy.node.enable_scroll_clipping": {"kind": "method", "cpp": "geode::ScrollLayer::enableScrollClipping", "signature": "node.enable_scroll_clipping(enabled)", "description": "Configure ScrollLayer content clipping.", "supported_by_prototype": True},
    "geodepy.node.set_stealing_touches": {"kind": "method", "cpp": "geode::ScrollLayer::setStealingTouches", "signature": "node.set_stealing_touches(enabled)", "description": "Configure ScrollLayer touch stealing.", "supported_by_prototype": True},
    "geodepy.node.set_cancel_touch_limit": {"kind": "method", "cpp": "geode::ScrollLayer::setCancelTouchLimit", "signature": "node.set_cancel_touch_limit(limit)", "description": "Set ScrollLayer's touch-cancel threshold.", "supported_by_prototype": True},
    "geodepy.node.set_scale_multiplier": {"kind": "method", "cpp": "geode::Button::setScaleMultiplier", "signature": "node.set_scale_multiplier(multiplier)", "description": "Set Geode Button hover/press scale multiplier.", "supported_by_prototype": True},
})

BUILTIN_APIS.update({
    "geodepy.node.set_overflow_mode": {"kind": "method", "cpp": "geode::TextInput::setOverflowMode", "signature": "node.set_overflow_mode('clip' | 'scale')", "description": "Configure TextInput overflow handling.", "supported_by_prototype": True},
    "geodepy.node.get_filter": {"kind": "method", "cpp": "geode::TextInput::getFilter", "signature": "node.get_filter() -> str", "description": "Read the TextInput character filter.", "supported_by_prototype": True},
    "geodepy.node.scroll_from_top": {"kind": "method", "cpp": "geode::ScrollLayer::getScrollFromTop", "signature": "node.scroll_from_top() -> float", "description": "Read the ScrollLayer's vertical scroll offset.", "supported_by_prototype": True},
    "geodepy.node.cancel_touch_limit": {"kind": "method", "cpp": "geode::ScrollLayer::getCancelTouchLimit", "signature": "node.cancel_touch_limit() -> float", "description": "Read the ScrollLayer touch-cancel threshold.", "supported_by_prototype": True},
    "geodepy.node.is_stealing_touches": {"kind": "method", "cpp": "geode::ScrollLayer::isStealingTouches", "signature": "node.is_stealing_touches() -> bool", "description": "Read ScrollLayer touch-stealing state.", "supported_by_prototype": True},
    "geodepy.node.has_touch_clipping": {"kind": "method", "cpp": "geode::ScrollLayer::hasTouchClipping", "signature": "node.has_touch_clipping() -> bool", "description": "Read ScrollLayer touch clipping state.", "supported_by_prototype": True},
    "geodepy.node.has_scroll_clipping": {"kind": "method", "cpp": "geode::ScrollLayer::hasScrollClipping", "signature": "node.has_scroll_clipping() -> bool", "description": "Read ScrollLayer content clipping state.", "supported_by_prototype": True},
    "geodepy.node.get_stencil": {"kind": "method", "cpp": "geode::ScrollLayer::getStencil", "signature": "node.get_stencil() -> CCNode*", "description": "Retrieve the ScrollLayer clipping stencil.", "supported_by_prototype": True},
    "geodepy.node.set_stencil": {"kind": "method", "cpp": "geode::ScrollLayer::setStencil", "signature": "node.set_stencil(stencil)", "description": "Assign the ScrollLayer clipping stencil node.", "supported_by_prototype": True},
})

 
# Additional core Cocos2d methods audited against Geode 6.1.0 headers.
BUILTIN_APIS.update({
    "geodepy.node.set_order_of_arrival": {"kind": "method", "cpp": "CCNode::setOrderOfArrival", "signature": "node.set_order_of_arrival(value: int)", "description": "Set a node's stable sibling ordering value.", "supported_by_prototype": True},
    "geodepy.node.order_of_arrival": {"kind": "method", "cpp": "CCNode::getOrderOfArrival", "signature": "node.order_of_arrival() -> int", "description": "Read a node's sibling ordering value.", "supported_by_prototype": True},
    "geodepy.node.scaled_content_width": {"kind": "method", "cpp": "CCNode::getScaledContentSize", "signature": "node.scaled_content_width() -> float", "description": "Read the node's scaled content width.", "supported_by_prototype": True},
    "geodepy.node.scaled_content_height": {"kind": "method", "cpp": "CCNode::getScaledContentSize", "signature": "node.scaled_content_height() -> float", "description": "Read the node's scaled content height.", "supported_by_prototype": True},
    "geodepy.node.anchor_point_in_points_x": {"kind": "method", "cpp": "CCNode::getAnchorPointInPoints", "signature": "node.anchor_point_in_points_x() -> float", "description": "Read the anchor point's X coordinate in points.", "supported_by_prototype": True},
    "geodepy.node.anchor_point_in_points_y": {"kind": "method", "cpp": "CCNode::getAnchorPointInPoints", "signature": "node.anchor_point_in_points_y() -> float", "description": "Read the anchor point's Y coordinate in points.", "supported_by_prototype": True},
    "geodepy.node.is_flip_x": {"kind": "method", "cpp": "CCSprite::isFlipX", "signature": "node.is_flip_x() -> bool", "description": "Read a sprite's horizontal flip state.", "supported_by_prototype": True},
    "geodepy.node.is_flip_y": {"kind": "method", "cpp": "CCSprite::isFlipY", "signature": "node.is_flip_y() -> bool", "description": "Read a sprite's vertical flip state.", "supported_by_prototype": True},
    "geodepy.node.is_selected": {"kind": "method", "cpp": "CCMenuItem::isSelected", "signature": "node.is_selected() -> bool", "description": "Read a menu item's selected state.", "supported_by_prototype": True},
    "geodepy.node.set_label_alignment": {"kind": "method", "cpp": "CCLabelBMFont::setAlignment", "signature": "node.set_label_alignment('left' | 'center' | 'right')", "description": "Set bitmap-font label alignment.", "supported_by_prototype": True},
    "geodepy.node.set_label_width": {"kind": "method", "cpp": "CCLabelBMFont::setWidth", "signature": "node.set_label_width(width: float)", "description": "Set bitmap-font label wrapping width.", "supported_by_prototype": True},
    "geodepy.node.set_line_break_without_space": {"kind": "method", "cpp": "CCLabelBMFont::setLineBreakWithoutSpace", "signature": "node.set_line_break_without_space(enabled: bool)", "description": "Allow bitmap-font line breaks without spaces.", "supported_by_prototype": True},
    "geodepy.node.set_user_object": {"kind": "method", "cpp": "CCNode::setUserObject", "signature": "node.set_user_object(key: str, value: node)", "description": "Store a keyed Cocos node user object.", "supported_by_prototype": True},
    "geodepy.node.get_user_object": {"kind": "method", "cpp": "CCNode::getUserObject", "signature": "node.get_user_object(key: str) -> node", "description": "Retrieve a keyed Cocos node user object.", "supported_by_prototype": True},
})

 
# Geode 6.1.0 SliderNode bindings.
BUILTIN_APIS.update({
    "geodepy.slider_node": {"kind": "factory", "cpp": "geode::SliderNode::create", "signature": "slider_node(minimum, maximum, value, callback, alt=False)", "description": "Create a native Geode slider with a Python callback.", "supported_by_prototype": True},
    "geodepy.on_slider_change": {"kind": "event", "cpp": "geode::SliderNode::SliderCallback", "signature": "@on_slider_change(value)", "description": "Receive native slider values as they change.", "supported_by_prototype": True},
    "geodepy.node.slider_min": {"kind": "method", "cpp": "geode::SliderNode::getMin", "signature": "node.slider_min() -> float", "description": "Read the slider minimum.", "supported_by_prototype": True},
    "geodepy.node.slider_max": {"kind": "method", "cpp": "geode::SliderNode::getMax", "signature": "node.slider_max() -> float", "description": "Read the slider maximum.", "supported_by_prototype": True},
    "geodepy.node.slider_value": {"kind": "method", "cpp": "geode::SliderNode::getValue", "signature": "node.slider_value() -> float", "description": "Read the current slider value.", "supported_by_prototype": True},
    "geodepy.node.slider_percent": {"kind": "method", "cpp": "geode::SliderNode::getPercent", "signature": "node.slider_percent() -> float", "description": "Read the slider's normalized percentage.", "supported_by_prototype": True},
    "geodepy.node.slider_snap_step": {"kind": "method", "cpp": "geode::SliderNode::getSnapStep", "signature": "node.slider_snap_step() -> float", "description": "Read the slider snap interval.", "supported_by_prototype": True},
    "geodepy.node.set_slider_min": {"kind": "method", "cpp": "geode::SliderNode::setMin", "signature": "node.set_slider_min(value)", "description": "Set the slider minimum.", "supported_by_prototype": True},
    "geodepy.node.set_slider_max": {"kind": "method", "cpp": "geode::SliderNode::setMax", "signature": "node.set_slider_max(value)", "description": "Set the slider maximum.", "supported_by_prototype": True},
    "geodepy.node.set_slider_value": {"kind": "method", "cpp": "geode::SliderNode::setValue", "signature": "node.set_slider_value(value)", "description": "Set the current slider value.", "supported_by_prototype": True},
    "geodepy.node.set_slider_percent": {"kind": "method", "cpp": "geode::SliderNode::setPercent", "signature": "node.set_slider_percent(value)", "description": "Set the slider's normalized percentage.", "supported_by_prototype": True},
    "geodepy.node.set_slider_snap_step": {"kind": "method", "cpp": "geode::SliderNode::setSnapStep", "signature": "node.set_slider_snap_step(value)", "description": "Set the slider snap interval.", "supported_by_prototype": True},
})

 
# CCLayer input configuration bindings.
BUILTIN_APIS.update({
    "geodepy.node.set_touch_enabled": {"kind": "method", "cpp": "CCLayer::setTouchEnabled", "signature": "node.set_touch_enabled(enabled: bool)", "description": "Enable or disable layer touch input.", "supported_by_prototype": True},
    "geodepy.node.set_keyboard_enabled": {"kind": "method", "cpp": "CCLayer::setKeyboardEnabled", "signature": "node.set_keyboard_enabled(enabled: bool)", "description": "Enable or disable layer keyboard input.", "supported_by_prototype": True},
    "geodepy.node.set_mouse_enabled": {"kind": "method", "cpp": "CCLayer::setMouseEnabled", "signature": "node.set_mouse_enabled(enabled: bool)", "description": "Enable or disable layer mouse input.", "supported_by_prototype": True},
    "geodepy.node.set_keypad_enabled": {"kind": "method", "cpp": "CCLayer::setKeypadEnabled", "signature": "node.set_keypad_enabled(enabled: bool)", "description": "Enable or disable layer keypad input.", "supported_by_prototype": True},
    "geodepy.node.set_accelerometer_enabled": {"kind": "method", "cpp": "CCLayer::setAccelerometerEnabled", "signature": "node.set_accelerometer_enabled(enabled: bool)", "description": "Enable or disable layer accelerometer input.", "supported_by_prototype": True},
    "geodepy.node.set_touch_priority": {"kind": "method", "cpp": "CCLayer::setTouchPriority", "signature": "node.set_touch_priority(priority: int)", "description": "Set layer touch dispatch priority.", "supported_by_prototype": True},
    "geodepy.node.set_accelerometer_interval": {"kind": "method", "cpp": "CCLayer::setAccelerometerInterval", "signature": "node.set_accelerometer_interval(seconds: float)", "description": "Set the accelerometer update interval.", "supported_by_prototype": True},
})

 
# Geode NineSlice theme bindings.
BUILTIN_APIS.update({
    "geodepy.node.set_inset_top": {"kind": "method", "cpp": "geode::NineSlice::setInsetTop", "signature": "node.set_inset_top(value: float)", "description": "Set the NineSlice top inset.", "supported_by_prototype": True},
    "geodepy.node.set_inset_right": {"kind": "method", "cpp": "geode::NineSlice::setInsetRight", "signature": "node.set_inset_right(value: float)", "description": "Set the NineSlice right inset.", "supported_by_prototype": True},
    "geodepy.node.set_inset_bottom": {"kind": "method", "cpp": "geode::NineSlice::setInsetBottom", "signature": "node.set_inset_bottom(value: float)", "description": "Set the NineSlice bottom inset.", "supported_by_prototype": True},
    "geodepy.node.set_inset_left": {"kind": "method", "cpp": "geode::NineSlice::setInsetLeft", "signature": "node.set_inset_left(value: float)", "description": "Set the NineSlice left inset.", "supported_by_prototype": True},
    "geodepy.node.inset_top": {"kind": "method", "cpp": "geode::NineSlice::getInsetTop", "signature": "node.inset_top() -> float", "description": "Read the NineSlice top inset.", "supported_by_prototype": True},
    "geodepy.node.inset_right": {"kind": "method", "cpp": "geode::NineSlice::getInsetRight", "signature": "node.inset_right() -> float", "description": "Read the NineSlice right inset.", "supported_by_prototype": True},
    "geodepy.node.inset_bottom": {"kind": "method", "cpp": "geode::NineSlice::getInsetBottom", "signature": "node.inset_bottom() -> float", "description": "Read the NineSlice bottom inset.", "supported_by_prototype": True},
    "geodepy.node.inset_left": {"kind": "method", "cpp": "geode::NineSlice::getInsetLeft", "signature": "node.inset_left() -> float", "description": "Read the NineSlice left inset.", "supported_by_prototype": True},
    "geodepy.node.set_nine_slice_scale_multiplier": {"kind": "method", "cpp": "geode::NineSlice::setScaleMultiplier", "signature": "node.set_nine_slice_scale_multiplier(value: float)", "description": "Set NineSlice scaling multiplier.", "supported_by_prototype": True},
    "geodepy.node.nine_slice_scale_multiplier": {"kind": "method", "cpp": "geode::NineSlice::getScaleMultiplier", "signature": "node.nine_slice_scale_multiplier() -> float", "description": "Read NineSlice scaling multiplier.", "supported_by_prototype": True},
    "geodepy.node.repeat_center": {"kind": "method", "cpp": "geode::NineSlice::getRepeatCenter", "signature": "node.repeat_center() -> bool", "description": "Read whether NineSlice center texture repeats.", "supported_by_prototype": True},
})

 
BUILTIN_APIS.update({
    "geodepy.node.set_cursor_pos": {"kind": "method", "cpp": "geode::TextInput::setCursorPos", "signature": "node.set_cursor_pos(position: int)", "description": "Set the TextInput caret position.", "supported_by_prototype": True},
    "geodepy.node.cursor_pos": {"kind": "method", "cpp": "geode::TextInput::getCursorPos", "signature": "node.cursor_pos() -> int", "description": "Read the TextInput caret position.", "supported_by_prototype": True},
    "geodepy.node.set_selection": {"kind": "method", "cpp": "geode::TextInput::setSelection", "signature": "node.set_selection(start: int, end: int)", "description": "Select a TextInput character range.", "supported_by_prototype": True},
    "geodepy.node.selected_text": {"kind": "method", "cpp": "geode::TextInput::getSelectedText", "signature": "node.selected_text() -> str", "description": "Read selected TextInput text.", "supported_by_prototype": True},
    "geodepy.node.is_focused": {"kind": "method", "cpp": "geode::TextInput::isFocused", "signature": "node.is_focused() -> bool", "description": "Inspect TextInput keyboard focus.", "supported_by_prototype": True},
})

 
BUILTIN_APIS.update({
    "geodepy.node.link_text_input": {"kind": "method", "cpp": "geode::SliderNode::linkTextInput", "signature": "node.link_text_input(input, precision)", "description": "Link a TextInput to a slider's value.", "supported_by_prototype": True},
    "geodepy.node.unlink_text_input": {"kind": "method", "cpp": "geode::SliderNode::unlinkTextInput", "signature": "node.unlink_text_input()", "description": "Unlink the slider's TextInput.", "supported_by_prototype": True},
    "geodepy.node.link_label": {"kind": "method", "cpp": "geode::SliderNode::linkLabel", "signature": "node.link_label(label, precision)", "description": "Link a label to a slider's value.", "supported_by_prototype": True},
    "geodepy.node.unlink_label": {"kind": "method", "cpp": "geode::SliderNode::unlinkLabel", "signature": "node.unlink_label()", "description": "Unlink the slider's label.", "supported_by_prototype": True},
    "geodepy.node.set_text_input_precision": {"kind": "method", "cpp": "geode::SliderNode::setTextInputPrecision", "signature": "node.set_text_input_precision(precision)", "description": "Set linked TextInput decimal precision.", "supported_by_prototype": True},
    "geodepy.node.set_label_precision": {"kind": "method", "cpp": "geode::SliderNode::setLabelPrecision", "signature": "node.set_label_precision(precision)", "description": "Set linked label decimal precision.", "supported_by_prototype": True},
    "geodepy.node.set_slider_touch_priority": {"kind": "method", "cpp": "geode::SliderNode::setTouchPriority", "signature": "node.set_slider_touch_priority(priority)", "description": "Set slider touch dispatch priority.", "supported_by_prototype": True},
})
