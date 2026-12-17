import geodepy

geodepy.name = "Index Switcher Example"
geodepy.id = "example.index-switcher"
geodepy.desc = "Switch Geode's mod API between registered indexes."
geodepy.version = "v1.0.0"
geodepy.developer = "GeodePy Examples"


@geodepy.on_load
def on_load():
    # Register each API origin before enabling the request interceptor.
    geodepy.register_index("official", "https://api.geode-sdk.org")
    geodepy.register_index("open-geode", "https://open-geode.ir")

    # The active index is restored from GeodePy's saved mod data.
    if not geodepy.get_active_index():
        geodepy.set_active_index("official")


@geodepy.on_imgui
def draw_index_switcher():
    active = geodepy.get_active_index()
    geodepy.imgui_text("GEODE INDEX")

    if active == "official":
        geodepy.imgui_text_disabled("IN USE  •  Official Geode Index")
    elif geodepy.imgui_selectable("Use  •  Official Geode Index", False):
        if geodepy.set_active_index("official"):
            geodepy.notify("Switched to Official Geode Index", "success")

    if active == "open-geode":
        geodepy.imgui_text_disabled("IN USE  •  Open Geode Index")
    elif geodepy.imgui_selectable("Use  •  Open Geode Index", False):
        if geodepy.set_active_index("open-geode"):
            geodepy.notify("Switched to Open Geode Index", "success")

    geodepy.imgui_text_disabled("Applies to Geode API requests intercepted after switching.")
