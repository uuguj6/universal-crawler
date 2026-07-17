"""BaseTool — MCP Tool 抽象基类"""

from __future__ import annotations

from abc import ABC, abstractmethod

from mcp.tools.models import ToolMetadata, ToolRequest, ToolResult


class BaseTool(ABC):
    metadata: ToolMetadata = ToolMetadata()

    async def initialize(self) -> None:
        pass

    async def validate(self, request: ToolRequest) -> bool:
        return request.is_valid

    @abstractmethod
    async def execute(self, request: ToolRequest) -> ToolResult:
        ...

    async def cleanup(self) -> None:
        pass

    @property
    def name(self) -> str:
        return self.metadata.name

    @property
    def description(self) -> str:
        return self.metadata.description

    @property
    def capability(self) -> ToolCapability:
        return self.metadata.capability
