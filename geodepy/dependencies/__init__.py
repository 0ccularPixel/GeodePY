"""Geode mod dependency declarations and manifest helpers."""
from .declarations import Deps, DependencySpec
from .manifest import add_dependency, merge_manifest

__all__ = ["Deps", "DependencySpec", "add_dependency", "merge_manifest"]
