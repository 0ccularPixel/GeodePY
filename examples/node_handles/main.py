import geodepy

geodepy.name = "Node Handle Example"
geodepy.id = "example.node-handles"
geodepy.desc = "Demonstrates Python-style access to native Cocos2d nodes."
geodepy.version = "v1.0.0"
geodepy.developer = "GeodePy Examples"

@geodepy.on_menu
def menu():
    geodepy.label("Press the button", position=(0, 70), id="message")
    geodepy.button("Toggle message", on_click=toggle_message,
                   position=(0, 0), id="toggle-message")

@geodepy.on_click
def toggle_message():
    message = geodepy.node("message")
    message.set_visible(not message.is_visible())
    message.set_position(0, 70)
    message.set_scale(1.1)

@geodepy.on_load
def on_load():
    geodepy.log("Node Handle Example loaded.")
