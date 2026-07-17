"""ai — AI Provider Framework"""

from ai.models import (
    AIProviderCapability, CapabilitySet,
    ProviderRequest, ProviderResponse, ProviderUsage,
    ProviderStatus,
)
from ai.base import BaseProvider
from ai.registry import ProviderRegistry, create_default_registry
from ai.manager import ProviderManager, create_default_manager
from ai.validator import ProviderValidator
from ai.providers.claude import ClaudeProvider
from ai.templates import register_default_templates

__all__ = [
    "AIProviderCapability", "CapabilitySet",
    "ProviderRequest", "ProviderResponse", "ProviderUsage",
    "ProviderStatus",
    "BaseProvider",
    "ProviderRegistry", "create_default_registry",
    "ProviderManager", "create_default_manager",
    "ProviderValidator",
    "ClaudeProvider",
    "register_default_templates",
]
