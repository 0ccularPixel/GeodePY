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
