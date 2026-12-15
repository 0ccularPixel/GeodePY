# 13. GeodePy library API

GeodePy can be used as a Python package in build tools, editors and developer scripts. This chapter documents the package-level API for tooling authors. It is separate from the Python authoring DSL compiled into mods.

## 13.1 Compile source in memory

~~~python
from geodepy import compile_source

result = compile_source(source_text, filename="main.py")
cpp_source = result["cpp"]
metadata = result["metadata"]
dependencies = result["dependencies"]
ui_declarations = result["ui"]
source_map = result["source_map"]
~~~

compile_source does not write files or invoke the native compiler. It parses and lowers one source string.

## 13.2 Compile a project

~~~python
from geodepy import compile_project

cpp_path = compile_project("path/to/geode-project", python_file="main.py")
~~~

A project must contain mod.json and CMakeLists.txt. The function updates mod.json and writes generated C++ and source-map artifacts. Pass resolved dependency metadata when compiling with discovered public headers.

## 13.3 Initialize a project

~~~python
from geodepy import init_project

project = init_project(
    "MyMod",
    mod_id="author.my_mod",
    name="My Mod",
    developer="Author",
    version="v1.0.0",
    geode_version="6.1.0",
    gd_version="2.2091",
)
~~~

The initializer refuses to overwrite existing project files.

## 13.4 Dependency declarations

~~~python
from geodepy import Deps, DependencySpec, dependency

spec = dependency.load("author.mod-id", ">=v1.0.0")
deps = Deps(spec, DependencySpec("other.mod", "any"))
~~~

DependencySpec fields:
- id: actual Geode mod ID.
- version: Geode version constraint, default any.
- required: whether the dependency is required.
- source: provenance label, default index.

Deps accepts positional declarations. The legacy loaddep and optional keyword arguments remain supported. Duplicate IDs are merged; conflicting version constraints raise ValueError.

dependency.load is lazy and performs no network request. It returns a DependencySpec.

## 13.5 Resolve dependencies

~~~python
from geodepy import DependencyResolver, DependencySpec

resolver = DependencyResolver(".geodepy/dependencies")
resolved = resolver.resolve_all([
    DependencySpec("author.mod-id", ">=v1.0.0"),
])
~~~

A ResolvedDependency records Index metadata, listing URL, source repository, cache/source path, advertised API header patterns, discovered concrete headers and any warning. Source discovery is optional; an unavailable source does not erase the dependency declaration.

## 13.6 Geode Index and website clients

~~~python
from geodepy import IndexClient, GeodeWebsiteClient

mod = IndexClient().get_mod("author.mod-id")
print(mod.name, mod.version, mod.api_headers)

source_url = GeodeWebsiteClient().get_source_url("author.mod-id")
~~~

IndexClient performs exact-ID lookups against the official Geode Index. GeodeWebsiteClient reads the Geode mod listing to find an explicit source/repository link if Index metadata does not provide one.

## 13.7 NodeIDs catalog

~~~python
from geodepy import node_ids

node_ids.PauseLayer.play_button
node_ids.get("PauseLayer", "play-button")
node_ids.find("checkpoint")
node_ids.layers()
node_ids.PauseLayer.all()
node_ids.PauseLayer.cpp_literal("play-button")
~~~

NodeIDs values are versioned data, not live introspection of the running game. Check the catalog's version and source provenance before using an ID in a mod targeting another game/NodeIDs version.

## 13.8 SDK scanners

~~~python
from geodepy import SDKScanner, ClangASTScanner

regex_index = SDKScanner("C:/GeodeSDK").scan()
clang_index = ClangASTScanner(
    extra_args=["-IC:/GeodeSDK/loader/include"]
).scan_header("C:/GeodeSDK/loader/include/Geode/Geode.hpp")
~~~

SDKScanner is a lightweight declaration inventory. ClangASTScanner parses a header with Clang and returns structured declarations. Both are introspection tools; neither automatically makes every C++ API callable from compiled Python source.

## 13.9 Diagnostics

GeodePyError is the compiler/tooling exception. It carries a human-readable message and optional filename, line and diagnostic code. Catch it at CLI/editor integration boundaries and display the source location to the author.
