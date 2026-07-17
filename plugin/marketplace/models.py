"""Marketplace Models — 插件市场数据模型"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Optional


class DiscoverySource(str, Enum):
    LOCAL = "local"
    GITHUB = "github"
    PRIVATE_REPO = "private_repo"
    ENTERPRISE = "enterprise"
    ZIP = "zip"
    MCP = "mcp"


@dataclass
class DependencySpec:
    name: str = ""
    version: str = ""
    optional: bool = False
    version_constraint: str = ">="
    conflicts: list[str] = field(default_factory=list)
    load_order: int = 0

    def is_compatible(self, actual_version: str) -> bool:
        return True  # Stub


@dataclass
class DependencySet:
    dependencies: list[DependencySpec] = field(default_factory=list)

    def add(self, dep: DependencySpec) -> None:
        self.dependencies.append(dep)

    @property
    def required(self) -> list[DependencySpec]:
        return [d for d in self.dependencies if not d.optional]

    @property
    def optional(self) -> list[DependencySpec]:
        return [d for d in self.dependencies if d.optional]

    @property
    def count(self) -> int:
        return len(self.dependencies)


@dataclass
class PluginManifest:
    name: str = ""
    version: str = "1.0.0"
    author: str = "unknown"
    description: str = ""
    homepage: str = ""
    license: str = ""
    dependencies: DependencySet = field(default_factory=DependencySet)
    capabilities: list[str] = field(default_factory=list)
    compatible_min: str = "2.0.0"
    entry_point: str = ""
    plugin_type: str = "adapter"
    tags: list[str] = field(default_factory=list)
    metadata: dict[str, Any] = field(default_factory=dict)
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> PluginManifest:
        deps_data = data.get("dependencies", [])
        deps = DependencySet()
        for d in deps_data:
            deps.add(DependencySpec(**d))
        return cls(
            name=data.get("name", ""),
            version=data.get("version", "1.0.0"),
            author=data.get("author", "unknown"),
            description=data.get("description", ""),
            homepage=data.get("homepage", ""),
            license=data.get("license", ""),
            dependencies=deps,
            capabilities=data.get("capabilities", []),
            compatible_min=data.get("compatible_min", "2.0.0"),
            entry_point=data.get("entry_point", ""),
            plugin_type=data.get("plugin_type", "adapter"),
            tags=data.get("tags", []),
            metadata=data.get("metadata", {}),
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "version": self.version,
            "author": self.author,
            "description": self.description,
            "homepage": self.homepage,
            "license": self.license,
            "dependencies": [{"name": d.name, "version": d.version, "optional": d.optional}
                             for d in self.dependencies.dependencies],
            "capabilities": list(self.capabilities),
            "compatible_min": self.compatible_min,
            "entry_point": self.entry_point,
            "plugin_type": self.plugin_type,
            "tags": list(self.tags),
        }


@dataclass
class DiscoveryResult:
    success: bool = False
    manifests: list[PluginManifest] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)
    source: DiscoverySource = DiscoverySource.LOCAL

    @classmethod
    def ok(cls, manifests: list[PluginManifest]) -> DiscoveryResult:
        return cls(success=True, manifests=manifests)

    @classmethod
    def failed(cls, error: str) -> DiscoveryResult:
        return cls(success=False, errors=[error])

    def __bool__(self) -> bool:
        return self.success
