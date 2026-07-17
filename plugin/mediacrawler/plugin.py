"""
MediaCrawlerPlugin — MediaCrawler 的 Plugin 封装

通过 Plugin SDK 将 MediaCrawler 暴露为系统可用的 Plugin。
Workflow 通过 Plugin SDK 调用此 Plugin，不直接调用 MediaCrawler。
"""

from __future__ import annotations

from typing import Optional

from plugin.base import BasePlugin
from plugin.metadata import (
    PluginMetadata,
    PluginCapability,
    PluginCapabilitySet,
)
from plugin.context import PluginContext
from plugin.result import PluginResult
from plugin.mediacrawler.adapter import (
    MediaCrawlerAdapter,
    MediaCrawlerAdapterConfig,
    AdapterResult,
)


# MediaCrawler 支持的能力声明
MEDIACRAWLER_CAPABILITIES = PluginCapabilitySet({
    PluginCapability.CRAWLER,
    PluginCapability.DOWNLOADER,
    PluginCapability.PARSER,
})


class MediaCrawlerPlugin(BasePlugin):
    """MediaCrawler Plugin

    通过 Plugin SDK 接入 MediaCrawler。
    Workflow 通过此 Plugin 使用 MediaCrawler 的采集能力。

    声明的能力:
        - crawler: 网页采集
        - downloader: 资源下载
        - parser: 数据解析

    Usage:
        registry = PluginRegistry()
        registry.register(MediaCrawlerPlugin)

        mgr = PluginManager(registry=registry)
        result = await mgr.execute("mediacrawler", context)
    """

    metadata = PluginMetadata(
        name="mediacrawler",
        version="2.0.0",
        author="universal_crawler",
        description="MediaCrawler 采集插件 — 静态页面引擎（requests+BS4）+ 字段提取引擎",
        capabilities=MEDIACRAWLER_CAPABILITIES,
    )
    capabilities = MEDIACRAWLER_CAPABILITIES

    def __init__(self) -> None:
        super().__init__()
        self._adapter: Optional[MediaCrawlerAdapter] = None

    async def initialize(self) -> None:
        """初始化 Adapter"""
        self._adapter = MediaCrawlerAdapter()

    async def execute(self, context: PluginContext) -> PluginResult:
        """通过 Adapter 执行 MediaCrawler 采集

        Args:
            context: Plugin 运行上下文

        Returns:
            PluginResult 对象
        """
        if self._adapter is None:
            return PluginResult.failed("MediaCrawler 未初始化")

        result = await self._adapter.execute(context)

        if result.plugin_result:
            return result.plugin_result

        return PluginResult.failed(
            error=result.error or "MediaCrawler 执行失败"
        )
