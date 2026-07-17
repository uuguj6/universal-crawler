"""BaseMediaPlugin — 媒体处理插件抽象基类"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import field

from plugin.media.models import (
    MediaType, MediaCapability, MediaCapabilitySet,
    MediaRequest, MediaResult,
)


class BaseMediaPlugin(ABC):
    name: str = ""
    description: str = ""
    supported_types: list[MediaType] = field(default_factory=list)
    capabilities: MediaCapabilitySet = MediaCapabilitySet()

    async def initialize(self) -> None:
        pass

    async def validate(self, request: MediaRequest) -> bool:
        return request.is_valid

    @abstractmethod
    async def inspect(self, request: MediaRequest) -> MediaResult:
        ...

    async def extract(self, request: MediaRequest) -> MediaResult:
        return await self.inspect(request)

    async def transform(self, request: MediaRequest) -> MediaResult:
        return await self.inspect(request)

    async def cleanup(self) -> None:
        pass

    def supports_type(self, mtype: MediaType) -> bool:
        return mtype in self.supported_types

    def has_capability(self, cap: str) -> bool:
        try:
            return self.capabilities.has(MediaCapability(cap))
        except ValueError:
            return False
