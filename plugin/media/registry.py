"""MediaRegistry — 媒体处理插件注册中心"""

from __future__ import annotations

from typing import Optional, Type

from plugin.media.base import BaseMediaPlugin
from plugin.media.models import MediaType, MediaCapability


class MediaRegistry:
    def __init__(self) -> None:
        self._plugins: dict[str, Type[BaseMediaPlugin]] = {}

    def register(self, plugin_class: Type[BaseMediaPlugin]) -> None:
        if not (isinstance(plugin_class, type) and issubclass(plugin_class, BaseMediaPlugin)):
            raise TypeError("必须是 BaseMediaPlugin 子类")
        name = plugin_class.name
        if not name:
            raise ValueError("Media Plugin 必须有名称")
        if name in self._plugins:
            raise ValueError(f"Media Plugin 已注册: {name}")
        self._plugins[name] = plugin_class

    def get(self, name: str) -> Optional[Type[BaseMediaPlugin]]:
        return self._plugins.get(name)

    def get_or_fail(self, name: str) -> Type[BaseMediaPlugin]:
        if name not in self._plugins:
            raise KeyError(f"Media Plugin 未注册: {name}")
        return self._plugins[name]

    def has(self, name: str) -> bool:
        return name in self._plugins

    def list_by_type(self, mtype: MediaType) -> list[Type[BaseMediaPlugin]]:
        return [c for c in self._plugins.values() if mtype in c.supported_types]

    def list_by_capability(self, cap: MediaCapability) -> list[Type[BaseMediaPlugin]]:
        return [c for c in self._plugins.values() if c.capabilities.has(cap)]

    @property
    def count(self) -> int:
        return len(self._plugins)

    @property
    def names(self) -> list[str]:
        return list(self._plugins.keys())

    def clear(self) -> None:
        self._plugins.clear()


def create_default_registry() -> MediaRegistry:
    return MediaRegistry()
