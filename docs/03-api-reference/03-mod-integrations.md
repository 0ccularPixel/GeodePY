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