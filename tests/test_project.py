import json
import pytest
from geodepy.project import init_project
from geodepy.compiler import compile_source


def test_init_project_creates_native_geode_project(tmp_path):
    project = init_project(tmp_path / "new-mod", mod_id="example.my-mod",
                           name="My Mod", developer="Example", template="button")
    manifest = json.loads((project / "mod.json").read_text(encoding="utf-8"))
    assert manifest["id"] == "example.my-mod"
    assert manifest["name"] == "My Mod"
    assert manifest["gd"]["win"] == "2.2091"
    assert manifest["geode"] == "6.1.0"
    assert (project / "CMakeLists.txt").is_file()
    assert (project / "main.py").is_file()
    entrypoint = (project / "main.py").read_text(encoding="utf-8")
    assert "@geodepy.on_menu" in entrypoint
    assert "geodepy.info_button(" in entrypoint
    assert "geodepy.alert(" in entrypoint
    compiled = compile_source(entrypoint)
    assert len(compiled["ui"]) == 2
    assert all(element["kind"] == "info_button" for element in compiled["ui"])
    assert 'getChildByIDRecursive("bottom-menu")' in compiled["cpp"]
    assert 'CCLabelBMFont::create("Quote", "bigFont.fnt")' in compiled["cpp"]
    assert "CircleButtonSprite::create" in compiled["cpp"]
    assert 'getChildByIDRecursive("bottom-menu")' in compiled["cpp"]
    assert "gpyButtonMenu->updateLayout()" in compiled["cpp"]
    assert (project / "src").is_dir()
    cmake = (project / "CMakeLists.txt").read_text(encoding="utf-8")
    assert "setup_geode_mod" in cmake
    assert "add_library(${PROJECT_NAME} SHARED ${SOURCES})" in cmake


def test_init_project_refuses_to_overwrite_existing_files(tmp_path):
    project = tmp_path / "existing"
    project.mkdir()
    (project / "main.py").write_text("# keep me", encoding="utf-8")
    with pytest.raises(FileExistsError):
        init_project(project, mod_id="example.mod", name="Example", developer="Dev")
    assert (project / "main.py").read_text(encoding="utf-8") == "# keep me"


def test_init_project_validates_semver(tmp_path):
    with pytest.raises(ValueError):
        init_project(tmp_path / "bad", mod_id="example.mod", name="Example",
                     developer="Dev", version="release")


def test_empty_template_keeps_python_entrypoint_minimal(tmp_path):
    project = init_project(tmp_path / "empty", mod_id="example.empty",
        name="Empty", developer="Dev", template="empty")
    assert (project / "main.py").read_text(encoding="utf-8") == "import geodepy\n"
    assert (project / "src").is_dir()
    assert (project / "resources").is_dir()
    assert (project / "mod.json").is_file()
    assert (project / "CMakeLists.txt").is_file()


def test_structured_template_has_empty_lifecycle_and_click_handlers(tmp_path):
    project = init_project(tmp_path / "structured", mod_id="example.structured",
        name="Structured", developer="Dev", template="structured")
    source = (project / "main.py").read_text(encoding="utf-8")
    assert "geodepy.name = " in source
    assert "@geodepy.on_load" in source and "@geodepy.on_menu" in source
    assert "@geodepy.on_click" in source
    assert "    pass" in source


def test_quote_template_compiles_for_main_menu_and_pause_layer(tmp_path):
    project = init_project(tmp_path / "button", mod_id="example.button",
        name="Button", developer="Dev", template="button")
    source = (project / "main.py").read_text(encoding="utf-8")
    compiled = compile_source(source)
    assert len(compiled["ui"]) == 2
    assert all(element["kind"] == "info_button" for element in compiled["ui"])
    assert "geodepy.random_int(0, 9)" in source
    assert 'parent_id="right-button-menu"' in source
    assert 'page_layer_class="PauseLayer"' in source
    assert "void customSetup()" in compiled["cpp"]
    assert "PauseLayer::customSetup();" in compiled["cpp"]
    assert compiled["cpp"].count("class $modify(") == 2


@pytest.mark.parametrize("template", ["qol", "integration", "gameplay", "imgui", "pages"])
def test_expanded_templates_compile_to_native_source(tmp_path, template):
    project = init_project(
        tmp_path / template,
        mod_id=f"example.{template}",
        name=f"{template.title()} Example",
        developer="GeodePy Tests",
        template=template,
    )
    source = (project / "main.py").read_text(encoding="utf-8")
    compiled = compile_source(source, "main.py")
    assert compiled["metadata"]["id"] == f"example.{template}"
    assert bool(compiled["imgui"]) is (template == "imgui")
    assert compiled["cpp"]
