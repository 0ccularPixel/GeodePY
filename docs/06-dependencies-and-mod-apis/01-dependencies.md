# 6.1 Dependency declarations

Use Deps and dependency.load to declare required or optional Geode mods:

~~~python
deps = geodepy.Deps(
    geodepy.dependency.load("geode.node-ids", ">=v1.25.1"),
    optional=["author.optional-api"],
)
~~~

Declarations are written to mod.json. Dependency resolution inspects Index metadata and advertised source repositories. Geode CLI remains responsible for downloading, linking and packaging the actual dependency.

Do not assume that a mod's internal headers or private symbols are stable API. Depend on public headers intentionally exposed by the dependency author.

---

| [Prev Page](index.md) | 6.1 - Dependencies | [Next Page](02-api-discovery.md) |
|:---|:---:|---:|
