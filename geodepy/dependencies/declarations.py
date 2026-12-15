"""Python declarations for native Geode mod dependencies."""
from __future__ import annotations
from dataclasses import dataclass
from geodepy.builtins.dependencies import find_dependency

@dataclass(frozen=True, slots=True)
class DependencySpec:
    """A Geode mod dependency; required=False produces an optional dependency."""
    id: str
    version: str = "any"
    required: bool = True
    def __post_init__(self) -> None:
        if not self.id.strip() or not self.version.strip(): raise ValueError("Dependency ID and version must be non-empty.")

class Deps:
    """Declare required and optional dependencies by alias or actual Geode mod ID."""
    def __init__(self, *, loaddep=None, optional=None) -> None:
        self.dependencies: list[DependencySpec] = []
        self._add(loaddep, required=True)
        self._add(optional, required=False)
    def _add(self, values, *, required: bool) -> None:
        if values is None: return
        values = [values] if isinstance(values, (str, DependencySpec)) else values
        for value in values:
            if isinstance(value, DependencySpec):
                self.dependencies.append(DependencySpec(value.id, value.version, required and value.required))
            elif isinstance(value, str):
                builtin = find_dependency(value)
                self.dependencies.append(DependencySpec(builtin["id"] if builtin else value, builtin.get("version", "any") if builtin else "any", required))
            else: raise TypeError("Dependencies must be mod ID strings or DependencySpec objects.")
