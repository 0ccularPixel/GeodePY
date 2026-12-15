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
