"""Public Python-facing node ID catalog.

Example:
    from geodepy import node_ids
    node_ids.PauseLayer.play_button  # "play-button"
"""
from geodepy.builtins.node_ids_catalog import (
    NODE_ID_CATALOG,
    NODE_ID_GAME_VERSION,
    NODE_ID_REPOSITORY,
    NODE_ID_SOURCES,
    NODE_IDS_VERSION,
    NodeIDCatalog,
    NodeIDLayer,
    node_ids,
    render_cpp_header,
)

def get(layer: str, node_id: str) -> str:
    return node_ids.get(layer, node_id)

def find(query: str) -> list[tuple[str, str]]:
    return node_ids.find(query)

def layers() -> tuple[str, ...]:
    return node_ids.layers()

def __getattr__(name: str):
    return getattr(node_ids, name)

def __dir__():
    return sorted(set(globals()) | set(node_ids.layers()))

__all__ = [
    "NODE_ID_CATALOG", "NODE_ID_GAME_VERSION", "NODE_ID_REPOSITORY", "NODE_ID_SOURCES",
    "NODE_IDS_VERSION", "NodeIDCatalog", "NodeIDLayer", "find", "get",
    "layers", "node_ids", "render_cpp_header",
]
