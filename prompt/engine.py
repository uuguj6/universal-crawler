"""PromptEngine — 统一 Prompt 引擎"""

from __future__ import annotations

from typing import Optional

from prompt.models import PromptTemplate, PromptRequest, PromptResponse
from prompt.renderer import PromptRenderer
from prompt.registry import PromptRegistry, create_default_registry
from prompt.validator import PromptValidator


class PromptEngine:
    def __init__(
        self,
        registry: Optional[PromptRegistry] = None,
        renderer: Optional[PromptRenderer] = None,
        validator: Optional[PromptValidator] = None,
    ) -> None:
        self._registry = registry or create_default_registry()
        self._renderer = renderer or PromptRenderer()
        self._validator = validator or PromptValidator()

    @property
    def registry(self) -> PromptRegistry:
        return self._registry

    @property
    def renderer(self) -> PromptRenderer:
        return self._renderer

    @property
    def validator(self) -> PromptValidator:
        return self._validator

    async def execute(self, request: PromptRequest) -> PromptResponse:
        template = self._registry.get(request.template_id)
        if template is None:
            return PromptResponse.failed(f"Template 未注册: {request.template_id}")
        return self._renderer.render(template, request.variables)

    async def render(self, template_id: str, variables: dict[str, str]) -> PromptResponse:
        return await self.execute(PromptRequest(template_id=template_id, variables=variables))

    def register_template(self, template: PromptTemplate) -> None:
        self._registry.register(template)


def create_default_prompt_engine() -> PromptEngine:
    return PromptEngine()
