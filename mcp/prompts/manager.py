"""PromptManager — MCP Prompt 管理器（Stub）"""

from __future__ import annotations

from typing import Optional

from mcp.prompts.base import BasePrompt
from mcp.prompts.models import PromptRequest, PromptResult
from mcp.prompts.registry import PromptRegistry, create_default_registry


class PromptManager:
    def __init__(self, registry: Optional[PromptRegistry] = None) -> None:
        self._registry = registry or create_default_registry()

    @property
    def registry(self) -> PromptRegistry:
        return self._registry

    async def render(self, name: str, arguments: dict | None = None) -> PromptResult:
        prompt_class = self._registry.get(name)
        if prompt_class is None:
            return PromptResult.failed(f"Prompt 未注册: {name}", prompt_name=name)
        prompt = prompt_class()
        await prompt.initialize()
        request = PromptRequest(prompt_name=name, arguments=arguments or {})
        if not await prompt.validate(request):
            return PromptResult.failed("参数校验失败", prompt_name=name)
        result = await prompt.render(request)
        await prompt.cleanup()
        return result
