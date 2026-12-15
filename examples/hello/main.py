from geodepy import Mod, log

mod = Mod(
    id="example.hello-python",
    name="Hello Python",
    version="1.0.0",
)


@mod.on_load
def on_load():
    log("Hello from a native Geode mod!")
