# Native server API

GeodePy server support is compiled into the consuming mod as native C++.
It does not require the separate `km7dev.server_api` dependency.

## Current native API

Use the `geodepy.servers` namespace:

| Call | Return | Behaviour |
| --- | --- | --- |
| `servers.register(name, url, save_dir)` | `int` | Registers a persistent server and returns its ID; returns -1 for invalid input. |
| `servers.update(id, name, url, save_dir)` | `bool` | Updates an existing record. An empty save directory keeps the current one. |
| `servers.remove(id)` | `bool` | Removes a non-active record. It never deletes its save files. |
| `servers.switch_to(id)` | `bool` | Persists the selected server. Pass -1 to return to RobTop. |
| `servers.count()` | `int` | Number of registered custom servers. |
| `servers.id_at(index)` | `int` | ID at a zero-based index, or -1 when out of range. |
| `servers.current_id()` | `int` | Selected server ID, or -1 for RobTop. |
| `servers.name(id)` | `str` | Server name, or an empty string if absent. |
| `servers.url(id)` | `str` | Server URL, or an empty string if absent. |
| `servers.save_dir(id)` | `str` | Save-directory key, or an empty string if absent. |
| `servers.audio_fix()` | `bool` | Whether Newgrounds downloads bypass the GDPS `/music/` mirror. |
| `servers.set_audio_fix(enabled)` | `void` | Enables or disables the direct Newgrounds audio fix.

Example:

```python
import geodepy

geodepy.name = "Server Switcher"
geodepy.id = "example.server-switcher"

@geodepy.on_click
def add_server():
    server_id = geodepy.servers.register(
        "Example GDPS",
        "https://example.com/",
        "example"
    )
    if server_id >= 0:
        geodepy.servers.switch_to(server_id)
        geodepy.notify("Server selected. Restart to apply save routing.", icon="success")
    else:
        geodepy.alert("Invalid server", "Check the server name and HTTP(S) URL.")

@geodepy.on_menu
def menu():
    geodepy.button("Add GDPS", on_click=add_server)

@geodepy.on_load
def on_load():
    geodepy.log("Registered GDPS servers are available in the home-menu switcher.")
```

A minimal working switcher project is included at `examples/gdps-switcher`. It compiles the native menu button and manager UI without registering a placeholder server.

## Runtime behaviour

The native runtime currently provides:

- Persistent server records stored in the shared Cocos user-default store, so separate GeodePy mods see the same registry and active server.
- HTTP(S) URL validation and conservative save-directory validation.
- Outgoing `CCHttpClient` URL rewriting for the known RobTop
  `www.boomlings.com/database/` endpoint prefixes.
- Per-server `GManager` save-file path isolation.
- Per-server music/SFX download folder isolation.
- Newgrounds audio downloads are routed through the active GDPS `/music/` mirror by default, with a direct-download toggle in the manager popup and `servers.audio_fix()` / `servers.set_audio_fix()` API.
- Selection persistence shared across GeodePy mods; the selected server is applied to save managers on the next game startup.
- Idempotent save-path prefixing so multiple GeodePy mods using the API do not nest the same server directory.
- A native home-menu button and server manager popup with add, edit, select and remove actions. Removing a record keeps its save files.

The routing hook does not read executable memory or reuse the 2.2081 offsets
from the old Server API. It matches known request URL prefixes instead.
It currently does not expose the old API's trust levels, server metadata
(MOTD/icon), change events, server reordering, or the original theme options. It also has not yet been validated against
live login, search, account, download and save flows on Geometry Dash 2.2091.

## Safety and compatibility

- Never point a server URL at a third-party host unless it is a GDPS you trust.
- The server URL should be the GDPS root URL, normally ending in `/`. The runtime
  maps the official `/database/` request prefix onto that root.
- Save directory keys accept only letters, digits, underscores and hyphens.
- Removing a server record does not remove its files. Editing a server's save-directory key moves its existing folder only when the destination does not already exist.
- The old Server API implementation uses hard-coded executable offsets for
  Geometry Dash 2.2081. Those offsets are deliberately not reused here.
- Treat this as an in-progress native API until the 2.2091 runtime tests pass.
