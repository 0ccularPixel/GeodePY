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
