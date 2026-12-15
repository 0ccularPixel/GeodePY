import geodepy

geodepy.name = "Gameplay Basics"
geodepy.id = "example.gameplay-basics"
geodepy.desc = "Demonstrates native update callbacks and basic gameplay helpers."
geodepy.version = "v1.0.0"
geodepy.developer = "GeodePy Examples"

@geodepy.on_load
def on_load():
    geodepy.log("Gameplay Basics loaded")
    geodepy.log(f"Window: {geodepy.window_width()} x {geodepy.window_height()}")
    geodepy.set_saved("times-loaded", geodepy.get_saved("times-loaded", 0) + 1)

@geodepy.on_update
def update(dt):
    if dt > 0.1:
        geodepy.warn(f"Frame took {dt} seconds")
