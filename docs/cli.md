# 8. Command-line reference

## 8.1 GeodePy commands

| Command | Purpose |
|---|---|
| geodepy doctor | Inspect Python, Geode CLI, SDK and compiler tools |
| geodepy init PATH --id ID --name NAME --developer NAME | Create a project |
| geodepy compile PROJECT | Generate C++ and update mod.json |
| geodepy compile PROJECT --resolve-dependencies | Inspect dependencies before compiling |
| geodepy resolve PROJECT | Discover dependency metadata, sources and public headers |
| geodepy build PROJECT | Compile Python then run Geode build |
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
