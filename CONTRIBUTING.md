# Contributing to GeodePy

GeodePy aims to be a Python-first authoring layer for native Geode mods. Contributions should expand the Python API without weakening native correctness.

## Development setup

~~~powershell
py -m pip install -e ".[dev,docs]"
pytest
mkdocs build --strict
~~~

## Feature acceptance checklist

A feature is not complete merely because a Python function exists. A compiler feature should include:

1. A documented Python API with precise argument and return semantics.
2. AST validation and a source-located diagnostic for invalid usage.
3. Native C++ lowering against the intended Geode/Cocos2d API.
4. A compiler test asserting the emitted native code.
5. A negative test for invalid or unsupported usage.
6. A documentation example that matches the compiler behavior.
7. Where feasible, a native build against the target Geode SDK.

## Compatibility

Do not assume Geode API signatures across releases. Check the headers for the target SDK. Prefer Clang AST discovery over regex parsing for C++ declarations. If a feature depends on a particular SDK or game version, record that requirement.

## Safety and correctness

- Do not execute arbitrary author Python during compilation.
- Do not silently drop unsupported AST nodes.
- Do not infer private third-party implementation symbols as public API.
- Do not copy third-party implementation code into generated mods.
- Validate resource paths and C++ type strings before emitting code.
- Keep generated C++ and source maps deterministic where possible.

## Tests

Run the full Python test matrix locally when possible. CI runs the test suite on supported Python versions and builds the MkDocs site with strict link checking.
