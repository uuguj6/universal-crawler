"""BrowserUsePlugin — Browser Use Plugin 封装"""

from __future__ import annotations

from typing import Optional

from plugin.base import BasePlugin
from plugin.metadata import PluginMetadata, PluginCapability, PluginCapabilitySet
from plugin.context import PluginContext
from plugin.result import PluginResult
from plugin.browser_use.adapter import BrowserUseAdapter, BrowserUseAdapterConfig, AdapterResult


BROWSER_USE_CAPABILITIES = PluginCapabilitySet({
    PluginCapability.CRAWLER,
    PluginCapability.ANALYZER,
    PluginCapability.RESOURCE,
})


class BrowserUsePlugin(BasePlugin):
    metadata = PluginMetadata(
        name="browser_use",
        version="1.0.0",
        author="universal_crawler",
        description="Browser Use 浏览器自动化插件",
        capabilities=BROWSER_USE_CAPABILITIES,
    )
    capabilities = BROWSER_USE_CAPABILITIES

    def __init__(self) -> None:
        super().__init__()
        self._adapter: Optional[BrowserUseAdapter] = None

    async def initialize(self) -> None:
        self._adapter = BrowserUseAdapter()

    async def execute(self, context: PluginContext) -> PluginResult:
        if self._adapter is None:
            return PluginResult.failed("Browser Use 未初始化")
        result = await self._adapter.execute(context)
        if result.plugin_result:
            return result.plugin_result
        return PluginResult.failed(error=result.error or "Browser Use 执行失败")
