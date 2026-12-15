import geodepy

geodepy.name = "GeodePy Gameplay Hook Example"
geodepy.id = "geodepy.gameplay-hook-example"
geodepy.version = "v1.0.0"
geodepy.developer = "GeodePy"
geodepy.desc = "Demonstrates a native PlayLayer method hook."

@geodepy.hook("PlayLayer", "resetLevel")
def after_level_reset():
    geodepy.log("PlayLayer resetLevel was called.")

@geodepy.hook("PlayLayer", "postUpdate", parameters=["float"])
def monitor_frame_time(dt):
    if dt > 0.05:
        geodepy.debug(f"Long frame: {dt} seconds")

@geodepy.on_load
def on_load():
    geodepy.log("Gameplay hook example loaded.")
