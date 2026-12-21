# Native server API

GeodePy server switching is a native Geode integration, not a dependency on
`km7dev.server_api`. Python authoring calls are lowered to native C++ and do
not execute a Python runtime in Geometry Dash.

## Scope

The API is intended to support GDPS Switcher and other GeodePy mods:

- Register, update, remove and enumerate server records.
- Select the active server and notify listeners when it changes.
- Route Geometry Dash's own outgoing game requests to the selected server.
- Keep Geometry Dash save files and downloaded music isolated per server.
- Persist server metadata in the owning mod's save container.
- Preserve the built-in RobTop server as a selectable entry.

## Authoring surface

The planned public surface is `geodepy.servers`:

| Call | Contract |
| --- | --- |
| `servers.register(name, url, save_dir)` | Create a persistent server record and return its ID. |
| `servers.update(id, name, url, save_dir)` | Update a record without changing its identity. |
| `servers.remove(id)` | Remove a non-active custom server. |
| `servers.get(id)` | Return the record, or an empty result if absent. |
| `servers.get_all()` | Return all custom server records. |
| `servers.get_current()` | Return the active server record. |
| `servers.switch(id)` | Select a server and prepare save routing; restart may be required. |
| `servers.get_base_url()` | Return the game's detected primary official endpoint. |
| `servers.get_secondary_url()` | Return the game's detected secondary official endpoint. |

The record contains `id`, `name`, `url`, and `save_dir`. Runtime-only
metadata such as MOTD and icon URL is fetched separately and must not be
treated as trusted input.

## Compatibility and safety requirements

The old Server API implementation reads hard-coded executable offsets for
Geometry Dash 2.2081. Those offsets must not be reused for 2.2091. Endpoint
discovery must be version-aware and fail closed: if the official endpoints
cannot be identified safely, routing must remain disabled and the user must
see a diagnostic rather than having unrelated requests rewritten.

Network routing must match the actual official GD endpoints, preserve request
paths and query strings, and avoid rewriting requests to arbitrary third-party
hosts. URL validation must reject non-HTTP(S) schemes, credentials, malformed
hosts and empty endpoints.

Save-directory handling must canonicalize paths and ensure every operation
stays beneath Geode's save directory. Switching must suppress writes while
file names are being changed, and must not delete a server's data when a
record is removed unless the user explicitly confirms data deletion.

## Implementation sequence

1. Add the native server record model and persistent registry.
2. Add compiler lowering and type checking for the public API.
3. Implement safe 2.2091 endpoint discovery and outgoing GD request routing.
4. Add save-file and music-folder isolation hooks.
5. Add change events and server metadata fetching.
6. Add compiler tests, native build coverage and a 2.2091 compatibility test.
7. Port GDPS Switcher's UI and remaining behavior on top of this API.

The API is not considered complete until real GD login, level search, account,
download and save flows have been tested against a test GDPS on the target game
version. A UI-only server selector is not a successful implementation.
