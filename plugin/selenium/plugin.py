"""SeleniumPlugin — Selenium Plugin 封装"""

from __future__ import annotations

from typing import Optional

from plugin.base import BasePlugin
from plugin.metadata import PluginMetadata, PluginCapability, PluginCapabilitySet
from plugin.context import PluginContext
from plugin.result import PluginResult
from plugin.selenium.adapter import SeleniumAdapter, SeleniumAdapterConfig, AdapterResult


SELENIUM_CAPABILITIES = PluginCapabilitySet({
    PluginCapability.CRAWLER,
    PluginCapability.PARSER,
    PluginCapability.ANALYZER,
    PluginCapability.RESOURCE,
})


class SeleniumPlugin(BasePlugin):
    metadata = PluginMetadata(
        name="selenium",
        version="1.0.0",
        author="universal_crawler",
        description="Selenium 浏览器自动化插件",
        capabilities=SELENIUM_CAPABILITIES,
    )
    capabilities = SELENIUM_CAPABILITIES

    def __init__(self) -> None:
        super().__init__()
        self._adapter: Optional[SeleniumAdapter] = None

    async def initialize(self) -> None:
        self._adapter = SeleniumAdapter()

    async def execute(self, context: PluginContext) -> PluginResult:
        if self._adapter is None:
            return PluginResult.failed("Selenium 未初始化")
        result = await self._adapter.execute(context)
        if result.plugin_result:
            return result.plugin_result
        return PluginResult.failed(error=result.error or "Selenium 执行失败")
