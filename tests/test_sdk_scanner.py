from geodepy.sdk import SDKScanner


def test_scanner_indexes_declarations(tmp_path):
    include = tmp_path / "loader" / "include"
    include.mkdir(parents=True)
    (include / "Example.hpp").write_text(
        "class ExampleNode {};\nenum class ExampleMode { A, B };\n",
        encoding="utf-8",
    )

    result = SDKScanner(tmp_path).scan()

    assert result.headers_scanned == 1
    assert {symbol.name for symbol in result.symbols} == {"ExampleNode", "ExampleMode"}

 
def test_sdk_coverage_normalizes_names_and_matches_compiler_wrappers(tmp_path):
    from pathlib import Path
    from geodepy.sdk.coverage import _snake_case, _supported_method_names

    assert _snake_case("setPositionX") == "set_position_x"
    supported = _supported_method_names(
        Path(__file__).parents[1] / "geodepy" / "transpiler.py"
    )
    assert "set_position" in supported
    assert "set_placeholder" in supported


def test_sdk_coverage_report_writes_json_and_markdown(tmp_path):
    from geodepy.sdk.coverage import SDKCoverageReport, CoverageMethod
    report = SDKCoverageReport(
        sdk_path="C:/GeodeSDK",
        headers_considered=2,
        headers_parsed=2,
        headers_failed=[],
        methods_total=2,
        methods_matched=1,
        methods_missing=1,
        methods=[
            CoverageMethod("geode::Widget::setPosition", "void (float)", "Widget.hpp", 12, "matched"),
            CoverageMethod("geode::Widget::setUnknown", "void ()", "Widget.hpp", 18, "missing"),
        ],
    )
    json_path = report.to_json(tmp_path / "coverage.json")
    markdown_path = report.to_markdown(tmp_path / "coverage.md")
    assert '"methods_missing": 1' in json_path.read_text(encoding="utf-8")
    assert "setUnknown" in markdown_path.read_text(encoding="utf-8")
