# GeodePy

**A Python-first framework for building native Geometry Dash Geode mods.**

GeodePy aims to let developers describe mod behaviour in Python while generating conventional C++ projects that are compiled with the official Geode toolchain. Finished mods are native Geode mods; players do not need Python installed.

> **Status: early development.** The current prototype is a small compiler foundation, not a general Python-to-C++ compiler and not yet suitable for publishing mods.

## Design principles

- Generate native C++ and standard Geode project files.
- Treat the installed Geode SDK headers and official tooling as the source of truth.
- Never claim arbitrary Python can be translated automatically into C++.
- Make unsupported language features explicit and report source locations.
- Preserve mappings from generated C++ back to Python source.
- Keep compiler, SDK discovery, dependency resolution, building, and testing as separate subsystems.

## Development

Requires Python 3.10+ for the package foundation. Native mod builds additionally require a working Geode SDK/toolchain and Geode CLI.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -e ".[dev]"
python -m pytest
```

Inspect available tools:

```powershell
python -m geodepy doctor
```

Compile the example DSL source to generated C++ (no native build yet):

```powershell
python -m geodepy compile examples/hello
```

## Current prototype scope

The initial compiler supports a deliberately narrow, explicit DSL: a mod declaration, one load handler, and logging statements. It is intended to prove parsing, code generation, diagnostics, and source mapping. More language features will be added only with tests and verified Geode SDK APIs.

## Roadmap

1. Compiler core, diagnostics, source maps, and tests.
2. Geode SDK discovery and header/API introspection.
3. Python-facing bindings for classes, nodes, enums, hooks, and events.
4. Dependency resolution and generated project metadata.
5. Native build orchestration and structured build diagnostics.
6. Game launch, mod deployment, log capture, and test automation.
7. Broader SDK coverage and advanced native C++ escape hatches.
