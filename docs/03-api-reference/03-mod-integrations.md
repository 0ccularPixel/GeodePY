# 3.3 Optional mod integrations

Declare optional dependencies when an integration should not prevent your mod from loading:

~~~python
deps = geodepy.Deps(optional=["geode.node-ids"])

@geodepy.on_click
def check_dependency():
    if geodepy.is_mod_loaded("geode.node-ids"):
        geodepy.log("NodeIDs is loaded")
~~~

is_mod_loaded performs a runtime Geode Loader check for one literal mod ID. It does not guarantee a particular button, node ID, event or API is present. Check the actual feature before using it, because another mod can be installed but still not have created the expected UI element.

Use dependency.load for version constraints and required dependencies. Geode CLI remains responsible for installing and linking dependency packages.

## Installed versus loaded

~~~python
if geodepy.is_mod_installed("geode.custom-keybinds"):
    geodepy.log("Custom Keybinds is installed")

if geodepy.is_mod_loaded("geode.custom-keybinds"):
    geodepy.log("Custom Keybinds is currently loaded")
~~~

is_mod_installed lowers to Loader::isModInstalled; is_mod_loaded lowers to Loader::isModLoaded. A mod can be installed but disabled or unable to load. Check the loaded state before accessing its runtime API.

---

| [Prev Page](02-state-and-settings.md) | 3.3 - Mod Integrations | [Next Page](../api-reference.md) |
|:---|:---:|---:|

 
## Generic outgoing request interception

GeodePy exposes request interception as a general-purpose event hook rather than a Geode Index-specific API:

- Decorate one function with @geodepy.on_web_request.
- The handler must accept one URL string and declare -> str.
- Return the original URL to leave it unchanged, or return a modified URL to rewrite the outgoing request.
- Use geodepy.get_saved(key, default) and geodepy.set_saved(key, value) for persistent user preferences.

This can implement API routing, mirrors, compatibility shims, or other URL transformations. The callback runs for Geode web requests, so keep it fast and avoid performing network requests from inside it. Only one request-interception handler is currently supported per mod.
