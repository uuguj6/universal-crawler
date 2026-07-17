"""plugin.api — API Plugin Foundation"""

from plugin.api.base import BaseAPIPlugin
from plugin.api.models import (
    APICapability, APICapabilitySet,
    APIRequest, APIResponse, APIResult,
    APIAuth, APIProtocol,
)
from plugin.api.registry import APIRegistry, create_default_registry
from plugin.api.adapter import APIAdapter

__all__ = [
    "BaseAPIPlugin",
    "APICapability", "APICapabilitySet",
    "APIRequest", "APIResponse", "APIResult",
    "APIAuth", "APIProtocol",
    "APIRegistry", "create_default_registry",
    "APIAdapter",
]
