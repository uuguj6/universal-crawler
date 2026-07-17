"""Crawl4AICapability — Crawl4AI 能力与兼容性模型"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any


class Crawl4AICapability(str, Enum):
    """Crawl4AI 支持的具体能力"""
    ASYNC_CRAWL = "async_crawl"
    STRATEGY_CRAWL = "strategy_crawl"
    CACHE_AWARE = "cache_aware"
    SSL_COMPATIBLE = "ssl_compatible"
    PROXY_SUPPORT = "proxy_support"
    CUSTOM_HEADERS = "custom_headers"
    USER_AGENT_ROTATION = "user_agent_rotation"
    DEPTH_CRAWL = "depth_crawl"
    URL_FILTER = "url_filter"
    EXTRACTION_STRATEGY = "extraction_strategy"


@dataclass
class Compatibility:
    """Crawl4AI 与系统各组件的兼容性声明"""
    workflow_compatible: bool = True
    execution_compatible: bool = True
    resource_pipeline_compatible: bool = False
    export_compatible: bool = True
    understanding_compatible: bool = False
    notes: str = ""

    @classmethod
    def default(cls) -> Compatibility:
        return cls(
            workflow_compatible=True,
            execution_compatible=True,
            resource_pipeline_compatible=False,
            export_compatible=True,
            understanding_compatible=False,
            notes="Crawl4AI 主要处理网页数据采集，不直接参与页面理解和资源管线",
        )


@dataclass
class Crawl4AIFeatureSet:
    """Crawl4AI 功能特性声明"""
    capabilities: set[Crawl4AICapability] = field(default_factory=set)
    max_depth: int = 3
    timeout_seconds: int = 30
    version: str = "0.4.0"
    compatibility: Compatibility = field(default_factory=Compatibility.default)

    @classmethod
    def default(cls) -> Crawl4AIFeatureSet:
        return cls(
            capabilities={
                Crawl4AICapability.ASYNC_CRAWL,
                Crawl4AICapability.CACHE_AWARE,
                Crawl4AICapability.SSL_COMPATIBLE,
                Crawl4AICapability.PROXY_SUPPORT,
                Crawl4AICapability.CUSTOM_HEADERS,
                Crawl4AICapability.USER_AGENT_ROTATION,
                Crawl4AICapability.URL_FILTER,
            },
        )

    def has(self, cap: Crawl4AICapability) -> bool:
        return cap in self.capabilities
