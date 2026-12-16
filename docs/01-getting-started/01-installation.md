# 1.1 Installation and prerequisites

Install Python 3.10 or newer, Git, the Geode CLI, CMake, and a supported native C++ toolchain. On Windows, LLVM/Clang and Ninja are recommended. Install the Geode SDK and configure GEODE_SDK to point at it.

Install GeodePy from a local clone:

~~~powershell
git clone https://github.com/OccularPixel-zac/GeodePY
cd GeodePY
py -m pip install -e ".[dev,docs]"
geodepy doctor
~~~

The doctor command reports whether Python, Geode CLI, CMake, Ninja, Clang and the SDK directory are available.

GeodePy's native build still uses the official Geode CLI. A Python compile succeeding does not prove that the generated C++ builds; both stages must be checked.

---

| [Prev Page](index.md) | 1.1 - Installation | [Next Page](02-project-wizard.md) |
|:---|:---:|---:|
