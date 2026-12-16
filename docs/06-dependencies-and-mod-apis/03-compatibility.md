# 6.3 Compatibility and optional dependencies

Optional dependencies allow a mod to run without an integration package. Use is_mod_loaded before calling optional functionality, then check the concrete UI node, event or capability that your code needs.

For compatibility across game versions, use versioned NodeIDs and SDK bindings. A class or method name is not enough to establish a callable signature; verify its exact declaration in the target SDK.

Keep dependency versions explicit when relying on APIs that may change. Document fallback behavior when an optional integration is absent.

## Curated ecosystem entries

The built-in dependency catalog includes:

- **geode.node-ids** — standard node IDs for common Geode layers.
- **geode.texture-loader** — texture pack discovery/application integration.
- **hjfod.gmd-api** — public API for Geometry Dash .GMD files.
- **geode.custom-keybinds** — cross-platform custom keybind settings and input integration.

Use the real Geode mod ID in dependency declarations. The catalog is convenience metadata, not a guarantee that a dependency's latest release supports every target game version. Check its Geode Index listing and public source before relying on an API.

---

| [Prev Page](02-api-discovery.md) | 6.3 - Compatibility | [Next Page](../07-build-and-tooling/index.md) |
|:---|:---:|---:|
