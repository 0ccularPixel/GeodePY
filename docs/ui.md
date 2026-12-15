# 4. Native UI

## 4.1 UI model

The first UI backend creates controls in a native MenuLayer modification. UI declarations are placed inside the single on_menu function. The compiler creates native Cocos2d nodes and menu items.

Coordinates are Cocos2d points relative to the layer's coordinate space, not desktop pixels.

## 4.2 Buttons

~~~python
@geodepy.on_menu
def menu():
    geodepy.button("Open settings", on_click=open_settings,
                   position=(0, 0), id="open-settings", scale=1.0)

@geodepy.on_click
def open_settings():
    geodepy.alert("Settings", "Button callback executed.")
~~~

The callback must be a top-level function decorated with on_click. Inline lambdas are not supported. Buttons use ButtonSprite and CCMenuItemSpriteExtra.

## 4.3 Toggles

~~~python
@geodepy.on_menu
def menu():
    geodepy.toggle("Enable feature", on_click=toggle_feature,
                   position=(0, -40), id="feature-toggle", default=False)

@geodepy.on_click
def toggle_feature():
    enabled = geodepy.is_toggled("feature-toggle")
    geodepy.set_saved("feature-enabled", enabled)
~~~

Toggles use Geometry Dash checkbox sprites and CCMenuItemToggler. The text label is rendered beside the toggle.

## 4.4 Labels

~~~python
geodepy.label("Current status", position=(0, 80), id="status", scale=0.8)
~~~

Labels use CCLabelBMFont with bigFont.fnt. set_text changes the string.

## 4.5 Image buttons

~~~python
geodepy.image_button("icons/action.png", on_click=run_action,
                     position=(100, 0), id="action-icon", scale=0.75)
~~~

An image button wraps a project sprite in a native CCMenuItemSpriteExtra and invokes an on_click callback. The image is loaded from resources/.

## 4.6 Sprites and resources

~~~python
geodepy.sprite("icons/status.png", position=(100, 50), id="status-icon", scale=0.5)
~~~

Paths are relative to resources/. PNG, JPG and JPEG are supported. Absolute paths, parent traversal and files outside resources are rejected. The asset must exist when compiling the project.

## 4.7 State manipulation

set_visible, set_scale, set_text, set_position, set_rotation, set_opacity, set_color, set_enabled, set_toggled and is_toggled target declared IDs. They are not yet a general arbitrary Cocos2d node API.

## 4.8 Current UI limitations

The current declarative UI backend does not yet expose arbitrary nested layouts, touch listeners, text fields, scroll views, table views, custom drawing, general animations or complete event propagation. Those require additional native wrappers and lifecycle/ownership rules.

## 4.9 Extended Cocos2d node operations

The following ID-based calls are also available:

~~~python
geodepy.set_anchor("status", 0.5, 0.5)
geodepy.set_scale_xy("status", 1.2, 0.8)
geodepy.set_content_size("status", 120, 30)
geodepy.set_z_order("status", 4)
geodepy.set_cascade_opacity("status", True)
geodepy.remove_node("status")
~~~

These calls target nodes in the current menu layer. remove_node detaches the node from its parent and cleans up its actions. Do not call it repeatedly after a node has already been removed.

## 4.10 Pythonic node handles

Inside a click callback or a typed layer hook, geodepy.node(id) returns a native CCNode pointer handle. You can then use simple Python method calls:

~~~python
@geodepy.on_click
def move_status():
    status = geodepy.node("status")
    status.set_position(10, 20)
    status.set_scale(1.25)
    status.set_visible(False)
    status.set_text("Hidden")
~~~

Currently supported methods are set_position, set_scale, set_scale_xy, set_rotation, set_visible, set_anchor, set_content_size, set_z_order, set_opacity, set_color, set_enabled, set_text and remove. Calls are lowered to Cocos2d methods with a null check around the handle.

Node handles are scoped to the currently hooked layer. They cannot be used in the global on_load callback, because that callback has no layer instance. Type-specific methods such as set_text and set_opacity require a compatible runtime node type; choose the handle target accordingly.

Node handles also expose read-only getters: is_visible(), is_toggled(), position_x(), position_y(), scale() and rotation(). These are expressions and can be assigned to local variables or used in if conditions. is_toggled() is intended for CCMenuItemToggler nodes.

## 4.11 Cocos2d actions

Node handles can start common Cocos2d actions:

~~~python
node.move_to(0.5, 100, 200)
node.move_by(0.5, 10, 20)
node.scale_to(0.3, 1.5)
node.scale_by(0.3, 0.5)
node.rotate_to(0.3, 45)
node.rotate_by(0.3, 15)
node.fade_to(0.5, 180)
node.tint_to(0.5, 255, 128, 64)
node.blink(1.0, 3)
node.jump_to(0.8, 100, 200, 50, 2)
node.jump_by(0.8, 10, 20, 25, 1)
node.fade_in(0.2)
node.fade_out(0.2)
node.stop_actions()
~~~

Durations are seconds. Movement and jump coordinates are in Cocos2d points. Opacity and RGB tint channels are in the 0–255 range. These methods lower to Cocos2d action objects and CCNode::runAction; stop_actions calls stopAllActions. Actions run on the game thread and are owned by the target node.
