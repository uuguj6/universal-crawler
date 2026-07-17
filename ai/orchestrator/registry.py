"""OrchestratorRegistry — 协调层注册中心"""

from __future__ import annotations

from typing import Optional

from ai.orchestrator.strategy import (
    OrchestratorStrategy, OrchestratorStrategyType,
    CostFirstStrategy, SpeedFirstStrategy, QualityFirstStrategy,
)


class OrchestratorRegistry:
    def __init__(self) -> None:
        self._strategies: dict[str, OrchestratorStrategy] = {}
        self._register_defaults()

    def _register_defaults(self) -> None:
        for s in [CostFirstStrategy(), SpeedFirstStrategy(), QualityFirstStrategy()]:
            self._strategies[s.type.value] = s

    def get_strategy(self, name: str) -> Optional[OrchestratorStrategy]:
        return self._strategies.get(name)

    def has_strategy(self, name: str) -> bool:
        return name in self._strategies

    def register_strategy(self, strategy: OrchestratorStrategy) -> None:
        self._strategies[strategy.type.value] = strategy

    @property
    def count(self) -> int:
        return len(self._strategies)

    @property
    def names(self) -> list[str]:
        return list(self._strategies.keys())
