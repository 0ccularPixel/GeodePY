# 4.1 Controls and parent selection

The current declarative controls are button, info_button, image_button, toggle, label and sprite. They lower to Geode/Cocos2d menu items, labels and sprites.

UI elements accept parent, parent_id, position, relative, page_layer_id and page_layer_class:

- center creates a centered CCMenu overlay.
- main-menu creates a separate screen-centered menu overlay.
- bottom-menu attaches to the existing bottom-menu node.
- custom resolves parent_id recursively under the selected page layer.

Use relative=True for normalized coordinates. For a main-menu overlay, (0, 0) is the screen's bottom-left and (1, 1) is the top-right. Custom clickable parents should be CCMenu nodes.

PauseLayer uses customSetup so its right-button-menu is available before insertion. page_layer_id="mainlayer" infers PauseLayer if page_layer_class is omitted.