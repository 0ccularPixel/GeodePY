# 4.2 Node handles

Inside a supported hooked callback, geodepy.node("node-id") creates a native CCNode handle. Supported methods include position, scale, visibility, rotation, opacity, tint, anchor, content size, z-order, text updates, removal and action control.

~~~python
@geodepy.on_click
def move_status():
    status = geodepy.node("status")
    status.set_position(20, 40)
    status.set_scale(1.2)
    status.set_visible(True)
    status.move_to(0.25, 100, 40)
~~~

Node IDs should be checked against the target game version and actual scene hierarchy. A valid ID in the catalog may still be absent from a particular runtime scene or modified by another mod.