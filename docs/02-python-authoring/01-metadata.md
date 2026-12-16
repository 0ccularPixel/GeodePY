# 2.1 Metadata and project configuration

Module-level assignments map to the standard Geode mod.json manifest. Common fields include name, id, desc, version, developer, developers, geode, gd, repository, links, issues, incompatibilities, tags, settings, resources, early_load and api.

Structured metadata must use literal Python values:

~~~python
geodepy.settings = [
    {"id": "enabled", "type": "bool", "name": "Enabled", "default": True}
]
geodepy.tags = ["utility", "enhancement"]
geodepy.gd = {"win": "2.2091", "android": "2.2091"}
~~~

The compiler validates required identity fields and merges supported metadata into mod.json. Geode's own schema remains authoritative for the final manifest.

---

| [Prev Page](index.md) | 2.1 - Metadata | [Next Page](02-language.md) |
|:---|:---:|---:|
