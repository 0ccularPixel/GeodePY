from geodepy.compiler import compile_source
from geodepy.diagnostics import GeodePyError


VALID_SOURCE = '''
from geodepy import Mod, log

mod = Mod(id="example.test", name="Test Mod")

@mod.on_load
def on_load():
    log("hello")
'''


def test_compile_source_generates_native_geode_cpp():
    result = compile_source(VALID_SOURCE, "example.py")

    assert result["metadata"]["id"] == "example.test"
    assert '#include <Geode/Geode.hpp>' in result["cpp"]
    assert 'log::info("hello");' in result["cpp"]
    assert result["source_map"] == [
        {
            "cpp_line": 7,
            "python_file": "example.py",
            "python_line": 8,
        }
    ]


def test_syntax_error_keeps_python_location():
    try:
        compile_source("def broken(:\n    pass", "broken.py")
    except GeodePyError as error:
        assert error.filename == "broken.py"
        assert error.line == 1
    else:
        raise AssertionError("Expected GeodePyError")


def test_unsupported_statement_is_reported():
    source = VALID_SOURCE.replace('    log("hello")', "    print('not supported')")
    try:
        compile_source(source, "unsupported.py")
    except GeodePyError as error:
        assert error.code == "GPY1004"
        assert error.line is not None
    else:
        raise AssertionError("Expected GeodePyError")
