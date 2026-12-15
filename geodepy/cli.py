"""Command-line interface for GeodePy."""

from __future__ import annotations

import argparse
import os
import shutil
import sys
from pathlib import Path

from geodepy.compiler import compile_project
from geodepy.diagnostics import GeodePyError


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

    args = parser.parse_args(argv)
    if args.command == "doctor":
        return _doctor()

    try:
        output = compile_project(args.project, args.file)
    except (GeodePyError, OSError) as error:
        print(f"GeodePy: {error}", file=sys.stderr)
        return 1

    print(f"Generated: {output}")
    print("Note: translation completed; native building is not implemented yet.")
    return 0
