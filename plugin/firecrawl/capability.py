"""FirecrawlCapability — Firecrawl 能力模型"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any


class FirecrawlCapability(str, Enum):
    """Firecrawl 支持的具体能力"""
    WEB_SCRAPE = "web_scrape"
    """单页抓取"""
    WEB_CRAWL = "web_crawl"
    """全站爬取"""
    MAP = "map"
    """站点地图"""
    SEARCH = "search"
    """搜索"""
    LLM_EXTRACT = "llm_extract"
    """LLM 提取"""
    SCREENSHOT = "screenshot"
    """截图"""
    BATCH_SCRAPE = "batch_scrape"
    """批量抓取"""
    JAVASCRIPT_RENDERING = "javascript_rendering"
    """JS 渲染"""


@dataclass
class FirecrawlFeatureSet:
    """Firecrawl 功能特性声明"""
    capabilities: set[FirecrawlCapability] = field(default_factory=set)
    max_pages: int = 100
    supports_proxy: bool = True
    supports_cookies: bool = True
    timeout_seconds: int = 30
    version: str = "1.0.0"

    @classmethod
    def default(cls) -> FirecrawlFeatureSet:
        return cls(
            capabilities={
                FirecrawlCapability.WEB_SCRAPE,
                FirecrawlCapability.WEB_CRAWL,
                FirecrawlCapability.MAP,
                FirecrawlCapability.SEARCH,
            },
        )

    def has(self, cap: FirecrawlCapability) -> bool:
        return cap in self.capabilities
