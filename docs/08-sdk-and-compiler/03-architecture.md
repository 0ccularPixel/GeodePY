# 8.3 Architecture and extension points

Core modules include the AST compiler, function transpiler, project creator, CLI, dependency resolver, Geode Index client, SDK scanners, NodeIDs catalog and built-in API metadata.

New API work should follow a repeatable process: define a DSL declaration, validate AST argument types, lower to native C++, add positive and negative compiler tests, document exact signatures and include an example.

A subsystem should not be described as complete until it has a type/ownership model, compiler validation, native build verification and version compatibility notes.

---

| [Prev Page](02-compiler-pipeline.md) | 8.3 - Architecture | [Next Page](../09-examples-and-roadmap/index.md) |
|:---|:---:|---:|
