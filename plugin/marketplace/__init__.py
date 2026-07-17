"""plugin.marketplace — Plugin Marketplace & Discovery Framework"""

from plugin.marketplace.models import (
    PluginManifest,
    DependencySpec, DependencySet,
    DiscoveryResult, DiscoverySource,
)
from plugin.marketplace.manager import MarketplaceManager, create_default_manager
from plugin.marketplace.discovery import PluginDiscovery
from plugin.marketplace.validator import MarketplaceValidator

__all__ = [
    "PluginManifest",
    "DependencySpec", "DependencySet",
    "DiscoveryResult", "DiscoverySource",
    "MarketplaceManager", "create_default_manager",
    "PluginDiscovery",
    "MarketplaceValidator",
]
