import geodepy

geodepy.name = "GeodePy GDPS Switcher"
geodepy.id = "geodepy.gdps-switcher"
geodepy.desc = "Native Geometry Dash private server switcher."
geodepy.version = "1.0.0"
geodepy.gd = {"win": "2.2091"}

@geodepy.on_load
def on_load():
    geodepy.log(f"Native server registry ready: {geodepy.servers.count()} servers")
