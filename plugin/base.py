"""
BasePlugin — Plugin 抽象基类

所有 Plugin 必须继承 BasePlugin 并实现其抽象方法。
Plugin 通过统一的生命周期与系统交互。

生命周期:
    initialize() → validate() → execute(context) → cleanup()
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any, Optional

from plugin.metadata import PluginMetadata, PluginCapabilitySet
from plugin.context import PluginContext
from plugin.result import PluginResult


class BasePlugin(ABC):
    """Plugin 抽象基类

    所有第三方 Plugin 必须继承此类。

    Usage:
        class MyCrawlerPlugin(BasePlugin):
            metadata = PluginMetadata(
                name="my_crawler",
                version="1.0.0",
                description="My custom crawler",
            )
            capabilities = PluginCapabilitySet({PluginCapability.CRAWLER})

            async def execute(self, context):
                # ... crawling logic ...
                return PluginResult.ok(data={"count": 42})
    """

    metadata: PluginMetadata = PluginMetadata()
    """Plugin 元信息"""
    capabilities: PluginCapabilitySet = PluginCapabilitySet()
    """Plugin 能力声明"""

    # ── 生命周期 ──────────────────────────────────────────────────────

    async def initialize(self) -> None:
        """初始化 Plugin

        在 Plugin 被加载时调用。
        用于加载配置、建立连接等。
        """
        pass

    async def validate(self) -> bool:
        """验证 Plugin 是否可用

        检查依赖是否满足、配置是否完整等。

        Returns:
            True 表示可用
        """
        return True

    @abstractmethod
    async def execute(self, context: PluginContext) -> PluginResult:
        """执行 Plugin 的核心逻辑

        Args:
            context: Plugin 运行上下文

        Returns:
            PluginResult 对象
        """
        ...

    async def cleanup(self) -> None:
        """清理 Plugin 资源

        在 Plugin 被卸载时调用。
        用于关闭连接、释放资源等。
        """
        pass

    # ── 属性 ──────────────────────────────────────────────────────────

    @property
    def name(self) -> str:
        return self.metadata.name

    @property
    def version(self) -> str:
        return self.metadata.version

    @property
    def description(self) -> str:
        return self.metadata.description

    def has_capability(self, capability: str) -> bool:
        """检查是否具备指定能力"""
        from plugin.metadata import PluginCapability
        try:
            cap = PluginCapability(capability)
            return self.capabilities.has(cap)
        except ValueError:
            return False

    def __str__(self) -> str:
        return f"{self.__class__.__name__}({self.name}@{self.version})"
