"""plugin.playwright — Playwright Plugin Adapter"""

from plugin.playwright.plugin import PlaywrightPlugin, PLAYWRIGHT_CAPABILITIES
from plugin.playwright.adapter import PlaywrightAdapter, PlaywrightAdapterConfig, AdapterResult
from plugin.playwright.mapper import PlaywrightMapper
from plugin.playwright.capability import PlaywrightCapability, PlaywrightFeatureSet

__all__ = [
    "PlaywrightPlugin", "PLAYWRIGHT_CAPABILITIES",
    "PlaywrightAdapter", "PlaywrightAdapterConfig", "AdapterResult",
    "PlaywrightMapper",
    "PlaywrightCapability", "PlaywrightFeatureSet",
]
