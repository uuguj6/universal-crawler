"""Crawl4AIPlugin — Crawl4AI Plugin 封装"""

from __future__ import annotations

from typing import Optional

from plugin.base import BasePlugin
from plugin.metadata import PluginMetadata, PluginCapability, PluginCapabilitySet
from plugin.context import PluginContext
from plugin.result import PluginResult
from plugin.crawl4ai.adapter import Crawl4AIAdapter, Crawl4AIAdapterConfig, AdapterResult


CRAWL4AI_CAPABILITIES = PluginCapabilitySet({
    PluginCapability.CRAWLER,
    PluginCapability.PARSER,
    PluginCapability.DOWNLOADER,
})


class Crawl4AIPlugin(BasePlugin):
    metadata = PluginMetadata(
        name="crawl4ai",
        version="1.0.0",
        author="universal_crawler",
        description="Crawl4AI 智能网页爬取插件",
        capabilities=CRAWL4AI_CAPABILITIES,
    )
    capabilities = CRAWL4AI_CAPABILITIES

    def __init__(self) -> None:
        super().__init__()
        self._adapter: Optional[Crawl4AIAdapter] = None

    async def initialize(self) -> None:
        self._adapter = Crawl4AIAdapter()

    async def execute(self, context: PluginContext) -> PluginResult:
        if self._adapter is None:
            return PluginResult.failed("Crawl4AI 未初始化")
        result = await self._adapter.execute(context)
        if result.plugin_result:
            return result.plugin_result
        return PluginResult.failed(error=result.error or "Crawl4AI 执行失败")
