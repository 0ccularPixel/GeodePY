# 6.2 Public API discovery

Use index-mod to inspect a Geode mod's public listing and API headers. Build and test automatically resolve declared dependencies and cache discovered metadata under .geodepy/dependencies.

When Clang is available, GeodePy parses public headers into a symbol index containing classes, methods, enums, signatures and source locations.

Discovery metadata is not the same as generated Python bindings. Until a dedicated wrapper exists, include a public header and use a native C++ escape block for unsupported APIs. The compiler must never invent signatures or silently treat private implementation as public.

---

| [Prev Page](01-dependencies.md) | 6.2 - API Discovery | [Next Page](03-compatibility.md) |
|:---|:---:|---:|
