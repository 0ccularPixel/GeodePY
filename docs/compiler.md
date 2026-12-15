# 7. Compiler internals

## 7.1 Pipeline

1. Parse Python source into an AST.
2. Validate imports, metadata, decorators and declarations.
3. Extract dependencies and UI definitions.
4. Validate callback references and NodeIDs.
5. Lower supported function bodies to C++ statements and expressions.
6. Generate Geode includes, MenuLayer modifications, typed hook classes and $on_mod(Loaded).
7. Write src/main.cpp, the generated NodeIDs header and .geodepy-map.json.
8. Invoke Geode CLI for native build, dependency linking and packaging.

## 7.2 Why AST compilation

The Python AST represents expressions, assignments and control flow structurally. This is safer than regex substitution and enables diagnostics that refer to original Python lines.

## 7.3 Generated C++

Generated C++ includes Geode's main header, the NodeIDs header, explicit includes, standard library headers and modification headers. It is ordinary native C++ compiled against the project's selected Geode SDK.

## 7.4 Source maps

.geodepy-map.json associates generated C++ lines with original Python filename and line number. The build wrapper matches compiler diagnostics that mention main.cpp line numbers and reports the mapped Python location when possible.

## 7.5 C++ escape hatch

include("Header.hpp") adds a C++ include. cpp("literal C++") inserts native source. An f-string can interpolate supported Python expressions inside a callback.

The literal C++ bypasses GeodePy semantic checks. The author is responsible for C++ types, pointer lifetime, ownership, API validity and thread safety. This should not be necessary for features that already have a high-level Python helper.

## 7.6 Clang scanner

The optional scanner parses C++ headers and records qualified names, signatures, return types, parameters, access, static/virtual/const flags and source lines. It needs Clang plus valid include and compiler arguments. It is a discovery index, not yet a complete binding generator.

## 7.7 Type system and diagnostics

The current compiler has a small scalar type inference layer. It does not implement Python's dynamic semantics, general overload resolution, C++ templates or complete pointer ownership. Unsupported syntax should be rejected with a GeodePy diagnostic. C++ compiler errors indicate that generated code does not match the selected SDK or C++ toolchain.
