"""OrchestratorStrategy — Provider 选择策略（Stub）"""

from __future__ import annotations

from abc import ABC, abstractmethod

from ai.orchestrator.models import OrchestratorRequest, OrchestratorStrategyType


class OrchestratorStrategy(ABC):
    type: OrchestratorStrategyType

    @abstractmethod
    def select_provider(self, request: OrchestratorRequest) -> str:
        ...

    def should_use_cache(self, request: OrchestratorRequest) -> bool:
        return False

    def select_prompt_template(self, request: OrchestratorRequest) -> str:
        return request.prompt_template_id or "default"


class CostFirstStrategy(OrchestratorStrategy):
    type = OrchestratorStrategyType.COST_FIRST
    def select_provider(self, request: OrchestratorRequest) -> str:
        return ""


class SpeedFirstStrategy(OrchestratorStrategy):
    type = OrchestratorStrategyType.SPEED_FIRST
    def select_provider(self, request: OrchestratorRequest) -> str:
        return ""


class QualityFirstStrategy(OrchestratorStrategy):
    type = OrchestratorStrategyType.QUALITY_FIRST
    def select_provider(self, request: OrchestratorRequest) -> str:
        return ""


DEFAULT_STRATEGY = SpeedFirstStrategy()
