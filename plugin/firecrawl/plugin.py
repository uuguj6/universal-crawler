"""FirecrawlPlugin — Firecrawl Plugin 封装"""

from __future__ import annotations

from typing import Optional

from plugin.base import BasePlugin
from plugin.metadata import PluginMetadata, PluginCapability, PluginCapabilitySet
from plugin.context import PluginContext
from plugin.result import PluginResult
from plugin.firecrawl.adapter import FirecrawlAdapter, FirecrawlAdapterConfig, AdapterResult
from plugin.firecrawl.capability import FirecrawlCapability, FirecrawlFeatureSet


FIRECRAWL_CAPABILITIES = PluginCapabilitySet({
    PluginCapability.CRAWLER,
    PluginCapability.PARSER,
    PluginCapability.ANALYZER,
    PluginCapability.DOWNLOADER,
})


class FirecrawlPlugin(BasePlugin):
    metadata = PluginMetadata(
        name="firecrawl",
        version="1.0.0",
        author="universal_crawler",
        description="Firecrawl 网页抓取插件",
        capabilities=FIRECRAWL_CAPABILITIES,
    )
    capabilities = FIRECRAWL_CAPABILITIES

    def __init__(self) -> None:
        super().__init__()
        self._adapter: Optional[FirecrawlAdapter] = None

    async def initialize(self) -> None:
        self._adapter = FirecrawlAdapter()

    async def execute(self, context: PluginContext) -> PluginResult:
        if self._adapter is None:
            return PluginResult.failed("Firecrawl 未初始化")
        result = await self._adapter.execute(context)
        if result.plugin_result:
            return result.plugin_result
        return PluginResult.failed(error=result.error or "Firecrawl 执行失败")
