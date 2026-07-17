"""
Plugin Manager — Plugin 生命周期管理器

负责 Plugin 的加载、安装、执行和清理。
Manager 通过 Registry 获取 Plugin 类并管理其实例。
"""

from __future__ import annotations

from typing import Any, Optional, Type

from plugin.base import BasePlugin
from plugin.registry import PluginRegistry, create_default_registry
from plugin.context import PluginContext
from plugin.result import PluginResult, PluginStatus


class PluginManagerError(Exception):
    """Plugin 管理异常"""
    pass


class PluginManager:
    """Plugin 生命周期管理器

    负责 Plugin 的完整生命周期管理。

    Usage:
        mgr = PluginManager(registry)
        result = await mgr.execute("my_plugin", context)
        if result.is_success:
            print(result.data)
    """

    def __init__(
        self,
        registry: Optional[PluginRegistry] = None,
    ) -> None:
        self._registry = registry or create_default_registry()
        self._instances: dict[str, BasePlugin] = {}

    @property
    def registry(self) -> PluginRegistry:
        return self._registry

    @property
    def active_plugins(self) -> list[str]:
        return list(self._instances.keys())

    async def load(self, name: str) -> BasePlugin:
        """加载 Plugin 实例

        从 Registry 获取 Plugin 类，实例化并初始化。

        Args:
            name: Plugin 名称

        Returns:
            BasePlugin 实例

        Raises:
            PluginManagerError: Plugin 未注册或初始化失败
        """
        if name in self._instances:
            return self._instances[name]

        plugin_class = self._registry.get(name)
        if plugin_class is None:
            raise PluginManagerError(f"Plugin 未注册: {name}")

        try:
            instance = plugin_class()
            await instance.initialize()
            self._instances[name] = instance
            return instance
        except Exception as e:
            raise PluginManagerError(f"Plugin 加载失败 ({name}): {e}")

    async def execute(
        self,
        name: str,
        context: Optional[PluginContext] = None,
    ) -> PluginResult:
        """执行 Plugin

        加载并执行指定 Plugin。

        Args:
            name: Plugin 名称
            context: Plugin 运行上下文

        Returns:
            PluginResult 对象
        """
        try:
            instance = await self.load(name)
            ctx = context or PluginContext()
            result = await instance.execute(ctx)
            return result
        except PluginManagerError as e:
            return PluginResult.failed(error=str(e))
        except Exception as e:
            return PluginResult.failed(error=f"Plugin 执行异常: {e}")

    async def unload(self, name: str) -> None:
        """卸载 Plugin

        调用 cleanup 并从活跃列表中移除。

        Args:
            name: Plugin 名称
        """
        if name in self._instances:
            try:
                await self._instances[name].cleanup()
            except Exception:
                pass
            del self._instances[name]

    async def unload_all(self) -> None:
        """卸载所有活跃 Plugin"""
        for name in list(self._instances.keys()):
            await self.unload(name)

    def is_loaded(self, name: str) -> bool:
        """检查 Plugin 是否已加载"""
        return name in self._instances


def create_default_manager() -> PluginManager:
    """创建默认的 PluginManager（使用空 Registry）"""
    return PluginManager(registry=create_default_registry())
