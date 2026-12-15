from geodepy.compiler import compile_source


def _compile(body: str) -> str:
    source = """
import geodepy
geodepy.name = "Transpiler Test"
geodepy.id = "test.transpiler"

@geodepy.on_click
def pressed():
""" + "\n".join("    " + line for line in body.strip("\n").splitlines()) + """

@geodepy.on_menu
def menu():
    geodepy.button("Run", on_click=pressed)

@geodepy.on_load
def on_load():
    geodepy.log("ready")
"""
    return compile_source(source)["cpp"]


def test_local_variables_and_augmented_assignment_are_native():
    cpp = _compile("""
count = 0
count += 2
geodepy.log(f"Count: {count}")
""")
    assert "long long gpy_count{};" in cpp
    assert "gpy_count = 0;" in cpp
    assert "gpy_count += 2;" in cpp
    assert 'log::info(fmt::format("Count: {}", gpy_count));' in cpp


def test_if_else_and_boolean_conditions_are_native():
    cpp = _compile("""
enabled = True
if enabled and 3 > 2:
    geodepy.alert("Enabled", "It is enabled")
else:
    geodepy.alert("Disabled", "It is disabled")
""")
    assert "if ((gpy_enabled && (3 > 2))) {" in cpp
    assert 'FLAlertLayer::create("Enabled", "It is enabled", "OK")->show();' in cpp
    assert "} else {" in cpp
    assert 'FLAlertLayer::create("Disabled", "It is disabled", "OK")->show();' in cpp


def test_for_range_and_while_loops_are_native():
    cpp = _compile("""
total = 0
for index in range(1, 4):
    total += index
while total < 10:
    total += 1
""")
    assert "long long gpy_index{};" in cpp
    assert "for (gpy_index = 1; gpy_index < 4; gpy_index += 1) {" in cpp
    assert "while ((gpy_total < 10)) {" in cpp


def test_negative_range_step_is_supported():
    cpp = _compile("""
for index in range(3, 0, -1):
    geodepy.log(f"Index {index}")
""")
    assert "for (gpy_index = 3; gpy_index > 0; gpy_index -= 1) {" in cpp


def test_return_break_and_continue_are_native():
    cpp = _compile("""
for index in range(5):
    if index == 2:
        continue
    if index == 4:
        break
return
""")
    assert "continue;" in cpp
    assert "break;" in cpp
    assert "return;" in cpp


def test_unsupported_python_expression_has_source_diagnostic():
    source = """
import geodepy
geodepy.name = "Bad"
geodepy.id = "test.bad"
@geodepy.on_load
def on_load():
    value = [1, 2, 3]
"""
    try:
        compile_source(source, "unsupported.py")
    except Exception as error:
        assert "unsupported.py" in str(error)
        assert "Expression List" in str(error)
    else:
        raise AssertionError("Expected unsupported-expression diagnostic")


def test_multiple_geode_log_levels_are_lowered():
    cpp = _compile("""
geodepy.debug("debug")
geodepy.warn("warning")
geodepy.error("failure")
""")
    assert 'log::debug("debug");' in cpp
    assert 'log::warn("warning");' in cpp
    assert 'log::error("failure");' in cpp
