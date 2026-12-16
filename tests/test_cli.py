from pathlib import Path

from geodepy import cli


def test_sdk_subcommand_forwards_to_official_geode_cli(monkeypatch):
    calls = []
    monkeypatch.setattr(cli, "_run_geode",
        lambda args, project: calls.append((args, project)) or 0)
    assert cli.main(["sdk", "install-binaries"]) == 0
    assert calls == [(["sdk", "install-binaries"], Path.cwd())]


def test_profile_and_config_commands_are_forwarded(monkeypatch):
    calls = []
    monkeypatch.setattr(cli, "_run_geode",
        lambda args, project: calls.append(args) or 0)
    assert cli.main(["profile", "list"]) == 0
    assert cli.main(["config", "setup"]) == 0
    assert calls == [["profile", "list"], ["config", "setup"]]


def test_generic_geode_command_passes_arbitrary_cli_arguments(monkeypatch):
    calls = []
    monkeypatch.setattr(cli, "_run_geode",
        lambda args, project: calls.append(args) or 0)
    assert cli.main(["geode", "index", "mods", "create"]) == 0
    assert calls == [["index", "mods", "create"]]


def test_scan_header_can_export_full_json_metadata(tmp_path, monkeypatch):
    from geodepy.sdk.clang import ClangDeclaration
    import json

    declaration = ClangDeclaration(
        name="resetLevel", kind="CXXMethodDecl",
        qualified_name="PlayLayer::resetLevel", header="PlayLayer.hpp",
        signature="void ()", return_type="void", access="public",
    )
    monkeypatch.setattr(cli, "ClangASTScanner",
        lambda **kwargs: type("Scanner", (), {"scan_header": lambda self, header: [declaration]})())
    output = tmp_path / "api" / "symbols.json"
    assert cli.main(["scan-header", "PlayLayer.hpp", "--json", str(output)]) == 0
    data = json.loads(output.read_text(encoding="utf-8"))
    assert data[0]["qualified_name"] == "PlayLayer::resetLevel"
    assert data[0]["return_type"] == "void"


def test_scan_sdk_clang_mode_indexes_public_headers(tmp_path, monkeypatch):
    import json
    from geodepy.sdk.clang import ClangDeclaration

    sdk = tmp_path / "sdk"
    include = sdk / "loader" / "include" / "Geode"
    include.mkdir(parents=True)
    (include / "Example.hpp").write_text("// fixture", encoding="utf-8")
    output = tmp_path / "index.json"

    class FakeScanner:
        def __init__(self, extra_args=None):
            self.extra_args = extra_args or []
            self.clang = "fake-clang"

        def scan_header(self, header):
            return [ClangDeclaration(
                name="example", kind="FunctionDecl",
                qualified_name="geode::example", header=str(header),
                signature="void ()", return_type="void",
            )]

    monkeypatch.setattr(cli, "ClangASTScanner", FakeScanner)
    assert cli.main(["scan-sdk", str(sdk), "--clang", "--output", str(output)]) == 0
    data = json.loads(output.read_text(encoding="utf-8"))
    assert data["headers_considered"] == 1
    assert data["declarations"][0]["qualified_name"] == "geode::example"


def test_scan_sdk_clang_rejects_negative_header_limit(tmp_path):
    assert cli.main(["scan-sdk", str(tmp_path), "--clang", "--max-headers", "-1"]) == 1

def test_built_geode_package_is_copied_to_project_root(tmp_path):
    from geodepy.cli import _copy_built_geode

    artifact_dir = tmp_path / "build" / "SomeMod"
    artifact_dir.mkdir(parents=True)
    artifact = artifact_dir / "test.mod.geode"
    artifact.write_bytes(b"package")

    copied = _copy_built_geode(tmp_path)

    assert copied == tmp_path / "test.mod.geode"
    assert copied.read_bytes() == b"package"
