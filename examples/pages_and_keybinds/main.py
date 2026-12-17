import geodepy

geodepy.name = "Pages and Keybinds"
geodepy.id = "example.pages-and-keybinds"
geodepy.desc = "Demonstrates native keybind settings and lazy Cocos2d pages."
geodepy.settings = [
    {
        "id": "open-tools",
        "type": "keybind",
        "name": "Open tools page",
        "default": "Ctrl+Shift+P",
        "category": "universal",
    }
]


@geodepy.on_menu
def main_menu():
    geodepy.button("Open tools", on_click=open_tools, position=(0, 0))


@geodepy.page("tools")
def tools_page():
    geodepy.label("Tools page", position=(0, 70), id="tools-title")
    geodepy.label("This layer is created only when opened.", position=(0, 35))
    geodepy.button("Show message", on_click=show_message, position=(0, -15))
    geodepy.button("Close page", on_click=close_tools, position=(0, -70))


@geodepy.on_click
def open_tools():
    geodepy.open_page("tools")


@geodepy.on_click
def close_tools():
    geodepy.close_page("tools")


@geodepy.on_click
def show_message():
    geodepy.alert("Lazy page", "The page's native CCLayer was created on demand.")


@geodepy.on_keybind("open-tools", trigger="press", allow_repeat=False)
def keybind_open_tools(down, repeat, timestamp):
    if down:
        geodepy.open_page("tools")


@geodepy.on_load
def on_load():
    geodepy.log("Pages and keybinds example loaded")
