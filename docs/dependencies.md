# 6. Dependencies and API discovery

## 6.1 Declare dependencies

~~~python
import geodepy

deps = geodepy.Deps(
    geodepy.dependency.load("geode.node-ids"),
    geodepy.dependency.load("jouca.badgesapi", ">=v1.0.0"),
)
~~~

Any valid Geode mod ID can be declared. dependency.load is lazy and performs no network request during module import. The compiler writes the declaration into the standard mod.json dependency map.

## 6.2 Resolution pipeline

geodepy resolve PROJECT performs these steps:

1. Query the Geode Index for the exact mod ID.
2. Retain the Geode website listing URL.
3. Read an explicit public source/repository link when available.
4. Check out the repository into .geodepy/dependencies/.
5. Read public API header declarations from Index metadata or the source mod manifest.
6. Match header patterns against actual source files.
7. Parse matching headers with Clang when available and cache declaration metadata.

## 6.3 Source checkout is not dependency installation

A source repository is used for API discovery; it is not copied into the generated mod. The official Geode CLI resolves and installs the dependency package and provides its native include/link paths.

If source is private, missing or unavailable, the dependency declaration remains valid but API inspection is reported as unavailable. GeodePy does not invent source URLs.

## 6.4 Public API versus implementation

Only public headers advertised by the dependency or declared in its manifest should be treated as supported integration surfaces. Private source files are not stable public APIs. GeodePy must not generate calls into private implementation merely because a public repository happens to contain it.

## 6.5 Clang scanner

~~~powershell
geodepy scan-header path\to\PublicAPI.hpp --arg=-Ipath\to\GeodeSDK\loader\include --json .geodepy\api.json
~~~

Clang records declarations and signatures when the header can be parsed with correct include paths and compiler definitions. A header alone is often insufficient because Geode SDK declarations include other headers and build configuration.

## 6.6 Cache

Dependency metadata, source checkouts and API symbol data are stored below .geodepy/dependencies/<mod-id>. Remove the relevant cache directory to force source discovery again. Do not edit cache files by hand.

## 6.7 Current boundary

The resolver discovers APIs and concrete headers, but it does not yet make every C++ function callable as a Python function. A general automatic binding generator must map C++ types, overloads, pointers, references, templates and ownership. Until then, use an existing high-level helper, typed hook or small C++ escape block.


## 6.8 Index the local SDK

The CLI also supports a whole-SDK Clang pass:

~~~powershell
geodepy scan-sdk C:\GeodeSDK --clang --max-headers 0 --output .geodepy\sdk-index.json
~~~

The output records discovered signatures and failed headers. This is a searchable discovery index; it is not yet a complete wrapper generator.
