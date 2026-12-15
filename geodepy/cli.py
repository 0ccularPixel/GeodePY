"""Command-line interface for GeodePy."""

from __future__ import annotations

import argparse
import json
import os
import shutil
import sys
from pathlib import Path

from geodepy.builtins import BUILTIN_APIS
from geodepy.compiler import compile_project
from geodepy.diagnostics import GeodePyError
from geodepy.sdk import SDKScanner


def _doctor() -> int:
    print("GeodePy environment")
    print(f"GEODE_SDK: {os.environ.get('GEODE_SDK', 'not set')}")
    for executable in ("geode", "cmake", "ninja", "clang", "git"):
        print(f"{executable:8} {'found' if shutil.which(executable) else 'not found'}")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="geodepy",
        description="Python-first tooling for native Geode mod development.",
    )
    commands = parser.add_subparsers(dest="command", required=True)

    commands.add_parser("doctor", help="Inspect the local development toolchain.")

    compile_parser = commands.add_parser(
        "compile", help="Translate a GeodePy Python file into generated C++."
    )
    compile_parser.add_argument("project", type=Path)
    compile_parser.add_argument("--file", default="main.py")

    scan_parser = commands.add_parser(
        "scan-sdk", help="Index declarations in a local Geode SDK checkout."
    )
    scan_parser.add_argument(
        "sdk", nargs="?", type=Path,
        default=Path(os.environ.get("GEODE_SDK", "C:/GeodeSDK")),
    )
    scan_parser.add_argument(
        "--output", type=Path, default=Path(".geodepy/sdk-index.json")
    )

    commands.add_parser("apis", help="List GeodePy's built-in API catalog.")

    args = parser.parse_args(argv)
    if args.command == "doctor":
        return _doctor()

    if args.command == "apis":
        for name, info in sorted(BUILTIN_APIS.items()):
            print(f"{name:28} {info['kind']:10} {info.get('cpp', '')}")
        return 0

    if args.command == "scan-sdk":
        try:
            result = SDKScanner(args.sdk).scan()
            output = result.to_json(args.output)
        except (OSError, ValueError) as error:
            print(f"GeodePy SDK scan failed: {error}", file=sys.stderr)
            return 1
        print(f"Scanned {result.headers_scanned} headers.")
        print(f"Indexed {len(result.symbols)} declarations.")
        print(f"Index written to: {output}")
        print("Note: this is a discovery index, not a complete C++ semantic database.")
        return 0

    try:
        output = compile_project(args.project, args.file)
    except (GeodePyError, OSError) as error:
        print(f"GeodePy: {error}", file=sys.stderr)
        return 1

    print(f"Generated: {output}")
    print("Note: translation completed; native building is not implemented yet.")
    return 0
