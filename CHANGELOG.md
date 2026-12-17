# Changelog

## Unreleased — Shatter-oriented UI expansion

- Added native NineSlice panel, search-field and scroll-list factories.
- Added native Geode SelectList selectors with typed Python selection callbacks.
- Expanded ImGui theming with additional palette colors and scalar/vector style variables.
- Added ImGui child regions, editable short text fields, string-list combos, tabs, tables, tooltips and layout helpers.
- Added a Shatter-style list-first UI example and expanded native/ImGui documentation.
- Added compiler regression tests for the new UI factories and widgets.


## 0.8.0 — Python authoring expansion

- Added a Python-facing per-frame PlayLayer update decorator.
- Added native window-size, random-number and sound helpers.
- Added sprite-backed image buttons.
- Added additional Cocos2d node manipulation helpers: anchor, independent X/Y scale, content size, z-order, cascade opacity and removal.
- Added node-handle getters and native Cocos2d movement, scale, rotation, fade, tint, blink and jump actions.
- Added a chaptered developer manual and MkDocs navigation.
- Added documentation build validation to CI.
- Added a gameplay basics example and expanded compiler regression tests.
- Fixed source repository discovery to reject links that are not repository roots.
- Fixed optional documentation dependency metadata and remove-node argument validation.

This is a pre-alpha release. It is not a complete port of all Geode, Cocos2d or Geometry Dash APIs.
