import geodepy

geodepy.name = "Index Switcher Example"
geodepy.id = "example.index-switcher"
geodepy.desc = "Switch Geode's mod API between registered indexes."
geodepy.version = "v1.0.0"
geodepy.developer = "GeodePy Examples"


INDEXES = [
    ("official", "https://api.geode-sdk.org"),
    ("open-geode", "https://open-geode.ir"),
]


@geodepy.on_load
def on_load():
    # Register every source before the proxy starts intercepting requests.
    for index_id, api_origin in INDEXES:
        geodepy.register_index(index_id, api_origin)

    active = geodepy.get_active_index()
    if not active:
        geodepy.set_active_index("official")
    geodepy.log(f"Active Geode index: {geodepy.get_active_index()}")


@geodepy.on_imgui
def draw_index_switcher():
    geodepy.imgui_text("GEODE INDEX")
    active = geodepy.get_active_index()

    for index_id, api_origin in INDEXES:
        is_active = active == index_id
        label = ("In Use  " if is_active else "Use     ") + index_id
        if geodepy.imgui_selectable(label, is_active):
            if not is_active:
                if geodepy.set_active_index(index_id):
                    geodepy.notify(f"Switched to {index_id}", "success")
                else:
                    geodepy.notify("Could not switch index", "warning")

    geodepy.imgui_text_disabled("Index changes apply to intercepted Geode API requests.")
