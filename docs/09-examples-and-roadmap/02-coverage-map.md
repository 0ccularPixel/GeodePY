# 9.2 API coverage map

The legacy coverage matrix remains available in geode-api-map.md. It records whether each subsystem is implemented, partial, discovery-only or not implemented.

Current stronger areas include project creation, native build orchestration, metadata, dependencies, logging, settings, basic Cocos2d UI, type-checked node handles, sprite and label mutation, Geode TextInput configuration, ScrollLayer touch/clip controls, Button scale multipliers, typed hooks, the expanded ImGui integration (themes, child regions, text input, combos, tabs and tables), native NineSlice panels, search fields, ScrollLayer and the real virtualized geode::ListView factory, lazy CCLayer-based pages and Geode's built-in keybind-setting listener. Keybinds currently support one callback per keybind setting and ignore key-up/repeat events. Page support currently covers basic controls and on-demand layer creation; advanced page transitions, custom parent trees and page-local state management remain partial. Native UI theming is currently built from NineSlice textures plus node tint/opacity/transform/action APIs; it is not yet a unified token-based theme engine shared with ImGui. The first Geode 6.1.0 header audit now covers core CCNode, CCSprite, CCLabelBMFont, menu, layer, UI widget, Mod/Loader and web APIs. Runtime-created geode::Button instances now have their own callback decorator and touch/animation configuration methods. NodeIDs layer names are also re-exported at the geodepy root for shorter access. Direct Loader/Mod APIs now expose installed-mod metadata, developer lists, runtime game/Geode versions, installed-mod counts and launch flags without requiring C++ or an external helper mod. Native GameManager helpers expose boolean/integer game variables and player profile selections (icons, colors, glow, trails, ship fire, death effect and jetpack), while PlayLayer/PlayerObject helpers expose completion, practice/gameplay status, player positions, speed, death, grounded, dash, flight and platformer state. These gameplay queries are null-safe and accept only player indices 1 or 2. Use `geodepy sdk-coverage` with the local SDK and Clang to produce a complete method-level unmatched report; name matching is a first-pass heuristic, not proof of overload parity.

---

| [Prev Page](01-examples.md) | 9.2 - Coverage Map | [Next Page](03-roadmap.md) |
|:---|:---:|---:|


The source-level Geode 6.1.0 header-family audit and prioritised backlog are in [SDK coverage audit](03-sdk-coverage-audit.md). Generate a local method-level report with `geodepy sdk-coverage`.
