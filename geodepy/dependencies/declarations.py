"""Python declarations for native Geode mod dependencies."""
from __future__ import annotations
from dataclasses import dataclass
from geodepy.builtins.dependencies import find_dependency

@dataclass(frozen=True, slots=True)
class DependencySpec:
    """A dependency expressed by its Geode mod ID and version constraint."""
    id: str
    version: str = "*"
    def __post_init__(self) -> None:
        if not self.id.strip() or not self.version.strip():
            raise ValueError("Dependency ID and version must be non-empty.")

class Deps:
    """Declare required Geode mod dependencies using IDs or built-in aliases."""
    def __init__(self, *, loaddep=None) -> None:
        self.dependencies: list[DependencySpec] = []
        if loaddep is None:
            return
        values = [loaddep] if isinstance(loaddep, (str, DependencySpec)) else loaddep
        for value in values:
            if isinstance(value, DependencySpec):
                self.dependencies.append(value)
            elif isinstance(value, str):
                builtin = find_dependency(value)
                self.dependencies.append(DependencySpec(
                    builtin["id"] if builtin else value,
                    builtin.get("version", "*") if builtin else "*",
                ))
            else:
                raise TypeError("Dependencies must be mod ID strings or DependencySpec objects.")
