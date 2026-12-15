from geodepy.index.website import extract_source_repository


def test_extract_source_code_anchor_from_geode_mod_page():
    html = '''
    <html><body>
      <a href="https://github.com/Jouca">Developer</a>
      <a href="https://github.com/Jouca/BadgesAPI">Source Code</a>
      <a href="https://github.com/geode-sdk/geode">Geode SDK</a>
    </body></html>
    '''
    assert extract_source_repository(html) == "https://github.com/Jouca/BadgesAPI"


def test_extract_source_code_link_with_tree_suffix():
    html = '''
    <a href="https://gitlab.com/group/project/-/tree/main">Source Code</a>
    '''
    assert extract_source_repository(html) == "https://gitlab.com/group/project"


def test_ambiguous_hosting_links_without_source_labels_are_not_guessed():
    html = '''
    <a href="https://github.com/author/one">Author profile</a>
    <a href="https://github.com/author/two">Developer profile</a>
    '''
    assert extract_source_repository(html) is None


def test_ignores_non_repository_and_unsafe_links():
    html = '''
    <a href="https://geode-sdk.org/mods/example">Mod page</a>
    <a href="javascript:alert(1)">Source Code</a>
    <a href="https://github.com/author">Source Code</a>
    '''
    assert extract_source_repository(html) is None
