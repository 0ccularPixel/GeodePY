# GeodePy

GeodePy lets you create Geometry Dash Geode mods using Python. It converts supported Python code into native C++, then uses the official Geode tools to build the mod. Players do not need Python installed.

> **NOTICE:** GeodePy is experimental, and only a supported subset of Python is currently available.

## Installation

You need Python 3.10 or newer, Git, the Geode CLI, CMake, a C++ compiler, and an installed Geode SDK.

Clone the repository and install GeodePy:

```powershell
git clone https://github.com/OccularPixel-zac/GeodePY
cd GeodePY
py -m pip install -e .
```

Make sure your Geode SDK is configured, then check your setup:

```powershell
geodepy doctor
```

Read the [GeodePy documentation](docs/index.md) to get started. To compare the installed Geode SDK headers against compiler support, run `geodepy sdk-coverage` (requires Clang and your configured SDK); it writes JSON and Markdown reports under `.geodepy/`.
