"""APIRegistry — API Plugin 注册中心"""

from __future__ import annotations

from typing import Optional, Type

from plugin.api.base import BaseAPIPlugin
from plugin.api.models import APICapability


class APIRegistry:
    def __init__(self) -> None:
        self._plugins: dict[str, Type[BaseAPIPlugin]] = {}

    def register(self, plugin_class: Type[BaseAPIPlugin]) -> None:
        if not (isinstance(plugin_class, type) and issubclass(plugin_class, BaseAPIPlugin)):
            raise TypeError("必须是 BaseAPIPlugin 子类")
        name = plugin_class.name
        if not name:
            raise ValueError("API Plugin 必须有名称")
        if name in self._plugins:
            raise ValueError(f"API Plugin 已注册: {name}")
        self._plugins[name] = plugin_class

    def get(self, name: str) -> Optional[Type[BaseAPIPlugin]]:
        return self._plugins.get(name)

    def has(self, name: str) -> bool:
        return name in self._plugins

    def unregister(self, name: str) -> None:
        self._plugins.pop(name, None)

    def list_by_capability(self, cap: APICapability) -> list[Type[BaseAPIPlugin]]:
        return [c for c in self._plugins.values() if c.capabilities.has(cap)]

    @property
    def count(self) -> int:
        return len(self._plugins)

    @property
    def names(self) -> list[str]:
        return list(self._plugins.keys())

    def clear(self) -> None:
        self._plugins.clear()


def create_default_registry() -> APIRegistry:
    return APIRegistry()
