"""BasePrompt — MCP Prompt 抽象基类"""

from __future__ import annotations

from abc import ABC, abstractmethod

from mcp.prompts.models import PromptMetadata, PromptRequest, PromptResult


class BasePrompt(ABC):
    metadata: PromptMetadata = PromptMetadata()

    async def initialize(self) -> None:
        pass

    async def validate(self, request: PromptRequest) -> bool:
        return request.is_valid

    @abstractmethod
    async def render(self, request: PromptRequest) -> PromptResult:
        ...

    async def describe(self) -> PromptMetadata:
        return self.metadata

    async def cleanup(self) -> None:
        pass

    @property
    def name(self) -> str:
        return self.metadata.name

    @property
    def capability(self) -> PromptCapability:
        return self.metadata.capability
