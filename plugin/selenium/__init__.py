"""plugin.selenium — Selenium Plugin Adapter"""

from plugin.selenium.plugin import SeleniumPlugin, SELENIUM_CAPABILITIES
from plugin.selenium.adapter import SeleniumAdapter, SeleniumAdapterConfig, AdapterResult
from plugin.selenium.mapper import SeleniumMapper
from plugin.selenium.capability import SeleniumCapability, SeleniumFeatureSet, SeleniumCompatibility

__all__ = [
    "SeleniumPlugin", "SELENIUM_CAPABILITIES",
    "SeleniumAdapter", "SeleniumAdapterConfig", "AdapterResult",
    "SeleniumMapper",
    "SeleniumCapability", "SeleniumFeatureSet", "SeleniumCompatibility",
]
