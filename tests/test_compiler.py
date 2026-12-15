from geodepy.compiler import compile_source
from geodepy.diagnostics import GeodePyError

VALID_SOURCE = '''
import geodepy

geodepy.name = "Mod Name"
geodepy.id = "username.mod_name"
geodepy.desc = "Example Desc"
geodepy.version = "1.0.0"
geodepy.gd = {"win": "2.2091", "android": "2.2091"}
deps = geodepy.Deps(loaddep="geode.node_ids", optional="someone.cool-api")

@geodepy.on_load
def on_load():
    geodepy.log("hello")
'''


def test_compile_source_reads_package_metadata_and_dependencies():
    result = compile_source(VALID_SOURCE, "example.py")
    assert result["metadata"]["id"] == "username.mod_name"
    assert result["metadata"]["name"] == "Mod Name"
    assert result["metadata"]["description"] == "Example Desc"
    assert result["metadata"]["gd"] == {"win": "2.2091", "android": "2.2091"}
    assert result["dependencies"] == [
        {"id": "geode.node-ids", "version": ">=v1.25.1", "required": True},
        {"id": "someone.cool-api", "version": "*", "required": False},
    ]
    assert 'log::info("hello");' in result["cpp"]


def test_syntax_error_keeps_python_location():
    try:
        compile_source("def broken(:\n    pass", "broken.py")
    except GeodePyError as error:
        assert error.filename == "broken.py"
        assert error.line == 1
    else:
        raise AssertionError("Expected GeodePyError")


def test_unsupported_statement_is_reported():
    source = VALID_SOURCE.replace('    geodepy.log("hello")', "    print('not supported')")
    try:
        compile_source(source, "unsupported.py")
    except GeodePyError as error:
        assert error.code == "GPY1004"
        assert error.line is not None
    else:
        raise AssertionError("Expected GeodePyError")
