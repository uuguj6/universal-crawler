"""ProviderRegistry — AI Provider 注册中心"""

from __future__ import annotations

from typing import Optional, Type

from ai.base import BaseProvider
from ai.models import AIProviderCapability


class ProviderRegistry:
    def __init__(self) -> None:
        self._providers: dict[str, Type[BaseProvider]] = {}

    def register(self, provider_class: Type[BaseProvider]) -> None:
        if not (isinstance(provider_class, type) and issubclass(provider_class, BaseProvider)):
            raise TypeError(f"必须是 BaseProvider 子类: {provider_class}")
        name = provider_class.name
        if not name:
            raise ValueError("Provider 必须有名称")
        if name in self._providers:
            raise ValueError(f"Provider 已注册: {name}")
        self._providers[name] = provider_class

    def get(self, name: str) -> Optional[Type[BaseProvider]]:
        return self._providers.get(name)

    def has(self, name: str) -> bool:
        return name in self._providers

    def unregister(self, name: str) -> None:
        self._providers.pop(name, None)

    def list_by_capability(self, cap: AIProviderCapability) -> list[Type[BaseProvider]]:
        return [c for c in self._providers.values() if c.capabilities.has(cap)]

    @property
    def count(self) -> int:
        return len(self._providers)

    @property
    def names(self) -> list[str]:
        return list(self._providers.keys())


def create_default_registry() -> ProviderRegistry:
    return ProviderRegistry()
