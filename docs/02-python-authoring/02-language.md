# 2.2 Supported Python syntax

The native compiler supports a documented subset:

- scalar local variables and assignments;
- numeric and string expressions;
- arithmetic, comparisons and boolean operators;
- f-strings with literal format specifications;
- if/else, while and range-based for loops;
- break, continue and return;
- selected built-ins such as abs, min, max, round, pow, int, float, bool, str and len.

Arbitrary imports, Python classes, async functions, exceptions, general collections, closures and unrestricted runtime semantics are not supported. Unsupported syntax produces a source-located GeodePy diagnostic.

The final mod runs C++, not Python. A Python helper function is not automatically a runtime function; compiled functions must use supported GeodePy decorators.

---

| [Prev Page](01-metadata.md) | 2.2 - Supported Language | [Next Page](03-lifecycle.md) |
|:---|:---:|---:|
