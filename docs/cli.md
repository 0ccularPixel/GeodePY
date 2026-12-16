# 8. Command-line reference

## 8.1 GeodePy commands

| Command | Purpose |
|---|---|
| geodepy doctor | Inspect Python, Geode CLI, SDK and compiler tools |
| geodepy new | Open the arrow-key interactive project creator |\n| geodepy init PATH --id ID --name NAME --developer NAME [--template TEMPLATE] | Create a project |
| geodepy compile PROJECT | Generate C++ and update mod.json |
| geodepy compile PROJECT --resolve-dependencies | Inspect dependencies before compiling |
| geodepy resolve PROJECT | Discover dependency metadata, sources and public headers |
| geodepy build PROJECT | Compile Python then run Geode build |\n| geodepy build PROJECT --menu | Open interactive build control center |\n| geodepy build PROJECT --clean | Remove build/ and perform a clean configure/build |\n| geodepy build PROJECT --no-dependency-discovery | Skip GeodePy source/API discovery |\n| geodepy build PROJECT --launch | Launch Geometry Dash after a successful build |\n| geodepy build PROJECT --no-ninja | Use Geode CLI's default backend |
| geodepy test PROJECT | Build and launch the game |
| geodepy run PROJECT | Launch the project |
| geodepy apis | List built-in API catalog |
| geodepy deps | List legacy dependency aliases |
| geodepy node-ids | List NodeIDs layers |
| geodepy node-ids PauseLayer | List one layer's IDs |
| geodepy node-ids --search checkpoint | Search NodeIDs |
| geodepy index-mod author.mod-id | Look up a Geode Index mod |
| geodepy scan-sdk PATH | Regex-index local SDK headers |
| geodepy scan-sdk PATH --clang --max-headers 0 | Clang-parse all public headers |
| geodepy scan-header HEADER --json FILE | Parse a header with Clang |

## 8.2 Geode CLI passthrough

~~~powershell
geodepy sdk install
geodepy sdk update stable
geodepy config setup
geodepy profile list
geodepy geode index mods create
~~~

Use geodepy geode for any command not wrapped directly.

## 8.3 Build options

build and test accept --file to select a Python entrypoint and --ninja to request Ninja where supported. A project must contain mod.json and CMakeLists.txt.

## 8.4 Exit codes

Successful commands return zero. Argument, Python compilation, dependency resolution or native build failures return non-zero. Preserve full terminal output when reporting an error; Python diagnostics and C++ diagnostics refer to different pipeline stages.


## 8.5 Whole-SDK Clang indexing

~~~powershell
geodepy scan-sdk C:\GeodeSDK --clang --max-headers 250 --output .geodepy\sdk-clang-index.json
~~~

The Clang mode walks the recognised public SDK header roots, parses each header with the selected Clang executable and writes declarations plus per-header parse failures to JSON. It adds SDK include directories automatically. Use --arg repeatedly for additional compiler definitions or include paths. Set --max-headers 0 to attempt every discovered header; this can take a long time and some headers may still need target-specific compiler flags.


## 8.6 Interactive starter-project creator

Run:

~~~powershell
geodepy new
~~~

On Windows, use the Up and Down arrow keys to highlight a template and press Enter. The wizard then asks for the project folder, mod name, Geode mod ID, developer, description and version targets. Press Enter at a prompt to accept its displayed default.

Available templates:

- **empty** — minimal Python entrypoint containing only import geodepy, plus the native Geode project files and empty src/ and resources/ directories. Add mod metadata to main.py before compiling.
- **structured** — module metadata plus empty on_load, on_menu and on_click handlers; mod.json, CMakeLists.txt, README, about file, resources/ and src/ are generated alongside main.py.
- **button** — a small random-message button example with five possible alert messages and a load log. It uses GeodePy's current declarative menu UI API; it is positioned in the lower area of the menu layer, not inserted into the game's existing vanilla bottom-bar menu.

The non-interactive init command also accepts --template empty, --template structured or --template button.


## 8.7 Build control center

```powershell
geodepy build . --menu
```

The interactive control center offers incremental build, clean rebuild, Python-to-C++ compile only, build-and-launch, or build without GeodePy dependency source/API discovery. It then lets you select automatic backend selection, forced Ninja, or the Geode CLI default backend.

The default `geodepy build PROJECT` remains non-interactive. Ninja is preferred automatically when available unless `--no-ninja` is passed. `--no-dependency-discovery` skips GeodePy's Index/source/header inspection only; the official Geode CLI still resolves the dependencies declared in `mod.json`.
