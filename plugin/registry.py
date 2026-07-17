"""
Plugin Registry — Plugin 注册中心

管理所有 Plugin 的注册与查询。
Plugin 必须先注册才能被 Manager 使用。
"""

from __future__ import annotations

from typing import Optional, Type

from plugin.base import BasePlugin
from plugin.metadata import PluginCapability


class PluginRegistry:
    """Plugin 注册中心

    管理所有可用 Plugin 的注册与查询。
    Registry 只存储 Plugin 类（不存储实例）。

    Usage:
        registry = PluginRegistry()
        registry.register(MyPlugin)
        cls = registry.get("my_plugin")
        if cls:
            plugin = cls()
            result = await plugin.execute(context)
    """

    def __init__(self) -> None:
        self._plugins: dict[str, Type[BasePlugin]] = {}

    def register(self, plugin_class: Type[BasePlugin]) -> None:
        """注册一个 Plugin 类

        Args:
            plugin_class: BasePlugin 的子类

        Raises:
            TypeError: 不是 BasePlugin 子类
            ValueError: 名称重复或为空
        """
        if not (isinstance(plugin_class, type) and issubclass(plugin_class, BasePlugin)):
            raise TypeError(f"必须是 BasePlugin 的子类，收到 {plugin_class}")

        name = plugin_class.metadata.name
        if not name:
            raise ValueError("Plugin 必须有名称")
        if name in self._plugins:
            raise ValueError(f"Plugin 名称已存在: {name}")

        self._plugins[name] = plugin_class

    def get(self, name: str) -> Optional[Type[BasePlugin]]:
        """按名称获取 Plugin 类"""
        return self._plugins.get(name)

    def get_or_fail(self, name: str) -> Type[BasePlugin]:
        if name not in self._plugins:
            raise KeyError(f"Plugin 未注册: {name}")
        return self._plugins[name]

    def has(self, name: str) -> bool:
        return name in self._plugins

    def unregister(self, name: str) -> None:
        self._plugins.pop(name, None)

    def clear(self) -> None:
        self._plugins.clear()

    def list_by_capability(self, capability: PluginCapability) -> list[Type[BasePlugin]]:
        """按能力查询 Plugin"""
        return [
            cls for cls in self._plugins.values()
            if cls.capabilities.has(capability)
        ]

    @property
    def count(self) -> int:
        return len(self._plugins)

    @property
    def names(self) -> list[str]:
        return list(self._plugins.keys())

    @property
    def all(self) -> dict[str, Type[BasePlugin]]:
        return dict(self._plugins)

    def __contains__(self, name: str) -> bool:
        return name in self._plugins


def create_default_registry() -> PluginRegistry:
    """创建空的默认 Registry"""
    return PluginRegistry()
