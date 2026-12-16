# 7.3 Build stages and diagnostics

A build has three main stages:

1. Dependency metadata/source/API discovery.
2. Python AST validation and C++ generation.
3. Native Geode CLI CMake/Ninja build.

A failure in stage 2 is a GeodePy diagnostic and includes the Python source location. A failure in stage 3 is a C++ or CMake diagnostic. The source map may connect generated C++ lines back to Python lines.

Fix the first concrete compiler error. Later Ninja messages often only report that a target failed. Preserve the full output when reporting a build problem.

---

| [Prev Page](02-build-control-center.md) | 7.3 - Diagnostics | [Next Page](04-multi-file-projects.md) |
|:---|:---:|---:|
