"""BaseDocumentPlugin — 文档处理插件抽象基类"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import field
from typing import Optional

from plugin.document.models import (
    DocumentType, DocumentCapability, DocumentCapabilitySet,
    DocumentRequest, DocumentResult,
)


class BaseDocumentPlugin(ABC):
    name: str = ""
    description: str = ""
    supported_types: list[DocumentType] = field(default_factory=list)
    capabilities: DocumentCapabilitySet = DocumentCapabilitySet()

    async def initialize(self) -> None:
        pass

    async def validate(self, request: DocumentRequest) -> bool:
        return request.is_valid

    @abstractmethod
    async def load(self, request: DocumentRequest) -> DocumentResult:
        ...

    async def parse(self, request: DocumentRequest) -> DocumentResult:
        return await self.load(request)

    async def extract(self, request: DocumentRequest) -> DocumentResult:
        return await self.load(request)

    async def cleanup(self) -> None:
        pass

    def supports_type(self, doc_type: DocumentType) -> bool:
        return doc_type in self.supported_types

    def has_capability(self, cap: str) -> bool:
        try:
            return self.capabilities.has(DocumentCapability(cap))
        except ValueError:
            return False
