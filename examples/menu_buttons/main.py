import geodepy

geodepy.name = "GeodePy Button Example"
geodepy.id = "geodepy.menu-buttons"
geodepy.version = "v1.0.0"
geodepy.developer = "GeodePy"
geodepy.desc = "A small example showing native menu buttons and callbacks."

@geodepy.on_menu
def menu():
    geodepy.label("GeodePy", position=(0, 100), id="geodepy-title")
    geodepy.button(
        "Show Popup",
        on_click=show_popup,
        position=(0, 0),
        id="geodepy-popup-button",
    )
    geodepy.toggle(
        "Enable feature",
        on_click=toggle_feature,
        position=(0, -55),
        id="feature-toggle",
        default=True,
    )

@geodepy.on_click
def show_popup():
    geodepy.alert(
        "GeodePy",
        "This popup was opened by a native C++ button callback.",
        "Great!",
    )

@geodepy.on_click
def toggle_feature():
    if geodepy.is_toggled("feature-toggle"):
        geodepy.set_text("geodepy-title", "Feature enabled")
    else:
        geodepy.set_text("geodepy-title", "Feature disabled")

@geodepy.on_load
def on_load():
    geodepy.log("GeodePy Button Example loaded.")
