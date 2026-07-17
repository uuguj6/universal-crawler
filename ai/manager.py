"""ProviderManager — AI Provider 管理器（Stub）"""

from __future__ import annotations

from typing import Optional, Type

from ai.base import BaseProvider
from ai.registry import ProviderRegistry, create_default_registry
from ai.models import ProviderRequest, ProviderResponse
from ai.providers.claude import ClaudeProvider


class ProviderManager:
    def __init__(self, registry: Optional[ProviderRegistry] = None) -> None:
        self._registry = registry or create_default_registry()
        self._instances: dict[str, BaseProvider] = {}

    @property
    def registry(self) -> ProviderRegistry:
        return self._registry

    async def get_provider(self, name: str) -> Optional[BaseProvider]:
        if name in self._instances:
            return self._instances[name]
        cls = self._registry.get(name)
        if cls is None:
            return None
        inst = cls()
        await inst.initialize()
        self._instances[name] = inst
        return inst

    async def execute(self, name: str, request: ProviderRequest) -> ProviderResponse:
        provider = await self.get_provider(name)
        if provider is None:
            return ProviderResponse.failed(f"Provider 未注册: {name}")
        return await provider.execute(request)

    async def shutdown_all(self) -> None:
        for inst in self._instances.values():
            await inst.shutdown()
        self._instances.clear()


def create_default_manager() -> ProviderManager:
    registry = create_default_registry()
    try:
        registry.register(ClaudeProvider)
    except (ValueError, TypeError):
        pass
    return ProviderManager(registry=registry)
