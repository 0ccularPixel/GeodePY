import json
from types import SimpleNamespace
from geodepy.sdk import ClangASTScanner


def test_clang_ast_scanner_extracts_namespaced_declarations(tmp_path, monkeypatch):
    header = tmp_path / "Example.hpp"
    header.write_text("namespace example {}", encoding="utf-8")
    ast = {
        "kind": "TranslationUnitDecl",
        "inner": [{
            "kind": "NamespaceDecl", "name": "example",
            "inner": [{"kind": "CXXRecordDecl", "name": "Widget"}],
        }],
    }
    def fake_run(command, capture_output, text, check):
        assert "-ast-dump=json" in command
        return SimpleNamespace(returncode=0, stdout=json.dumps(ast), stderr="")
    monkeypatch.setattr("geodepy.sdk.clang.subprocess.run", fake_run)
    result = ClangASTScanner(clang="clang++").scan_header(header)
    assert result[0].qualified_name == "example::Widget"
    assert result[0].kind == "CXXRecordDecl"


def test_clang_ast_scanner_reports_parser_failure(tmp_path, monkeypatch):
    header = tmp_path / "Broken.hpp"
    header.write_text("not valid C++", encoding="utf-8")
    def fake_run(*args, **kwargs):
        return SimpleNamespace(returncode=1, stdout="", stderr="parse failed")
    monkeypatch.setattr("geodepy.sdk.clang.subprocess.run", fake_run)
    try:
        ClangASTScanner(clang="clang++").scan_header(header)
    except RuntimeError as error:
        assert "parse failed" in str(error)
    else:
        raise AssertionError("Expected Clang parse failure")
