"""Curated node IDs from the official Geode NodeIDs 1.25.1 sources.

IDs are strings assigned to Geometry Dash/Geode scene-graph nodes. They are
provided for editor completion and lookup; they are not C++ symbols.
"""
from __future__ import annotations
import json
import re

NODE_IDS_VERSION = "v1.25.1"
NODE_IDS_GAME_VERSION = "2.2091"
NODE_ID_GAME_VERSION = NODE_IDS_GAME_VERSION
NODE_IDS_REPOSITORY = "https://github.com/geode-sdk/NodeIDs"
NODE_ID_REPOSITORY = NODE_IDS_REPOSITORY

_RAW_NODE_IDS = {
    "MenuLayer": """
        main-menu-bg main-title character-select-hint level-editor-hint
        play-gamepad-icon editor-gamepad-icon icon-kit-gamepad-icon settings-gamepad-icon
        mouse-gamepad-icon click-gamepad-icon mouse-gamepad-label click-gamepad-label
        player-username view-profile-hint main-menu play-button icon-kit-button
        editor-button profile-button profile-menu mod-queue-button mod-queue-menu
        bottom-menu achievements-button settings-button stats-button newgrounds-button
        daily-chest-button right-side-menu social-media-menu robtop-logo-button
        facebook-button twitter-button youtube-button twitch-button discord-button
        news-menu news-button close-button close-menu top-right-menu side-menu
    """,
    "PauseLayer": """
        main-layer level-name normal-progress-bar practice-progress-bar
        normal-progress-label practice-progress-label normal-mode-label practice-mode-label
        progress-bar progress-label mode-label best-label best-bar current-bar play-time
        points-label center-button-menu practice-arrow-text music-slider sfx-slider
        music-icon sfx-icon startpos-label current-label controller-play-hint
        controller-back-hint controller-practice-hint left-button-menu right-button-menu
        bottom-button-menu coin-container coin-1 coin-2 coin-3 edit-button
        full-restart-button exit-button practice-button play-button retry-button
        options-button hide-pause-menu-button death-tracker-button death-markers-button
        comments-button quests-button ignore-damage-button platformer-ui-button
        speed-modifier-button practice-ui-button left-button right-button select-button
        create-button startpos-container hide-pause-menu hide-pause-button
    """,
    "EditorUI": """
        background-sprite spacer-line-left spacer-line-right object-info-label
        layer-locked-sprite zoom-label position-slider build-button edit-button
        delete-button view-button toolbar-categories-menu swipe-button rotate-button
        free-move-button snap-button toolbar-toggles-menu undo-button redo-button
        hide-ui-button undo-menu show-ui-menu show-ui-button music-playback-button
        playback-menu playtest-button stop-playtest-button playtest-menu
        enable-link-button link-button unlink-button link-menu zoom-in-button
        zoom-out-button zoom-menu delete-category-menu delete-all-of-button
        delete-button-menu delete-filter-none delete-filter-static delete-filter-detail
        delete-filter-custom delete-filter-menu delete-startpos-button delete-help-icon
        delete-filter-group-id delete-filter-color delete-reset-search delete-find-group-id
        next-free-layer-button all-layers-button next-layer-button prev-layer-button
        layer-index-label layer-menu copy-paste-button edit-object-button paste-color-button
        deselect-button paste-button edit-group-button paste-state-button go-to-layer-button
        copy-button edit-special-button copy-values-button hsv-button editor-buttons-menu
        lock-layer-menu pause-button settings-button edit-tools-button grid-controls-button
        lock-layer-button settings-menu build-tabs-menu view-tab-bar preview-mode-toggle
        hitbox-toggle hide-invisible-toggle ldm-toggle animations-toggle particles-toggle
        shaders-toggle ground-toggle object-info-toggle grid-toggle select-filter-toggle
        ignore-damage-toggle effect-lines-toggle duration-lines-toggle song-lines-toggle
        bpm-lines-toggle keyframe-lines-toggle local-markers-toggle global-markers-toggle
        marker-labels-toggle trace-in-toggle trace-out-toggle transform-control
        rotation-control scale-control move-up-small-button move-down-small-button
        move-left-small-button move-right-small-button move-up-button move-down-button
        move-left-button move-right-button move-up-big-button move-down-big-button
        move-left-big-button move-right-big-button move-up-tiny-button move-down-tiny-button
        move-left-tiny-button move-right-tiny-button move-up-half-button move-down-half-button
        move-left-half-button move-right-half-button flip-x-button flip-y-button
        rotate-cw-button rotate-ccw-button rotate-cw-45-button rotate-ccw-45-button
        rotate-free-button rotate-snap-button scale-button scale-xy-button warp-button
        dpad-move-node spacer-line-center-left spacer-line-center-right dpad-menu
        move-increment-label step-5-button step-1-button step-custom-button
        step-half-button step-quarter-button step-eighth-button step-2-small-button
        step-half-small-button step-tenth-small-button edit-buttons dpad-steps-menu
        edit-tab-bar
    """,
    "PlayLayer": """
        main-node batch-layer hitbox-node effect-manager ui-layer testmode-label
        load-failed-label debug-text progress-bar time-label percentage-label title-node
        diamonds-label diamonds-icon orbs-label orbs-icon new-best-node
    """,
    "LevelInfoLayer": """
        bottom-left-art bottom-right-art copy-indicator high-object-indicator
        view-profile length-icon downloads-icon orbs-icon likes-icon title-label daily-label
        downloads-label length-label exact-length-label likes-label orbs-label stars-label
        stars-icon diamond-label diamond-icon difficulty-sprite custom-songs-widget
        loading-circle play-menu play-button edit-button death-tracker-menu back-menu
        back-button right-side-menu creator-name creator-info-menu left-side-menu
        delete-button refresh-button info-button leaderboards-button like-button rate-button
        demon-rate-button creator-settings-button mod-rate-button delete-server-button
        copy-button other-menu favorite-button move-up-button move-down-button
        folder-button list-button garage-menu garage-button settings-menu settings-button
        best-mode-label best-mode-percentage best-mode-bar points-label best-time-label
        practice-mode-label practice-mode-percentage practice-mode-bar death-tracker-button
        normal-mode-label normal-mode-percentage normal-mode-bar
    """,
    "LevelSelectLayer": """
        main-layer ground-layer top-bar-sprite bottom-left-corner bottom-right-corner
        levels-list bottom-center-menu arrows-menu back-menu info-menu level-pages
        level-page-1 level-page-2 level-page-3 page-buttons download-soundtrack-button
        download-soundtrack-label info-button death-tracker-button back-button left-button
        right-button
    """,
    "OptionsLayer": """
        main-layer music-label sfx-label menu-music-label music-slider sfx-slider
        left-chain right-chain top-left-menu exit-button options-menu vault-menu vault-button
        menu-music-toggle account-button how-to-play-button options-button graphics-button
        rate-button parental-button help-button songs-button
    """,
    "EditorPauseLayer": """
        resume-menu resume-button save-and-play-button save-and-exit-button save-button
        exit-button settings-menu settings-button export-button editor-sfx-button
        auto-save-button death-stats-button get-audio-button help-button controls-button
        music-label sfx-label editor-sfx-label object-count-label length-label music-slider
        sfx-slider editor-sfx-slider time-speed-control music-container sfx-container
        editor-sfx-container info-menu top-menu
    """,
    "LevelSettingsLayer": """
        order-background channel-background disable-label reset-camera-label target-order-label
        target-channel-label speed-label mode-label options-label order-input channel-input
        main-menu ok-button speed-button mode-button options-button disable-toggle
        reset-camera-toggle song-background select-color-label bg-color-label g-color-label
        g2-color-label line-color-label mg-color-label mg2-color-label more-color-label
        game-type-label bg-label g-label mg-label select-song-label song-label bg-color-button
        g-color-button g2-color-button line-color-button mg-color-button mg2-color-button
        more-color-button bg-color-quick-edit-button g-color-quick-edit-button
        g2-color-quick-edit-button line-color-quick-edit-button mg-color-quick-edit-button
        mg2-color-quick-edit-button classic-button platformer-button bg-button g-button
        mg-button font-button prev-song-button next-song-button normal-song-button
        custom-song-button select-custom-song-button new-song-button
    """,
    "CommentCell": """
        mod-badge friend-icon percentage-label username-label comment-text-label likes-label
        date-label comment-text-area-label main-menu username-button level-id-button spam-button
        like-button delete-button select-toggler options-button player-icon user-menu username-menu
    """,
    "CreatorLayer": """
        bottom-left-corner top-left-corner creator-buttons-menu vault-button top-right-menu
        treasure-room-button bottom-right-menu featured-button lists-button paths-button
        map-packs-button search-button map-button daily-button weekly-button event-button
        gauntlets-button create-button saved-button scores-button quests-button versus-button
        exit-menu exit-button bottom-left-menu
    """,
    "GJGarageLayer": """
        top-left-corner bottom-left-corner bottom-right-corner username-label username-hint
        username-lock floor-line player-icon select-background tap-more-hint category-menu
        cube-button ship-button ball-button ufo-button wave-button robot-button spider-button
        swing-button jetpack-button trail-button death-effect-button prev-button next-button
        prev-page-menu next-page-menu cursor-1 cursor-2 navdot-menu icon-selection-bar
        top-left-menu back-button shop-button shards-button color-button back-menu shards-menu
        stars-icon stars-label moons-icon moons-label coins-icon coins-label user-coins-icon
        user-coins-label orbs-icon orbs-label diamonds-icon diamonds-label diamond-shards-icon
        diamond-shards-label
    """,
    "EndLevelLayer": """
        main-layer hide-layer-menu hide-button hide-dropdown-menu chain-left chain-right
        level-complete-text practice-complete-text attempts-label jumps-label time-label
        points-label end-text complete-message button-menu retry-button exit-button edit-button
        leaderboard-button practice-retry-button death-tracker-button controller-retry-hint
        controller-exit-hint summary-container star-container star-sprite star-label
        moon-container moon-sprite moon-label orb-container orb-sprite orb-label
        diamond-container diamond-sprite diamond-label
    """,
    "ProfilePage": """
        main-menu parental-controls-label close-button username-label floor-line icon-background
        icon-background-border something-went-wrong prev-page-button next-page-button
        follow-button follow-hint loading-circle refresh-button left-menu right-menu stats-menu
        socials-menu username-menu user-coins creator-points player-icon player-ship player-ball
        player-ufo player-wave player-robot player-spider player-swing player-jetpack
        youtube-button twitter-button twitch-button instagram-button tiktok-button socials-button
        my-stuff-hint comment-history-button global-rank-hint info-button copy-username-button
        unblock-button message-button friend-button block-button notifications-button
        settings-button comment-button my-levels-button my-levels-hint my-lists-button
        my-lists-hint report-button mod-button mod-badge requests-button global-rank-icon
        global-rank-label bottom-menu player-menu
    """,
    "LevelCell": """
        select-toggler main-layer main-menu level-name level-revision view-button length-icon
        length-label song-icon song-label info-icon info-label level-index recall-container-sprite
        cost-label demon-key-sprite flip-button down-button up-button delete-button creator-name
        song-name ncs-icon chompo-icon unknown-icon difficulty-container difficulty-sprite
        stars-icon stars-label diamond-icon diamond-label downloads-icon likes-icon downloads-label
        likes-label orbs-icon orbs-label completed-icon percentage-label copy-indicator
        high-object-indicator
    """,
    "InfoLayer": """
        title-label main-menu creator-button desc-background description-area id-menu version-label
        original-level-button comment-button report-button close-button loading-circle
        switch-page-menu prev-page-button next-page-button comment-count-label left-side-menu
        sort-likes-button sort-recent-button extend-button small-mode-button mod-room-button
        load-comments-button no-comments info-button refresh-button bulk-count-label
        select-all-button bulk-delete-button refresh-menu
    """,
    "LevelBrowserLayer": """
        left-corner right-corner back-menu back-button level-count-label no-internet-text
        prev-page-button prev-page-menu next-page-button page-button folder-button last-page-button
        page-menu search-button clear-search-button search-menu next-page-menu header-sprite
        delete-menu select-all-button export-selected-button delete-selected-button
        selection-count-text new-level-menu new-level-button my-levels-button my-levels-menu
        import-button backups-button bottom-left-menu switch-mode-button saved-menu delete-button
        favorite-button refresh-menu refresh-button info-menu info-button safe-vault-button
        safe-uncompleted-button safe-time-button bottom-menu
    """,
    "LevelSearchLayer": """
        search-bar level-search-bg level-search-bar-bg quick-search-bg difficulty-filters-bg
        length-filters-bg quick-search-title filters-title left-corner right-corner other-filter-menu
        clear-filters-button advanced-filters-button lists-button search-button-menu
        search-level-button search-user-button clear-search-button quick-search-menu
        most-downloaded-button most-liked-button hyped-button trending-button recent-button
        magic-button awarded-button followed-button friends-button difficulty-filter-menu
        na-filter-button easy-filter-button normal-filter-button hard-filter-button
        harder-filter-button insane-filter-button demon-filter-button auto-filter-button
        demon-type-filter-button length-filter-menu clock-icon tiny-filter-button short-filter-button
        medium-filter-button long-filter-button xl-filter-button plat-filter-button star-filter-button
        no-star-filter-button exit-menu exit-button bottom-left-menu
    """,
    "CustomizeObjectLayer": """
        alert-bg title-label button-menu selected-channel-label channel-input-bg channel-input
        kerning-label kerning-slider text-input-bg text-input ok-menu ok-button info-button
        base-tab-button detail-tab-button settings-button base-hsv-button detail-hsv-button
        player-color-1-button player-color-2-button light-bg-button default-button channel-1-button
        channel-2-button channel-3-button channel-4-button channel-5-button channel-6-button
        channel-7-button channel-8-button channel-9-button channel-custom-button
        select-channel-up-button select-channel-down-button select-channel-button
        live-color-select-button text-tab-button split-text-button clear-text-button
        next-free-button copy-button paste-button browse-button tabs-menu special-channels-menu
        channels-menu selected-channel-menu toggles-menu base-hsv-menu detail-hsv-menu
        next-free-menu text-actions-menu clear-text-menu info-menu browse-menu copy-paste-menu
        select-channel-menu
    """,
    "UILayer": """
        platformer-p1-move-button platformer-p2-move-button platformer-p1-jump-button
        platformer-p2-jump-button pause-button-menu checkpoint-menu pause-button
        add-checkpoint-button remove-checkpoint-button add-checkpoint-hint
        add-checkpoint-controller-hint remove-checkpoint-hint remove-checkpoint-controller-hint
    """,
    "DailyLevelPage": """
        title-sprite bottom-left-corner top-left-corner top-right-corner bottom-right-corner
        main-menu close-button the-safe-button time-label time-circle node-circle
    """,
    "GJDropDownLayer": """
        main-layer hide-dropdown-menu chain-left chain-right
    """,
    "RewardsPage": """
        title-label bottom-left-art top-left-art top-right-art bottom-right-art main-menu
        left-label right-label close-button free-button right-chest left-chest
    """,
    "FLAlertLayer": """
        main-layer content-text-area scroll-layer main-menu button-1 button-2
        controller-back-hint controller-ok-hint
    """,
    "LevelListLayer": """
        left-corner right-corner button-menu back-button title-background title-label
        delete-button refresh-button description-button edit-mode-button difficulty-button
        copy-button upload-button difficulty-sprite featured-coin creator-name info-button
        like-button favorite-button delete-server-button small-info-button loading-circle
        no-internet-label right-side-menu progress-bar progress-bar-label downloads-icon
        downloads-label likes-icon likes-label diamonds-icon diamonds-count small-diamonds-icon
        completed-icon completed-label claim-button left-side-menu
    """,
}

NODE_ID_CATALOG: dict[str, tuple[str, ...]] = {
    layer: tuple(dict.fromkeys(values.split())) for layer, values in _RAW_NODE_IDS.items()
}

NODE_ID_SOURCES = {
    "MenuLayer": "geode-sdk/geode:loader/src/ids/MenuLayer.cpp",
    **{layer: f"geode-sdk/NodeIDs:src/{layer}.cpp" for layer in NODE_ID_CATALOG if layer != "MenuLayer"},
}


class NodeIDLayer:
    """Attribute-style lookup for IDs belonging to one Geometry Dash layer."""
    __slots__ = ("name", "_ids", "_attributes")

    def __init__(self, name: str, ids: tuple[str, ...]):
        self.name = name
        self._ids = frozenset(ids)
        self._attributes = {value.replace("-", "_"): value for value in ids}

    def __getattr__(self, attribute: str) -> str:
        try:
            return self._attributes[attribute]
        except KeyError as error:
            raise AttributeError(
                f"{self.name} has no known node ID {attribute!r}. "
                "Use .all() to inspect available IDs."
            ) from error

    def __iter__(self):
        return iter(sorted(self._ids))

    def __contains__(self, node_id: str) -> bool:
        return node_id in self._ids

    def __dir__(self):
        return sorted(set(super().__dir__()) | set(self._attributes))

    def all(self) -> tuple[str, ...]:
        return tuple(sorted(self._ids))

    def get(self, node_id: str) -> str:
        if node_id not in self._ids:
            raise KeyError(f"{node_id!r} is not a catalogued ID for {self.name}.")
        return node_id

    def cpp_literal(self, node_id: str) -> str:
        """Return the C++ string literal for a known ID in this layer."""
        return json.dumps(self.get(node_id))

    def __repr__(self) -> str:
        return f"<NodeIDLayer {self.name}: {len(self._ids)} IDs>"


class NodeIDCatalog:
    """Lookup known node IDs by layer, attribute, or text search."""
    def __init__(self, catalog: dict[str, tuple[str, ...]] = NODE_ID_CATALOG):
        self._layers = {name: NodeIDLayer(name, ids) for name, ids in catalog.items()}
        self._normalised = {name.replace("_", "").casefold(): name for name in catalog}

    def __getattr__(self, layer: str) -> NodeIDLayer:
        key = self._normalised.get(layer.replace("_", "").casefold())
        if key is None:
            raise AttributeError(f"Unknown node-ID layer {layer!r}. Use .layers() to list layers.")
        return self._layers[key]

    def __getitem__(self, layer: str) -> NodeIDLayer:
        return getattr(self, layer)

    def __iter__(self):
        return iter(self.layers())

    def __dir__(self):
        return sorted(set(super().__dir__()) | set(self._layers))

    def layers(self) -> tuple[str, ...]:
        return tuple(sorted(self._layers))

    def get(self, layer: str, node_id: str) -> str:
        return self[layer].get(node_id)

    def find(self, query: str) -> list[tuple[str, str]]:
        needle = query.casefold()
        return [
            (layer_name, node_id)
            for layer_name, layer in self._layers.items()
            for node_id in layer
            if needle in node_id.casefold() or needle in layer_name.casefold()
        ]

    def as_dict(self) -> dict[str, tuple[str, ...]]:
        return {name: layer.all() for name, layer in self._layers.items()}

    def cpp_literal(self, layer: str, node_id: str) -> str:
        """Return a C++ string literal after validating the layer and ID."""
        return self[layer].cpp_literal(node_id)

    def __repr__(self) -> str:
        return f"<NodeIDCatalog {len(self._layers)} layers>"


node_ids = NodeIDCatalog()


def render_cpp_header() -> str:
    """Render a standalone C++ header containing every catalogued node ID."""
    lines = [
        "#pragma once",
        "// Generated by GeodePy from the official Geode/NodeIDs catalog.",
        f"// NodeIDs version: {NODE_IDS_VERSION}; Geometry Dash: {NODE_IDS_GAME_VERSION}",
        "namespace geodepy::node_ids {",
        f'inline constexpr char catalog_version[] = "{NODE_IDS_VERSION}";',
    ]
    for layer, ids in NODE_ID_CATALOG.items():
        lines.append(f"namespace {layer} {{")
        emitted = set()
        for node_id in ids:
            identifier = re.sub(r"[^A-Za-z0-9_]", "_", node_id.replace("-", "_"))
            if not identifier or identifier[0].isdigit():
                identifier = "_" + identifier
            if identifier in emitted:
                continue
            emitted.add(identifier)
            lines.append(f"inline constexpr char {identifier}[] = {json.dumps(node_id)};")
        lines.append("}")
    lines.extend(["}", ""])
    return "\n".join(lines)
