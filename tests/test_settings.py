import json

from geodepy.compiler import compile_project, compile_source


def test_settings_and_saved_values_compile_to_geode_mod_api():
    source = '''
import geodepy
geodepy.name = "Settings Test"
geodepy.id = "test.settings"
geodepy.settings = [
    {"id": "enabled", "type": "bool", "default": True},
]
@geodepy.on_click
def update_settings():
    enabled = geodepy.get_setting("enabled", False)
    geodepy.set_setting("enabled", not enabled)
    visits = geodepy.get_saved("visits", 0)
    geodepy.set_saved("visits", visits + 1)
@geodepy.on_menu
def menu():
    geodepy.button("Update", on_click=update_settings)
@geodepy.on_load
def on_load():
    pass
'''
    result = compile_source(source)
    cpp = result["cpp"]
    assert '(Mod::get()->hasSetting("enabled") ? Mod::get()->getSettingValue<bool>("enabled") : false)' in cpp
    assert 'Mod::get()->setSettingValue<bool>("enabled", (!gpy_enabled))' in cpp
    assert 'Mod::get()->getSavedValue<long long>("visits", 0)' in cpp
    assert 'Mod::get()->setSavedValue<long long>("visits", (gpy_visits + 1))' in cpp
    assert result["metadata"]["settings"][0]["id"] == "enabled"


def test_project_compile_writes_settings_to_mod_manifest(tmp_path):
    (tmp_path / "mod.json").write_text(json.dumps({
        "id": "test.settings", "name": "Settings", "version": "v1.0.0",
        "dependencies": {},
    }), encoding="utf-8")
    (tmp_path / "CMakeLists.txt").write_text("project(Settings)", encoding="utf-8")
    (tmp_path / "main.py").write_text('''
import geodepy
geodepy.name = "Settings"
geodepy.id = "test.settings"
geodepy.settings = [{"id": "enabled", "type": "bool", "default": True}]
@geodepy.on_load
def on_load():
    pass
''', encoding="utf-8")
    compile_project(tmp_path)
    manifest = json.loads((tmp_path / "mod.json").read_text(encoding="utf-8"))
    assert manifest["settings"] == [{"id": "enabled", "type": "bool", "default": True}]
