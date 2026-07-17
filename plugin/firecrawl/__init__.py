"""plugin.firecrawl — Firecrawl Plugin Adapter"""

from plugin.firecrawl.plugin import FirecrawlPlugin, FIRECRAWL_CAPABILITIES
from plugin.firecrawl.adapter import FirecrawlAdapter, FirecrawlAdapterConfig, AdapterResult
from plugin.firecrawl.mapper import FirecrawlMapper
from plugin.firecrawl.capability import FirecrawlCapability, FirecrawlFeatureSet

__all__ = [
    "FirecrawlPlugin", "FIRECRAWL_CAPABILITIES",
    "FirecrawlAdapter", "FirecrawlAdapterConfig", "AdapterResult",
    "FirecrawlMapper",
    "FirecrawlCapability", "FirecrawlFeatureSet",
]
