# 8.2 Compiler pipeline

The compiler parses main.py with Python's AST module, extracts literal metadata and dependency declarations, validates lifecycle handlers and UI declarations, then lowers supported expressions and statements into C++.

Generated outputs include src/main.cpp, src/geodepy_node_ids.hpp, updated mod.json and .geodepy-map.json.

The generated C++ is built by Geode CLI. GeodePy does not bundle CPython, interpret Python at runtime, or translate arbitrary Python syntax. Unsupported syntax should fail with a source-located diagnostic.

---

| [Prev Page](01-sdk-scanning.md) | 8.2 - Compiler Pipeline | [Next Page](03-architecture.md) |
|:---|:---:|---:|
