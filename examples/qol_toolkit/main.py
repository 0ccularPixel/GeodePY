import geodepy

geodepy.name = "Quality-of-Life Toolkit"
geodepy.id = "example.qol-toolkit"
geodepy.desc = "Demonstrates settings, persistent values and native UI state."
geodepy.version = "v1.0.0"
geodepy.developer = "GeodePy Examples"
geodepy.settings = [
    {"id": "feature-enabled", "type": "bool", "name": "Feature enabled", "default": True},
    {"id": "intensity", "type": "float", "name": "Intensity", "default": 1.0},
]


@geodepy.on_menu
def menu():
    geodepy.label("QoL Toolkit", position=(0, 90), id="qol-title")
    geodepy.toggle("Enable feature", on_click=toggle_feature,
                   position=(0, 30), id="qol-toggle", default=True)
    geodepy.button("Show saved stats", on_click=show_stats, position=(0, -35))


@geodepy.on_click
def toggle_feature():
    enabled = geodepy.is_toggled("qol-toggle")
    geodepy.set_setting("feature-enabled", enabled)
    geodepy.set_text("qol-title", "Feature enabled" if enabled else "Feature disabled")


@geodepy.on_click
def show_stats():
    sessions = geodepy.get_saved("sessions", 0)
    intensity = geodepy.get_setting("intensity", 1.0)
    geodepy.alert("Saved stats", f"Sessions: {sessions}; intensity: {intensity}")


@geodepy.on_load
def on_load():
    sessions = geodepy.get_saved("sessions", 0)
    geodepy.set_saved("sessions", sessions + 1)
    geodepy.log(f"QoL Toolkit loaded {sessions + 1} times")
