# 7.2 Interactive build control center

Open the build menu with:

~~~powershell
geodepy build . --menu
~~~

Choose incremental build, clean rebuild, compile-only, build-and-launch, or skip GeodePy dependency source/API discovery. Then choose automatic backend selection, forced Ninja, or the Geode CLI default backend.

The normal build command remains non-interactive. Use --clean for a clean configure, --launch to start Geometry Dash after a successful build, --no-ninja to use the default backend, and --no-dependency-discovery to skip GeodePy's remote source/header inspection. The Geode CLI still resolves declared dependencies.

---

| [Prev Page](01-cli.md) | 7.2 - Build Control Center | [Next Page](03-diagnostics.md) |
|:---|:---:|---:|
