"""
plugin.mediacrawler — MediaCrawler Adapter

通过 Plugin SDK 接入 MediaCrawler。
所有适配逻辑在 Adapter 中，不修改 MediaCrawler 源码。

数据流:
    Workflow → PluginSDK → MediaCrawlerPlugin
        → MediaCrawlerAdapter → MediaCrawlerInterface → MediaCrawler
"""

from plugin.mediacrawler.adapter import (
    MediaCrawlerAdapter,
    MediaCrawlerAdapterConfig,
    AdapterResult,
)
from plugin.mediacrawler.mapper import (
    MediaCrawlerMapper,
    MappingReport,
)
from plugin.mediacrawler.plugin import (
    MediaCrawlerPlugin,
    MEDIACRAWLER_CAPABILITIES,
)

__all__ = [
    "MediaCrawlerAdapter",
    "MediaCrawlerAdapterConfig",
    "AdapterResult",
    "MediaCrawlerMapper",
    "MappingReport",
    "MediaCrawlerPlugin",
    "MEDIACRAWLER_CAPABILITIES",
]
