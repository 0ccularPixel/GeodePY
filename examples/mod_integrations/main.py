import geodepy

geodepy.name = "Optional Mod Integration Example"
geodepy.id = "example.optional-integration"
geodepy.desc = "Demonstrates optional dependencies and loaded-mod checks."
geodepy.version = "v1.0.0"
geodepy.developer = "GeodePy Examples"

# Optional dependencies are declared in mod.json but do not prevent loading
# when the dependency is unavailable.
deps = geodepy.Deps(optional=["geode.node-ids", "geode.custom-keybinds"])


@geodepy.on_menu
def menu():
    geodepy.label("Integration example", position=(0, 70), id="integration-status")
    geodepy.button("Check optional mod", position=(0, 0), on_click=check_mod)


@geodepy.on_click
def check_mod():
    node_ids_loaded = geodepy.is_mod_loaded("geode.node-ids")
    keybinds_loaded = geodepy.is_mod_loaded("geode.custom-keybinds")
    if node_ids_loaded and keybinds_loaded:
        geodepy.set_text("integration-status", "NodeIDs + Custom Keybinds loaded")
    elif node_ids_loaded:
        geodepy.set_text("integration-status", "NodeIDs loaded")
    elif keybinds_loaded:
        geodepy.set_text("integration-status", "Custom Keybinds loaded")
    else:
        geodepy.set_text("integration-status", "No optional integrations loaded")
    geodepy.alert("Integration", f"NodeIDs: {node_ids_loaded}; Custom Keybinds: {keybinds_loaded}")


@geodepy.on_load
def on_load():
    geodepy.log("Optional integration example loaded")
