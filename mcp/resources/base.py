"""BaseResource — MCP Resource 抽象基类"""

from __future__ import annotations

from abc import ABC, abstractmethod

from mcp.resources.models import ResourceMetadata, ResourceRequest, ResourceResult


class BaseResource(ABC):
    metadata: ResourceMetadata = ResourceMetadata()

    async def initialize(self) -> None:
        pass

    async def validate(self, request: ResourceRequest) -> bool:
        return request.is_valid

    @abstractmethod
    async def read(self, request: ResourceRequest) -> ResourceResult:
        ...

    async def list(self, request: ResourceRequest) -> ResourceResult:
        return await self.read(request)

    async def cleanup(self) -> None:
        pass

    @property
    def name(self) -> str:
        return self.metadata.name

    @property
    def uri_pattern(self) -> str:
        return self.metadata.uri_pattern

    @property
    def capability(self) -> ResourceCapability:
        return self.metadata.capability
