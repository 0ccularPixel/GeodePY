"""Command-line interface for GeodePy."""
from __future__ import annotations
import argparse
import os
import shutil
import subprocess
import sys
from pathlib import Path
from geodepy.builtins import BUILTIN_APIS, COMMON_DEPENDENCIES
from geodepy.compiler import compile_project
from geodepy.diagnostics import GeodePyError
from geodepy.index import GeodeIndexError, IndexClient
from geodepy.sdk import SDKScanner, ClangASTScanner


def _doctor() -> int:
    print("GeodePy environment")
    print(f"Python: {sys.version.split()[0]}")
    print(f"GEODE_SDK: {os.environ.get('GEODE_SDK', 'not set')}")
    for executable in ("geode", "cmake", "ninja", "clang++", "clang", "git"):
        print(f"{executable:8} {'found' if shutil.which(executable) else 'not found'}")
    return 0


def _run_geode(args: list[str], project: Path) -> int:
    executable = shutil.which("geode")
    if not executable:
        print("Geode CLI was not found on PATH.", file=sys.stderr)
        return 1
    return subprocess.run([executable, *args], cwd=project, check=False).returncode


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="geodepy",
        description="Python-first tooling for native Geode mod development.")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("doctor", help="Inspect the local development toolchain.")
    compile_parser = commands.add_parser("compile", help="Translate Python source into generated C++.")
    compile_parser.add_argument("project", type=Path)
    compile_parser.add_argument("--file", default="main.py")
    build_parser = commands.add_parser("build", help="Compile Python source, then run geode build.")
    build_parser.add_argument("project", type=Path)
    build_parser.add_argument("--file", default="main.py")
    build_parser.add_argument("--ninja", action="store_true")
    run_parser = commands.add_parser("run", help="Launch Geometry Dash using the Geode CLI.")
    run_parser.add_argument("project", type=Path)
    scan_parser = commands.add_parser("scan-sdk", help="Index declarations in a local Geode SDK checkout.")
    scan_parser.add_argument("sdk", nargs="?", type=Path,
        default=Path(os.environ.get("GEODE_SDK", "C:/GeodeSDK")))
    scan_parser.add_argument("--output", type=Path, default=Path(".geodepy/sdk-index.json"))
    header_parser = commands.add_parser("scan-header", help="Parse one C++ header with Clang's AST.")
    header_parser.add_argument("header", type=Path)
    header_parser.add_argument("--arg", action="append", default=[], help="Extra Clang argument; repeat as needed.")
    commands.add_parser("apis", help="List GeodePy's built-in API catalog.")
    commands.add_parser("deps", help="List built-in Geode mod dependencies.")
    index_parser = commands.add_parser("index-mod", help="Look up a mod by its exact Geode Index ID.")
    index_parser.add_argument("mod_id")
    args = parser.parse_args(argv)

    if args.command == "doctor":
        return _doctor()
    if args.command == "apis":
        for name, info in sorted(BUILTIN_APIS.items()):
            print(f"{name:28} {info['kind']:10} {info.get('cpp', '')}")
        return 0
    if args.command == "deps":
        for alias, info in sorted(COMMON_DEPENDENCIES.items()):
            if alias == info["id"]:
                continue
            print(f"{alias:24} -> {info['id']} ({info['version']})")
        return 0
    if args.command == "index-mod":
        try:
            mod = IndexClient().get_mod(args.mod_id)
        except (GeodeIndexError, ValueError) as error:
            print(f"Geode Index: {error}", file=sys.stderr)
            return 1
        print(f"{mod.name} ({mod.id})")
        if mod.version: print(f"Version: {mod.version}")
        if mod.developer: print(f"Developer: {mod.developer}")
        if mod.description: print(mod.description)
        return 0
    if args.command == "scan-sdk":
        try:
            result = SDKScanner(args.sdk).scan()
            output = result.to_json(args.output)
        except (OSError, ValueError) as error:
            print(f"GeodePy SDK scan failed: {error}", file=sys.stderr)
            return 1
        print(f"Scanned {result.headers_scanned} headers; indexed {len(result.symbols)} declarations.")
        print(f"Index written to: {output}")
        print("Regex scan is for discovery only; use scan-header for Clang parsing.")
        return 0
    if args.command == "scan-header":
        try:
            declarations = ClangASTScanner(extra_args=args.arg).scan_header(args.header)
        except (OSError, RuntimeError) as error:
            print(f"Clang scan failed: {error}", file=sys.stderr)
            return 1
        for item in declarations:
            print(f"{item.kind:18} {item.qualified_name}")
        print(f"Found {len(declarations)} declarations.")
        return 0
    if args.command == "run":
        return _run_geode(["run"], args.project.resolve())
    try:
        output = compile_project(args.project, args.file)
    except (GeodePyError, OSError) as error:
        print(f"GeodePy: {error}", file=sys.stderr)
        return 1
    print(f"Generated: {output}")
    if args.command == "compile":
        return 0
    command = ["build"]
    if args.ninja:
        command.append("--ninja")
    return _run_geode(command, args.project.resolve())


if __name__ == "__main__":
    raise SystemExit(main())
