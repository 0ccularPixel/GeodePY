"""Lazy, universal declarations for Geode Index dependencies."""
from __future__ import annotations
from dataclasses import dataclass
import re
from typing import Iterable
from geodepy.builtins.dependencies import find_dependency

_MOD_ID = re.compile(r"^[a-z0-9][a-z0-9_.-]*$")

@dataclass(frozen=True, slots=True)
class DependencySpec:
    """A dependency identified by its real Geode mod ID."""
    id: str
    version: str = "any"
    required: bool = True
    source: str = "index"
    def __post_init__(self) -> None:
        if not isinstance(self.id, str) or not _MOD_ID.fullmatch(self.id):
            raise ValueError("Dependency ID must contain lowercase letters, digits, '.', '_' or '-'.")
        if not isinstance(self.version, str) or not self.version.strip():
            raise ValueError("Dependency version must be a non-empty string.")
        if not isinstance(self.required, bool):
            raise TypeError("Dependency required must be a boolean.")

class DependencyNamespace:
    """Factory exposed as geodepy.dependency."""
    @staticmethod
    def load(mod_id: str, version: str = "any", *, required: bool = True) -> DependencySpec:
        """Declare any Geode Index mod by ID; no network access occurs here."""
        known = find_dependency(mod_id) if isinstance(mod_id, str) else None
        if known:
            mod_id = known["id"]
            if version == "any":
                version = known.get("version", version)
        return DependencySpec(mod_id, version, required)

dependency = DependencyNamespace()

class Deps:
    """Collect dependency specs using positional dependency declarations."""
    def __init__(self, *declarations: DependencySpec | str,
                 optional: Iterable[DependencySpec | str] | DependencySpec | str | None = None,
                 loaddep: Iterable[DependencySpec | str] | DependencySpec | str | None = None) -> None:
        self.dependencies: list[DependencySpec] = []
        for declaration in declarations:
            self._add(declaration, required=True)
        self._add(loaddep, required=True)
        self._add(optional, required=False)
        unique: dict[str, DependencySpec] = {}
        for spec in self.dependencies:
            previous = unique.get(spec.id)
            if previous and previous.version != spec.version:
                raise ValueError(f"Conflicting versions declared for dependency {spec.id}.")
            if previous:
                unique[spec.id] = DependencySpec(spec.id, spec.version, previous.required or spec.required)
            else:
                unique[spec.id] = spec
        self.dependencies = list(unique.values())

    def _add(self, values, *, required: bool) -> None:
        if values is None:
            return
        if isinstance(values, (str, DependencySpec)):
            values = [values]
        for value in values:
            if isinstance(value, DependencySpec):
                self.dependencies.append(DependencySpec(value.id, value.version,
                    required and value.required, value.source))
            elif isinstance(value, str):
                known = find_dependency(value)
                self.dependencies.append(DependencySpec(known['id'] if known else value,
                    known.get('version', 'any') if known else 'any', required))
            else:
                raise TypeError("Dependencies must be mod IDs or dependency.load declarations.")
