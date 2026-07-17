"""AIOrchestrator — AI 统一协调引擎"""

from __future__ import annotations

from typing import Optional

from ai.orchestrator.models import (
    OrchestratorRequest, OrchestratorResponse, OrchestratorDecision,
    OrchestratorMetadata, OrchestratorStrategyType,
)
from ai.orchestrator.strategy import (
    OrchestratorStrategy, DEFAULT_STRATEGY,
)
from ai.orchestrator.registry import OrchestratorRegistry
from ai.orchestrator.validator import OrchestratorValidator


class AIOrchestrator:
    def __init__(
        self,
        registry: Optional[OrchestratorRegistry] = None,
        validator: Optional[OrchestratorValidator] = None,
    ) -> None:
        self._registry = registry or OrchestratorRegistry()
        self._validator = validator or OrchestratorValidator()

    @property
    def registry(self) -> OrchestratorRegistry:
        return self._registry

    @property
    def validator(self) -> OrchestratorValidator:
        return self._validator

    async def execute(self, request: OrchestratorRequest) -> OrchestratorResponse:
        report = self._validator.validate_request(request)
        if not report:
            return OrchestratorResponse.failed("; ".join(report.errors))

        strategy = self._select_strategy(request)
        provider_name = strategy.select_provider(request)
        template_id = strategy.select_prompt_template(request)

        metadata = OrchestratorMetadata(
            prompt_template_id=template_id,
            provider_name=provider_name,
            strategy=request.strategy,
        )
        request.metadata = metadata

        response = await self._call_provider(request)
        response.metadata = metadata

        validation = self._validator.validate_response(response)
        if not validation:
            return OrchestratorResponse.failed("; ".join(validation.errors))

        return response

    async def decide(
        self,
        query: str,
        context: dict | None = None,
        prompt_template_id: str = "",
    ) -> OrchestratorResponse:
        request = OrchestratorRequest(
            query=query,
            context=context or {},
            prompt_template_id=prompt_template_id,
        )
        return await self.execute(request)

    def _select_strategy(self, request: OrchestratorRequest) -> OrchestratorStrategy:
        strategy = self._registry.get_strategy(request.strategy.value)
        return strategy or DEFAULT_STRATEGY

    async def _call_provider(self, request: OrchestratorRequest) -> OrchestratorResponse:
        return OrchestratorResponse.ok(content="stub response", decision=OrchestratorDecision.CONTINUE)


def create_default_orchestrator() -> AIOrchestrator:
    return AIOrchestrator()
