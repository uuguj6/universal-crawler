"""DocumentRegistry — 文档处理插件注册中心"""

from __future__ import annotations

from typing import Optional, Type

from plugin.document.base import BaseDocumentPlugin
from plugin.document.models import DocumentType, DocumentCapability


class DocumentRegistry:
    def __init__(self) -> None:
        self._plugins: dict[str, Type[BaseDocumentPlugin]] = {}

    def register(self, plugin_class: Type[BaseDocumentPlugin]) -> None:
        if not (isinstance(plugin_class, type) and issubclass(plugin_class, BaseDocumentPlugin)):
            raise TypeError("必须是 BaseDocumentPlugin 子类")
        name = plugin_class.name
        if not name:
            raise ValueError("Document Plugin 必须有名称")
        if name in self._plugins:
            raise ValueError(f"Document Plugin 已注册: {name}")
        self._plugins[name] = plugin_class

    def get(self, name: str) -> Optional[Type[BaseDocumentPlugin]]:
        return self._plugins.get(name)

    def has(self, name: str) -> bool:
        return name in self._plugins

    def list_by_type(self, doc_type: DocumentType) -> list[Type[BaseDocumentPlugin]]:
        return [c for c in self._plugins.values() if doc_type in c.supported_types]

    def list_by_capability(self, cap: DocumentCapability) -> list[Type[BaseDocumentPlugin]]:
        return [c for c in self._plugins.values() if c.capabilities.has(cap)]

    @property
    def count(self) -> int:
        return len(self._plugins)

    @property
    def names(self) -> list[str]:
        return list(self._plugins.keys())

    def clear(self) -> None:
        self._plugins.clear()


def create_default_registry() -> DocumentRegistry:
    return DocumentRegistry()
