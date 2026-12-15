import json
from types import SimpleNamespace

from geodepy.sdk import ClangASTScanner


def test_clang_scanner_records_public_methods_signatures_and_enums(tmp_path, monkeypatch):
    header = tmp_path / "Example.hpp"
    header.write_text("// mocked header", encoding="utf-8")
    ast_tree = {
        "kind": "TranslationUnitDecl",
        "inner": [{
            "kind": "NamespaceDecl",
            "name": "sample",
            "inner": [{
                "kind": "CXXRecordDecl",
                "name": "Widget",
                "tagUsed": "class",
                "completeDefinition": True,
                "inner": [
                    {"kind": "AccessSpecDecl", "access": "public"},
                    {
                        "kind": "CXXMethodDecl",
                        "name": "setText",
                        "type": {"qualType": "void (const char *) const"},
                        "virtual": True,
                        "inner": [{
                            "kind": "ParmVarDecl",
                            "name": "text",
                            "type": {"qualType": "const char *"},
                        }],
                    },
                    {"kind": "FieldDecl", "name": "m_value", "type": {"qualType": "int"}},
                    {"kind": "AccessSpecDecl", "access": "private"},
                    {"kind": "CXXMethodDecl", "name": "internal", "type": {"qualType": "void ()"}},
                ],
            }, {
                "kind": "EnumDecl",
                "name": "Mode",
                "inner": [
                    {"kind": "EnumConstantDecl", "name": "Off"},
                    {"kind": "EnumConstantDecl", "name": "On"},
                ],
            }, {
                "kind": "FunctionDecl",
                "name": "createWidget",
                "type": {"qualType": "Widget *(int)"},
                "inner": [{"kind": "ParmVarDecl", "name": "size", "type": {"qualType": "int"}}],
            }],
        }],
    }
    monkeypatch.setattr(
        "geodepy.sdk.clang.subprocess.run",
        lambda *args, **kwargs: SimpleNamespace(
            returncode=0, stdout=json.dumps(ast_tree), stderr=""
        ),
    )
    declarations = ClangASTScanner(clang="clang++").scan_header(header)
    by_name = {item.qualified_name: item for item in declarations}

    assert "sample::Widget" in by_name
    method = by_name["sample::Widget::setText"]
    assert method.kind == "CXXMethodDecl"
    assert method.signature == "void (const char *) const"
    assert method.parameters == ("const char *",)
    assert method.parameter_names == ("text",)
    assert method.return_type == "void"
    assert method.is_virtual
    assert method.is_const
    assert "sample::Widget::m_value" in by_name
    assert "sample::Widget::internal" not in by_name
    assert "sample::Mode::Off" in by_name
    assert "sample::Mode::On" in by_name
    assert by_name["sample::createWidget"].signature == "Widget *(int)"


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
