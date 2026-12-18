# Layout Studio (foundation)

This is the first GeodePy-authored UI scaffold for Layout Studio.

## Included

- Dear ImGui workspace with hierarchy, viewport and inspector panels.
- Layer selector for the planned Geometry Dash UI targets.
- Selectable demonstration objects.
- Editable transform values (position, scale, rotation and opacity).
- Visibility toggle.
- Per-layer local property persistence.
- Save-layout marker and reset-selected-object action.
- No online sharing or upload/download functionality.

## Important implementation boundary

The current hierarchy uses demonstration objects and the viewport is a placeholder. It does not yet enumerate arbitrary live Cocos2d nodes or apply the edited values to the actual game scene. Those capabilities require a native scene/object adapter and must be implemented against supported Geode/Cocos2d APIs, layer by layer.

The ImGui callback is intentionally kept separate from the object adapter so the UI can be expanded without coupling it to one game's layer implementation.

## Use

Copy `main.py` into a Geode project created with the GeodePy ImGui template, then run:

```powershell
geodepy compile .
geodepy build .
```

The generated project must include the ImGui CMake integration (`gd-imgui-cocos`), as in GeodePy's `imgui_overlay` example.

This is a development scaffold, not a release-ready mod. Verify the current GeodePy ImGui API and build output before extending it.