"""mcp.resources — MCP Resource Framework"""

from mcp.resources.base import BaseResource
from mcp.resources.models import (
    ResourceMetadata, ResourceCapability,
    ResourceRequest, ResourceResponse, ResourceResult,
)
from mcp.resources.registry import ResourceRegistry, create_default_registry
from mcp.resources.manager import ResourceManager
from mcp.resources.validator import ResourceValidator

__all__ = [
    "BaseResource",
    "ResourceMetadata", "ResourceCapability",
    "ResourceRequest", "ResourceResponse", "ResourceResult",
    "ResourceRegistry", "create_default_registry",
    "ResourceManager",
    "ResourceValidator",
]
