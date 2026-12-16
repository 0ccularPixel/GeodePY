# 5.1 Setup and build integration

Add a parameterless @geodepy.on_imgui handler. The compiler adds imgui-cocos.hpp and injects the gd-imgui-cocos CMake dependency into a standard GeodePy-generated CMakeLists.txt.

The dependency is fetched during native CMake configuration, so the first build requires network access. GeodePy pins gd-imgui-cocos to commit `934958c68b1f050a8976d893584fa71368c1df1f`, which removes outdated Cocos input overrides and includes the newer Geometry Dash input paths. Dear ImGui defaults to v1.92.4. These are controlled by the CMake cache variables `GEODEPY_IMGUI_COCOS_COMMIT` and `GEODEPY_IMGUI_VERSION`. Existing projects are migrated automatically when `geodepy compile` or `geodepy build` runs.

This integration is external to the base Geode SDK. Confirm the library and your selected Geode target platform build successfully before distributing a mod.

---

| [Prev Page](index.md) | 5.1 - Setup | [Next Page](02-widgets.md) |
|:---|:---:|---:|
