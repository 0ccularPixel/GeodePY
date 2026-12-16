# 5.1 Setup and build integration

Add a parameterless @geodepy.on_imgui handler. The compiler adds imgui-cocos.hpp and injects the gd-imgui-cocos CMake dependency into a standard GeodePy-generated CMakeLists.txt.

The dependency is fetched during native CMake configuration, so the first build requires network access. The default Dear ImGui version is v1.92.3 and the gd-imgui-cocos ref defaults to main. For reproducible releases, set GEODEPY_IMGUI_COCOS_REF to a tested commit.

This integration is external to the base Geode SDK. Confirm the library and your selected Geode target platform build successfully before distributing a mod.