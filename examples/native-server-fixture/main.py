import geodepy

geodepy.name = "Native Server API Fixture"
geodepy.id = "geodepy.native-server-fixture"
geodepy.desc = "CI fixture that compiles the native GeodePy server API."
geodepy.version = "1.0.0"
geodepy.gd = {"win": "2.2091"}

@geodepy.on_click
def exercise_server_api():
    server_id = geodepy.servers.register(
        "Fixture GDPS",
        "https://example.invalid/database/",
        "fixture"
    )
    if server_id >= 0:
        geodepy.servers.update(
            server_id,
            "Fixture GDPS Updated",
            "https://example.invalid/database/",
            "fixture"
        )
        geodepy.log(geodepy.servers.name(server_id))
        geodepy.log(geodepy.servers.url(server_id))
        geodepy.log(geodepy.servers.save_dir(server_id))
        geodepy.log(geodepy.servers.count())
        geodepy.log(geodepy.servers.id_at(0))
        geodepy.servers.remove(server_id)
    geodepy.servers.switch_to(-1)

@geodepy.on_menu
def menu():
    geodepy.button("Compile Server API Fixture", on_click=exercise_server_api)

@geodepy.on_load
def on_load():
    pass
