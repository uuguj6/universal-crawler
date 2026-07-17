"""plugin.crawl4ai — Crawl4AI Plugin Adapter"""

from plugin.crawl4ai.plugin import Crawl4AIPlugin, CRAWL4AI_CAPABILITIES
from plugin.crawl4ai.adapter import Crawl4AIAdapter, Crawl4AIAdapterConfig, AdapterResult
from plugin.crawl4ai.mapper import Crawl4AIMapper
from plugin.crawl4ai.capability import Crawl4AICapability, Crawl4AIFeatureSet, Compatibility

__all__ = [
    "Crawl4AIPlugin", "CRAWL4AI_CAPABILITIES",
    "Crawl4AIAdapter", "Crawl4AIAdapterConfig", "AdapterResult",
    "Crawl4AIMapper",
    "Crawl4AICapability", "Crawl4AIFeatureSet", "Compatibility",
]
