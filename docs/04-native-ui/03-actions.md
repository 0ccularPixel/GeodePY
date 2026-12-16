# 4.3 Actions and animation

Node handles expose Cocos2d action helpers including move_to, move_by, scale_to, scale_by, rotate_to, rotate_by, fade_to, fade_in, fade_out, tint_to, blink, jump_to, jump_by and stop_actions.

Durations are expressed in seconds. These helpers create native Cocos2d actions; they do not run a Python animation loop.

Actions are attached to the node and may be interrupted by scene changes or explicit stop_actions calls. Avoid starting duplicate long-running actions every frame from on_update.

---

| [Prev Page](02-node-handles.md) | 4.3 - Actions | [Next Page](04-lazy-pages.md) |
|:---|:---:|---:|
