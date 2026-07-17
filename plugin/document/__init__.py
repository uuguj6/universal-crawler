"""plugin.document — Document Plugin Foundation"""

from plugin.document.base import BaseDocumentPlugin
from plugin.document.models import (
    DocumentType, DocumentCapability, DocumentCapabilitySet,
    DocumentRequest, DocumentResponse, DocumentResult,
    DocumentMetadata,
)
from plugin.document.registry import DocumentRegistry, create_default_registry
from plugin.document.validator import DocumentValidator

__all__ = [
    "BaseDocumentPlugin",
    "DocumentType", "DocumentCapability", "DocumentCapabilitySet",
    "DocumentRequest", "DocumentResponse", "DocumentResult",
    "DocumentMetadata",
    "DocumentRegistry", "create_default_registry",
    "DocumentValidator",
]
