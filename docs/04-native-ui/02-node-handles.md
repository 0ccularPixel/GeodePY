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

Read-only getters are also available:

~~~python
x = status.position_x()
y = status.position_y()
width = status.content_width()
height = status.content_height()
angle = status.rotation()
scale = status.scale()
visible = status.is_visible()
depth = status.z_order()
anchor_x = status.anchor_x()
alpha = status.opacity()
~~~

content_width/content_height return the node's size in Cocos2d points. anchor_x/anchor_y return normalized anchor coordinates. opacity is for RGBA nodes. If the node ID is missing, numeric getters return safe fallback values and boolean getters return False.

Node IDs should be checked against the target game version and actual scene hierarchy. A valid ID in the catalog may still be absent from a particular runtime scene or modified by another mod.