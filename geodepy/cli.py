"""Command-line interface for GeodePy."""
from __future__ import annotations
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path
from geodepy.builtins import BUILTIN_APIS, COMMON_DEPENDENCIES
from geodepy.compiler import compile_project, resolve_project_dependencies
from geodepy.dependencies.resolver import DependencyResolver
from geodepy.diagnostics import GeodePyError
from geodepy.index import GeodeIndexError, GeodeWebsiteClient, IndexClient
from geodepy.project import init_project, TEMPLATES
from geodepy.sdk import SDKScanner, ClangASTScanner, scan_sdk_coverage
from geodepy.node_ids import node_ids


def _doctor() -> int:
    print("GeodePy environment")
    print(f"Python: {sys.version.split()[0]}")
    sdk = Path(os.environ.get("GEODE_SDK", "C:/GeodeSDK"))
    print(f"GEODE_SDK: {sdk} ({'found' if sdk.is_dir() else 'not found'})")
    for executable in ("geode", "cmake", "ninja", "clang++", "clang", "git"):
        print(f"{executable:8} {'found' if shutil.which(executable) else 'not found'}")
    return 0


def _progress(label: str, state: str = "running", detail: str = "") -> None:
    """Render a staged build progress bar and a readable step status."""
    _enable_ansi()
    symbols = {"running": ("…", _UI.BLUE), "done": ("✓", _UI.GREEN),
               "failed": ("✖", "\x1b[38;5;196m")}
    symbol, color = symbols.get(state, ("•", _UI.MUTED))
    stage = {"Resolve project dependencies": 1, "Compile Python → C++": 2,
             "Native Geode build": 3}.get(label, 0)
    percent = (25, 60, 100)[stage - 1] if stage else 0
    if state == "failed":
        percent = max(0, percent - 5)
    filled = round(percent / 5)
    bar = f"{_UI.BLUE}{'━' * filled}{_UI.MUTED}{'─' * (20 - filled)}{_UI.RESET}"
    suffix = f"  {_UI.MUTED}{detail}{_UI.RESET}" if detail else ""
    print(f"  {bar} {percent:3d}%  {color}{symbol} {_UI.WHITE}{label}{_UI.RESET}{suffix}",
          flush=True)


def _run_geode(args: list[str], project: Path) -> int:
    executable = shutil.which("geode")
    if not executable:
        print("Geode CLI was not found on PATH.", file=sys.stderr)
        return 1
    env = os.environ.copy()
    if not env.get("GEODE_SDK") and Path("C:/GeodeSDK").is_dir():
        env["GEODE_SDK"] = str(Path("C:/GeodeSDK").resolve())
    _progress("Native Geode build", detail=" ".join(args))
    output_lines: list[str] = []
    try:
        process = subprocess.Popen([executable, *args], cwd=project, env=env, text=True,
                                   stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                   bufsize=1)
        assert process.stdout is not None
        for line in process.stdout:
            output_lines.append(line)
            print(f"    {line}", end="", flush=True)
        returncode = process.wait()
    except OSError as error:
        _progress("Native Geode build", "failed", str(error))
        return 1
    if returncode:
        _progress("Native Geode build", "failed", f"exit code {returncode}")
        output = "".join(output_lines)
        map_path = project / ".geodepy-map.json"
        try:
            source_map = json.loads(map_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            source_map = []
        reported = set()
        for match in re.finditer(r"main\.cpp:(\d+)(?::\d+)?", output):
            cpp_line = int(match.group(1))
            for entry in source_map:
                if entry.get("cpp_line") == cpp_line and cpp_line not in reported:
                    print(f"    GeodePy source: {entry['python_file']}:{entry['python_line']}", file=sys.stderr)
                    reported.add(cpp_line)
        return returncode
    _progress("Native Geode build", "done")
    return 0



def _copy_built_geode(project: Path) -> Path | None:
    """Copy the newest Geode package from the native build tree to the project root."""
    build_dir = project / "build"
    if not build_dir.is_dir():
        return None
    artifacts = [path for path in build_dir.rglob("*.geode") if path.is_file()]
    if not artifacts:
        return None
    artifact = max(artifacts, key=lambda path: path.stat().st_mtime_ns)
    destination = project / artifact.name
    if artifact.resolve() != destination.resolve():
        shutil.copy2(artifact, destination)
    return destination


def _enable_ansi() -> None:
    """Enable ANSI escape sequences and UTF-8 output in modern Windows terminals."""
    if os.name != "nt":
        return
    # PowerShell and CI runners may still expose a legacy cp1252 stream even
    # when the terminal supports Unicode. Progress output uses Unicode glyphs.
    try:
        if hasattr(sys.stdout, "reconfigure"):
            sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except (OSError, ValueError):
        pass
    try:
        import ctypes
        kernel32 = ctypes.windll.kernel32
        handle = kernel32.GetStdHandle(-11)
        mode = ctypes.c_uint()
        if kernel32.GetConsoleMode(handle, ctypes.byref(mode)):
            kernel32.SetConsoleMode(handle, mode.value | 0x0004)
    except (AttributeError, OSError):
        pass


class _UI:
    RESET = "\x1b[0m"
    BOLD = "\x1b[1m"
    BLUE = "\x1b[38;5;39m"
    CYAN = "\x1b[38;5;51m"
    GREEN = "\x1b[38;5;82m"
    WHITE = "\x1b[97m"
    MUTED = "\x1b[38;5;245m"
    SELECTED = "\x1b[48;5;24m\x1b[97m\x1b[1m"

    @classmethod
    def line(cls, label: str, value: str = "") -> None:
        print(f"  {cls.CYAN}{label:<13}{cls.RESET}{value}")

    @classmethod
    def prompt(cls, label: str, default: str) -> str:
        answer = input(f"  {cls.BLUE}› {cls.WHITE}{label}{cls.RESET} {cls.MUTED}[{default}]{cls.RESET}\n  {cls.CYAN}» {cls.RESET}").strip()
        return answer or default


_TEMPLATE_INFO = {
    "empty": ("Minimal starting point", "A clean Python entrypoint and native Geode project skeleton."),
    "structured": ("Organised mod foundation", "Metadata, lifecycle handlers and a tidy starting layout."),
    "button": ("Interactive example", "A quote button on the main menu and pause menu."),
    "qol": ("Quality-of-life toolkit", "Settings, saved data, toggles, alerts and UI state updates."),
    "integration": ("Optional mod integration", "Optional dependencies and safe loaded-mod detection."),
    "gameplay": ("Gameplay hook starter", "Frame updates, timing diagnostics and a typed gameplay hook."),
    "imgui": ("ImGui overlay", "An immediate-mode overlay powered by gd-imgui-cocos."),
    "incremental": ("Incremental build", "Reuse existing CMake/Ninja outputs for a fast rebuild."),
    "clean": ("Clean rebuild", "Delete the native build folder and configure everything again."),
    "compile": ("Compile Python only", "Generate C++ and update the Geode manifest without native linking."),
    "launch": ("Build and launch", "Build the mod, then launch Geometry Dash with the Geode CLI."),
    "offline": ("Build without API discovery", "Skip GeodePy's dependency source/API inspection; Geode CLI still resolves actual dependencies."),
    "cancel": ("Cancel", "Return to the terminal without starting a build."),
}


def _choose_option(title: str, options: list[tuple[str, str]]) -> str:
    """Render a blue, arrow-key-driven terminal template picker."""
    if not options:
        raise ValueError("No templates are available.")
    if not sys.stdin.isatty() or os.name != "nt":
        print(title)
        for index, (key, label) in enumerate(options, 1):
            print(f"  {index}. {label} ({key})")
        while True:
            answer = input("Choose a number: ").strip()
            if answer.isdigit() and 1 <= int(answer) <= len(options):
                return options[int(answer) - 1][0]
            print("Invalid choice.")

    import msvcrt
    _enable_ansi()
    selected = 0
    descriptions = {key: _TEMPLATE_INFO.get(key, ("", "")) for key, _ in options}
    while True:
        print("\x1b[2J\x1b[H", end="")
        print(f"{_UI.BLUE}{_UI.BOLD}  ╔══════════════════════════════════════════════════════════════╗")
        print("  ║   ◈  G E O D E P Y              " + ("BUILD CONTROL CENTER" if "BUILD" in title.upper() else "PROJECT WIZARD") + "   ║")
        print(f"  ╚══════════════════════════════════════════════════════════════╝{_UI.RESET}")
        print()
        print(f"  {_UI.WHITE}{_UI.BOLD}{title}{_UI.RESET}")
        prompt = ("Choose a native build action and compiler backend." if "BUILD" in title.upper()
                   else "Choose a starting point for your next Geometry Dash mod.")
        print(f"  {_UI.MUTED}{prompt}{_UI.RESET}")
        print()
        for index, (key, label) in enumerate(options):
            subtitle, description = descriptions[key]
            number = f"{index + 1:02}"
            if index == selected:
                print(f"  {_UI.SELECTED}  ❯  {number}  {label:<43}  {_UI.RESET}")
                print(f"  {_UI.BLUE}       {subtitle}{_UI.RESET}")
                print(f"  {_UI.WHITE}       {description}{_UI.RESET}")
            else:
                print(f"  {_UI.MUTED}     {number}  {label}{_UI.RESET}")
        print()
        print(f"  {_UI.MUTED}  ↑ / ↓  Navigate       Enter  Select       Esc  Cancel{_UI.RESET}")
        print(f"  {_UI.BLUE}  {'━' * 62}{_UI.RESET}")
        keypress = msvcrt.getwch()
        if keypress in {"\x00", "\xe0"}:
            keypress = msvcrt.getwch()
            if keypress == "H":
                selected = (selected - 1) % len(options)
            elif keypress == "P":
                selected = (selected + 1) % len(options)
        elif keypress in {"\r", "\n"}:
            print(f"\n  {_UI.GREEN}✓ Selected: {options[selected][1]}{_UI.RESET}\n")
            return options[selected][0]
        elif keypress == "\x1b":
            raise KeyboardInterrupt


def _new_project_wizard() -> int:
    _enable_ansi()
    print(f"{_UI.BLUE}{_UI.BOLD}")
    print("   ╔══════════════════════════════════════════════════════════════╗")
    print("   ║   ◈  G E O D E P Y                         NEW PROJECT     ║")
    print("   ╚══════════════════════════════════════════════════════════════╝")
    print(f"{_UI.RESET}")
    print(f"  {_UI.MUTED}Let's set up your next native Geode mod.{_UI.RESET}\n")
    template = _choose_option("SELECT A TEMPLATE", list(TEMPLATES.items()))
    print(f"  {_UI.BLUE}{_UI.BOLD}PROJECT CONFIGURATION{_UI.RESET}")
    print(f"  {_UI.MUTED}Press Enter to use each suggested default.{_UI.RESET}\n")
    default_path = str(Path(__file__).resolve().parent.parent / "Mods" / "MyGeodePyMod")
    path = _UI.prompt("Project folder", default_path)
    name = _UI.prompt("Mod name", "My GeodePy Mod")
    default_id = re.sub(r"[^A-Za-z0-9_.-]+", "-", name.lower()).strip("-.") or "username.my-mod"
    mod_id = _UI.prompt("Mod ID", default_id)
    developer = _UI.prompt("Developer", "Developer")
    description = _UI.prompt("Description", "A Geometry Dash Geode mod.")
    version = _UI.prompt("Mod version", "v1.0.0")
    geode_version = _UI.prompt("Geode version", "6.1.0")
    gd_version = _UI.prompt("GD version", "2.2091")
    print()
    try:
        project = init_project(path, mod_id=mod_id, name=name, developer=developer,
            description=description, version=version, geode_version=geode_version,
            gd_version=gd_version, template=template)
    except (OSError, ValueError, FileExistsError) as error:
        print(f"  {_UI.BLUE}✖{_UI.RESET} {_UI.WHITE}GeodePy new:{_UI.RESET} {error}", file=sys.stderr)
        return 1
    print(f"  {_UI.GREEN}{_UI.BOLD}✓ PROJECT CREATED{_UI.RESET}")
    _UI.line("Template", TEMPLATES[template])
    _UI.line("Location", str(project))
    print(f"\n  {_UI.BLUE}{_UI.BOLD}NEXT STEP{_UI.RESET}")
    print(f"  {_UI.WHITE}cd \"{project}\"{_UI.RESET}")
    print(f"  {_UI.CYAN}geodepy build .{_UI.RESET}\n")
    return 0



def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="geodepy",
        description="Python-first tooling for native Geode mod development.")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("doctor", help="Inspect the local development toolchain.")

    init_parser = commands.add_parser("init", help="Create a new native Geode project with a Python entrypoint.")
    init_parser.add_argument("path", type=Path)
    init_parser.add_argument("--id", required=True, dest="mod_id")
    init_parser.add_argument("--name", required=True)
    init_parser.add_argument("--developer", required=True)
    init_parser.add_argument("--description", default="A Geometry Dash Geode mod.")
    init_parser.add_argument("--version", default="v1.0.0")
    init_parser.add_argument("--geode-version", default="6.1.0")
    init_parser.add_argument("--gd-version", default="2.2091")
    init_parser.add_argument("--template", choices=tuple(TEMPLATES), default="structured")
    commands.add_parser("new", help="Open the interactive starter-project creator.")

    compile_parser = commands.add_parser("compile", help="Translate Python source into generated C++.")
    compile_parser.add_argument("project", type=Path)
    compile_parser.add_argument("--file", default="main.py")
    compile_parser.add_argument("--resolve-dependencies", action="store_true",
        help="Look up dependencies and inspect their linked source repositories before compiling.")
    resolve_parser = commands.add_parser("resolve", help="Resolve dependencies and inspect their public API source.")
    resolve_parser.add_argument("project", type=Path)
    resolve_parser.add_argument("--file", default="main.py")
    build_parser = commands.add_parser("build", help="Compile Python source, then run geode build.")
    build_parser.add_argument("project", type=Path)
    build_parser.add_argument("--file", default="main.py")
    build_parser.add_argument("--ninja", action="store_true", help="Prefer Ninja for the native build.")
    build_parser.add_argument("--no-ninja", action="store_true", help="Use the Geode CLI's default native build backend.")
    build_parser.add_argument("--clean", action="store_true", help="Remove the native build directory before configuring.")
    build_parser.add_argument("--no-dependency-discovery", action="store_true",
        help="Skip GeodePy's Index/source/API inspection; Geode CLI still resolves declared dependencies.")
    build_parser.add_argument("--launch", action="store_true", help="Launch Geometry Dash after a successful build.")
    build_parser.add_argument("--menu", action="store_true", help="Open the interactive build control center.")
    test_parser = commands.add_parser("test", help="Build the mod and launch Geometry Dash.")
    test_parser.add_argument("project", type=Path)
    test_parser.add_argument("--file", default="main.py")
    test_parser.add_argument("--ninja", action="store_true")
    run_parser = commands.add_parser("run", help="Launch Geometry Dash using the Geode CLI.")
    run_parser.add_argument("project", type=Path)

    coverage_parser = commands.add_parser("sdk-coverage", help="Compare Geode SDK methods against GeodePy compiler wrappers.")
    coverage_parser.add_argument("sdk", nargs="?", type=Path,
        default=Path(os.environ.get("GEODE_SDK", "C:/GeodeSDK")))
    coverage_parser.add_argument("--max-headers", type=int, default=0,
        help="Maximum public headers to parse; 0 scans every eligible header.")
    coverage_parser.add_argument("--json", dest="json_output", type=Path,
        default=Path(".geodepy/sdk-coverage.json"))
    coverage_parser.add_argument("--markdown", dest="markdown_output", type=Path,
        default=Path(".geodepy/sdk-coverage.md"))
    coverage_parser.add_argument("--clang", default=None, help="Optional clang++ executable path.")
    coverage_parser.add_argument("--arg", action="append", default=[],
        help="Extra Clang argument; repeat as needed.")

    scan_parser = commands.add_parser("scan-sdk", help="Index declarations in a local Geode SDK checkout.")
    scan_parser.add_argument("sdk", nargs="?", type=Path,
        default=Path(os.environ.get("GEODE_SDK", "C:/GeodeSDK")))
    scan_parser.add_argument("--output", type=Path, default=Path(".geodepy/sdk-index.json"))
    scan_parser.add_argument("--clang", action="store_true", help="Use Clang AST parsing instead of the lightweight regex index.")
    scan_parser.add_argument("--max-headers", type=int, default=250, help="Maximum headers to parse with Clang; use 0 for all.")
    scan_parser.add_argument("--arg", action="append", default=[], help="Extra Clang argument; repeat as needed.")
    header_parser = commands.add_parser("scan-header", help="Parse one C++ header with Clang's AST.")
    header_parser.add_argument("header", type=Path)
    header_parser.add_argument("--arg", action="append", default=[], help="Extra Clang argument; repeat as needed.")
    header_parser.add_argument("--json", dest="json_output", type=Path, help="Write full declaration metadata to JSON.")
    commands.add_parser("apis", help="List GeodePy's built-in API catalog.")
    commands.add_parser("deps", help="List built-in Geode mod dependencies.")
    node_parser = commands.add_parser("node-ids", help="List or search built-in Geometry Dash node IDs.")
    node_parser.add_argument("layer", nargs="?")
    node_parser.add_argument("--search", default=None, help="Search node IDs and layer names.")
    index_parser = commands.add_parser("index-mod", help="Look up a mod by its exact Geode Index ID.")
    index_parser.add_argument("mod_id")
    for passthrough in ("sdk", "profile", "config"):
        passthrough_parser = commands.add_parser(
            passthrough, help=f"Run the official Geode CLI {passthrough} commands.")
        passthrough_parser.add_argument("geode_args", nargs=argparse.REMAINDER)
    geode_parser = commands.add_parser("geode", help="Pass any command directly to the official Geode CLI.")
    geode_parser.add_argument("geode_args", nargs=argparse.REMAINDER)
    args = parser.parse_args(argv)

    if args.command in {"sdk", "profile", "config", "geode"}:
        return _run_geode([args.command, *args.geode_args] if args.command != "geode"
                          else args.geode_args, Path.cwd())
    if args.command == "doctor":
        return _doctor()
    if args.command == "new":
        return _new_project_wizard()
    if args.command == "build" and args.menu:
        choice = _choose_option("BUILD CONTROL CENTER", [
            ("incremental", "Incremental build"),
            ("clean", "Clean rebuild"),
            ("compile", "Compile Python only"),
            ("launch", "Build and launch Geometry Dash"),
            ("offline", "Build without dependency API discovery"),
            ("cancel", "Cancel"),
        ])
        if choice == "cancel":
            print("  Build cancelled.")
            return 0
        args.clean = choice == "clean"
        args.launch = choice == "launch"
        args.no_dependency_discovery = choice == "offline"
        if choice == "compile":
            args.command = "compile"
        backend = _choose_option("NATIVE BUILD BACKEND", [
            ("auto", "Automatic (prefer Ninja when installed)"),
            ("ninja", "Force Ninja"),
            ("default", "Geode CLI default backend"),
        ])
        if backend == "ninja" and not shutil.which("ninja"):
            print(f"  {_UI.GREEN}Ninja was selected but could not be found on PATH.{_UI.RESET}", file=sys.stderr)
            print("  Install Ninja or choose Automatic / Geode CLI default.")
            return 1
        args.ninja = backend == "ninja"
        args.no_ninja = backend == "default"
    if args.command == "init":
        try:
            project = init_project(args.path, mod_id=args.mod_id, name=args.name,
                developer=args.developer, description=args.description, version=args.version,
                geode_version=args.geode_version, gd_version=args.gd_version, template=args.template)
        except (OSError, ValueError, FileExistsError) as error:
            print(f"GeodePy init: {error}", file=sys.stderr)
            return 1
        print(f"Created GeodePy project: {project}")
        print("Next: geodepy build " + str(project))
        return 0
    if args.command == "apis":
        for name, info in sorted(BUILTIN_APIS.items()):
            print(f"{name:28} {info['kind']:20} {info.get('cpp', info.get('mod_id', ''))}")
        return 0
    if args.command == "deps":
        for alias, info in sorted(COMMON_DEPENDENCIES.items()):
            if alias == info["id"]:
                continue
            print(f"{alias:24} -> {info['id']} ({info['version']})")
        return 0
    if args.command == "node-ids":
        if args.search:
            matches = node_ids.find(args.search)
            for layer_name, node_id in matches:
                print(f"{layer_name:24} {node_id}")
            print(f"{len(matches)} matching IDs.")
        elif args.layer:
            try:
                layer = node_ids[args.layer]
            except AttributeError as error:
                print(f"Unknown node-ID layer: {error}", file=sys.stderr)
                return 1
            for node_id in layer.all():
                print(node_id)
            print(f"{len(layer.all())} IDs in {layer.name}.")
        else:
            for layer_name in node_ids.layers():
                print(f"{layer_name:24} {len(node_ids[layer_name].all())} IDs")
            print(f"{len(node_ids.layers())} layers in the built-in catalog.")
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
        source_url = DependencyResolver._source_url(mod) or GeodeWebsiteClient().get_source_url(mod.id)
        if source_url: print(f"Source: {source_url}")
        if mod.api_headers:
            print("Public API headers:")
            for header in mod.api_headers: print(f"  {header}")
        return 0
    if args.command == "sdk-coverage":
        try:
            report = scan_sdk_coverage(args.sdk, max_headers=args.max_headers,
                                       clang=args.clang, extra_args=args.arg)
            json_path = report.to_json(args.json_output)
            markdown_path = report.to_markdown(args.markdown_output)
            print(f"Geode SDK headers parsed: {report.headers_parsed}/{report.headers_considered}")
            print(f"Public C++ methods indexed: {report.methods_total}")
            print(f"Method names matched to GeodePy wrappers: {report.methods_matched}")
            print(f"Method names still missing: {report.methods_missing}")
            if report.headers_failed:
                print(f"Clang could not parse {len(report.headers_failed)} headers; see the reports.")
            print(f"JSON report: {json_path}")
            print(f"Markdown report: {markdown_path}")
        except (OSError, ValueError, RuntimeError) as error:
            print(f"GeodePy SDK coverage failed: {error}", file=sys.stderr)
            return 1
        return 0
    if args.command == "scan-sdk":
        try:
            if not args.clang:
                result = SDKScanner(args.sdk).scan()
                output = result.to_json(args.output)
                print(f"Scanned {result.headers_scanned} headers; indexed {len(result.symbols)} declarations.")
                print("Regex scan is for discovery only; use --clang for semantic parsing.")
            else:
                if args.max_headers < 0:
                    raise ValueError("--max-headers must be zero or a positive integer.")
                roots = [args.sdk / "loader" / "include",
                         args.sdk / "bindings" / "bindings",
                         args.sdk / "include"]
                headers = sorted({header for root in roots if root.is_dir()
                                  for header in root.rglob("*")
                                  if header.suffix.lower() in {".h", ".hpp", ".hh", ".hxx"}})
                if not headers:
                    raise FileNotFoundError(f"No public headers found under {args.sdk}")
                if args.max_headers > 0:
                    headers = headers[:args.max_headers]
                include_args = [f"-I{root}" for root in roots if root.is_dir()]
                scanner = ClangASTScanner(extra_args=[*include_args, *args.arg])
                if not scanner.clang:
                    raise FileNotFoundError("Clang was not found on PATH; install LLVM/Clang or pass a valid clang executable.")
                declarations = []
                failures = []
                for header in headers:
                    try:
                        declarations.extend(scanner.scan_header(header))
                    except (OSError, RuntimeError) as error:
                        failures.append({"header": str(header), "error": str(error)})
                unique = {}
                for item in declarations:
                    key = (item.kind, item.qualified_name, item.signature)
                    unique[key] = item
                output = args.output
                output.parent.mkdir(parents=True, exist_ok=True)
                output.write_text(json.dumps({
                    "sdk_path": str(args.sdk.resolve()),
                    "headers_considered": len(headers),
                    "headers_failed": len(failures),
                    "declarations": [
                        {"name": item.name, "kind": item.kind,
                         "qualified_name": item.qualified_name, "header": item.header,
                         "signature": item.signature, "return_type": item.return_type,
                         "parameters": list(item.parameters),
                         "parameter_names": list(item.parameter_names),
                         "access": item.access, "is_static": item.is_static,
                         "is_virtual": item.is_virtual, "is_const": item.is_const,
                         "line": item.line}
                        for item in sorted(unique.values(), key=lambda value: value.qualified_name)
                    ],
                    "failures": failures,
                }, indent=2), encoding="utf-8")
                print(f"Clang parsed {len(headers) - len(failures)}/{len(headers)} headers; indexed {len(unique)} declarations.")
                if failures:
                    print(f"{len(failures)} headers could not be parsed; details are in the JSON report.")
            print(f"Index written to: {output}")
        except (OSError, ValueError) as error:
            print(f"GeodePy SDK scan failed: {error}", file=sys.stderr)
            return 1
        return 0
    if args.command == "scan-header":
        try:
            declarations = ClangASTScanner(extra_args=args.arg).scan_header(args.header)
        except (OSError, RuntimeError) as error:
            print(f"Clang scan failed: {error}", file=sys.stderr)
            return 1
        if args.json_output:
            args.json_output.parent.mkdir(parents=True, exist_ok=True)
            args.json_output.write_text(json.dumps([
                {"name": item.name, "kind": item.kind, "qualified_name": item.qualified_name,
                 "header": item.header, "signature": item.signature,
                 "return_type": item.return_type, "parameters": list(item.parameters),
                 "parameter_names": list(item.parameter_names), "access": item.access,
                 "is_static": item.is_static, "is_virtual": item.is_virtual,
                 "is_const": item.is_const, "line": item.line}
                for item in declarations
            ], indent=2), encoding="utf-8")
            print(f"Declaration metadata written to: {args.json_output}")
        else:
            for item in declarations:
                signature = item.signature or ""
                print(f"{item.kind:20} {item.qualified_name} {signature}")
        print(f"Found {len(declarations)} declarations.")
        return 0
    if args.command == "run":
        return _run_geode(["run"], args.project.resolve())

    project = args.project.resolve()
    if args.command == "resolve":
        try:
            results = resolve_project_dependencies(project, args.file)
        except (GeodePyError, OSError) as error:
            print(f"GeodePy resolve: {error}", file=sys.stderr)
            return 1
        for item in results:
            print(f"{item.id} ({item.version or 'version unavailable'})")
            print(f"  Geode page: {item.website_url}")
            if item.source_url:
                print(f"  Source: {item.source_url}")
            if item.api_headers:
                print("  Advertised API headers: " + ", ".join(item.api_headers))
            if item.discovered_headers:
                print("  Found headers: " + ", ".join(item.discovered_headers))
            if item.api_symbols:
                print(f"  Clang declarations: {len(item.api_symbols)} (cached in api-symbols.json)")
            if item.warning:
                print("  Warning: " + item.warning)
        if not results:
            print("No dependencies were declared.")
        return 0
    resolved = None
    import time
    started = time.perf_counter()
    if getattr(args, "clean", False):
        build_dir = project / "build"
        if build_dir.is_dir():
            print(f"  {_UI.BLUE}Cleaning native build directory: {build_dir}{_UI.RESET}")
            shutil.rmtree(build_dir)
    needs_dependencies = (
        (args.command in {"build", "test"} and not getattr(args, "no_dependency_discovery", False))
        or getattr(args, "resolve_dependencies", False)
    )
    if needs_dependencies:
        dependency_started = time.perf_counter()
        _progress("Resolve project dependencies")
        try:
            resolved = resolve_project_dependencies(project, args.file)
            for item in resolved:
                if item.warning:
                    print(f"    Dependency {item.id}: {item.warning}", file=sys.stderr)
            _progress("Resolve project dependencies", "done",
                      f"{len(resolved)} dependencies · {time.perf_counter() - dependency_started:.2f}s")
        except (GeodePyError, OSError) as error:
            _progress("Resolve project dependencies", "failed", str(error))
            print(f"GeodePy dependency discovery: {error}", file=sys.stderr)
            return 1
    compile_started = time.perf_counter()
    _progress("Compile Python → C++", detail=args.file)
    try:
        output = compile_project(project, args.file, resolved_dependencies=resolved)
    except (GeodePyError, OSError) as error:
        _progress("Compile Python → C++", "failed", str(error))
        print(f"GeodePy: {error}", file=sys.stderr)
        return 1
    _progress("Compile Python → C++", "done", f"{time.perf_counter() - compile_started:.2f}s")
    print(f"    Generated: {output}")
    if args.command == "compile":
        print(f"\n  {_UI.GREEN}✓ Compile completed in {time.perf_counter() - started:.2f}s{_UI.RESET}")
        return 0
    command = ["build"]
    # Ninja is substantially faster than Makefiles for incremental native builds.
    # Prefer it automatically when installed; --ninja remains an explicit opt-in
    # for environments where the executable is not discoverable on PATH.
    if not getattr(args, "no_ninja", False) and (args.ninja or shutil.which("ninja")):
        command.append("--ninja")
    result = _run_geode(command, project)
    if result:
        return result
    if args.command == "build":
        package = _copy_built_geode(project)
        if package:
            print(f"    Package copied to project: {package}")
        else:
            print("    Warning: native build succeeded, but no .geode package was found under build/.")
        print(f"\n  {_UI.GREEN}✓ Build completed in {time.perf_counter() - started:.2f}s{_UI.RESET}")
        if getattr(args, "launch", False):
            return _run_geode(["run"], project)
        return 0
    return _run_geode(["run"], project)


if __name__ == "__main__":
    raise SystemExit(main())
