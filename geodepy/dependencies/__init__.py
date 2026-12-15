"""Dependency declarations, manifest helpers and source resolution."""
from geodepy.dependencies.declarations import Deps, DependencySpec, dependency
from geodepy.dependencies.manifest import add_dependency, merge_manifest
from geodepy.dependencies.resolver import DependencyResolver, ResolvedDependency
__all__ = ["Deps", "DependencySpec", "dependency", "DependencyResolver",
           "ResolvedDependency", "add_dependency", "merge_manifest"]
