"""plugin.media — Media Processing Plugin Foundation"""

from plugin.media.base import BaseMediaPlugin
from plugin.media.models import (
    MediaType, MediaCapability, MediaCapabilitySet,
    MediaRequest, MediaResponse, MediaResult,
    MediaMetadata,
)
from plugin.media.registry import MediaRegistry, create_default_registry
from plugin.media.validator import MediaValidator

__all__ = [
    "BaseMediaPlugin",
    "MediaType", "MediaCapability", "MediaCapabilitySet",
    "MediaRequest", "MediaResponse", "MediaResult",
    "MediaMetadata",
    "MediaRegistry", "create_default_registry",
    "MediaValidator",
]
