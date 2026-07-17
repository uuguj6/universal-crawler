"""Orchestrator Models — AI 协调层数据模型"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Optional


class OrchestratorStrategyType(str, Enum):
    COST_FIRST = "cost_first"
    SPEED_FIRST = "speed_first"
    QUALITY_FIRST = "quality_first"
    LOCAL_FIRST = "local_first"
    MANUAL = "manual"


class OrchestratorDecision(str, Enum):
    CONTINUE = "continue"
    RETRY = "retry"
    REPAIR = "repair"
    REANALYZE = "reanalyze"
    ASK_USER = "ask_user"
    STOP = "stop"


@dataclass
class OrchestratorMetadata:
    prompt_template_id: str = ""
    provider_name: str = ""
    strategy: OrchestratorStrategyType = OrchestratorStrategyType.SPEED_FIRST
    duration_ms: float = 0.0
    prompt_tokens: int = 0
    completion_tokens: int = 0
    confidence: float = 0.0
    error: str = ""


@dataclass
class OrchestratorRequest:
    query: str = ""
    context: dict[str, Any] = field(default_factory=dict)
    prompt_template_id: str = ""
    provider_name: str = ""
    strategy: OrchestratorStrategyType = OrchestratorStrategyType.SPEED_FIRST
    max_tokens: int = 4096
    temperature: float = 0.7
    metadata: OrchestratorMetadata = field(default_factory=OrchestratorMetadata)

    @property
    def is_valid(self) -> bool:
        return bool(self.query)


@dataclass
class OrchestratorResponse:
    decision: OrchestratorDecision = OrchestratorDecision.CONTINUE
    content: str = ""
    confidence: float = 0.0
    structured: dict[str, Any] = field(default_factory=dict)
    success: bool = False
    error: str = ""
    metadata: OrchestratorMetadata = field(default_factory=OrchestratorMetadata)

    @classmethod
    def ok(cls, content: str, decision: OrchestratorDecision = OrchestratorDecision.CONTINUE) -> OrchestratorResponse:
        return cls(success=True, content=content, decision=decision)

    @classmethod
    def failed(cls, error: str) -> OrchestratorResponse:
        return cls(success=False, error=error, decision=OrchestratorDecision.STOP)

    def __bool__(self) -> bool:
        return self.success
