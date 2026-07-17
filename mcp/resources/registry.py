"""ResourceRegistry — MCP Resource 注册中心"""

from __future__ import annotations

from typing import Optional, Type

from mcp.resources.base import BaseResource
from mcp.resources.models import ResourceCapability


class ResourceRegistry:
    def __init__(self) -> None:
        self._resources: dict[str, Type[BaseResource]] = {}

    def register(self, resource_class: Type[BaseResource]) -> None:
        name = resource_class.metadata.name
        if not name:
            raise ValueError("Resource 必须有名称")
        if name in self._resources:
            raise ValueError(f"Resource 已注册: {name}")
        if not (isinstance(resource_class, type) and issubclass(resource_class, BaseResource)):
            raise TypeError("必须是 BaseResource 子类")
        self._resources[name] = resource_class

    def get(self, name: str) -> Optional[Type[BaseResource]]:
        return self._resources.get(name)

    def get_or_fail(self, name: str) -> Type[BaseResource]:
        if name not in self._resources:
            raise KeyError(f"Resource 未注册: {name}")
        return self._resources[name]

    def has(self, name: str) -> bool:
        return name in self._resources

    def unregister(self, name: str) -> None:
        self._resources.pop(name, None)

    def list_by_capability(self, cap: ResourceCapability) -> list[Type[BaseResource]]:
        return [c for c in self._resources.values() if c.metadata.capability == cap]

    @property
    def count(self) -> int:
        return len(self._resources)

    @property
    def names(self) -> list[str]:
        return list(self._resources.keys())

    def clear(self) -> None:
        self._resources.clear()


def create_default_registry() -> ResourceRegistry:
    return ResourceRegistry()
