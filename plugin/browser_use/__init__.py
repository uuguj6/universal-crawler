"""plugin.browser_use — Browser Use Plugin Adapter"""

from plugin.browser_use.plugin import BrowserUsePlugin, BROWSER_USE_CAPABILITIES
from plugin.browser_use.adapter import BrowserUseAdapter, BrowserUseAdapterConfig, AdapterResult
from plugin.browser_use.mapper import BrowserUseMapper
from plugin.browser_use.capability import BrowserUseCapability, BrowserUseFeatureSet, BrowserCompatibility

__all__ = [
    "BrowserUsePlugin", "BROWSER_USE_CAPABILITIES",
    "BrowserUseAdapter", "BrowserUseAdapterConfig", "AdapterResult",
    "BrowserUseMapper",
    "BrowserUseCapability", "BrowserUseFeatureSet", "BrowserCompatibility",
]
