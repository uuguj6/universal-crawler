"""BaseProvider — AI Provider 抽象基类"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Optional

from ai.models import (
    AIProviderCapability, CapabilitySet,
    ProviderRequest, ProviderResponse, ProviderStatus,
)


class BaseProvider(ABC):
    """AI Provider 抽象基类"""

    name: str = ""
    model: str = ""
    capabilities: CapabilitySet = CapabilitySet()
    status: ProviderStatus = ProviderStatus.UNAVAILABLE

    @abstractmethod
    async def execute(self, request: ProviderRequest) -> ProviderResponse:
        ...

    async def initialize(self) -> None:
        self.status = ProviderStatus.READY

    async def validate(self) -> bool:
        return True

    async def health_check(self) -> bool:
        return self.status == ProviderStatus.READY

    async def shutdown(self) -> None:
        self.status = ProviderStatus.UNAVAILABLE

    def has_capability(self, cap: str) -> bool:
        try:
            return self.capabilities.has(AIProviderCapability(cap))
        except ValueError:
            return False

    @property
    def is_ready(self) -> bool:
        return self.status == ProviderStatus.READY

    def __str__(self) -> str:
        return f"{self.__class__.__name__}({self.name})"
