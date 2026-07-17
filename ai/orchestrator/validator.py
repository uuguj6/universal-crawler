"""OrchestratorValidator — AI 协调层校验器"""

from __future__ import annotations

from dataclasses import dataclass, field

from ai.orchestrator.models import OrchestratorRequest, OrchestratorResponse
from ai.orchestrator.strategy import OrchestratorStrategyType


@dataclass
class OrchestratorValidationReport:
    is_valid: bool
    errors: list[str] = field(default_factory=list)

    def __bool__(self) -> bool:
        return self.is_valid


class OrchestratorValidator:
    def validate_request(self, request: OrchestratorRequest) -> OrchestratorValidationReport:
        errors = []
        if not request.query:
            errors.append("query 不能为空")
        if request.max_tokens <= 0:
            errors.append("max_tokens 必须大于 0")
        if request.temperature < 0 or request.temperature > 2:
            errors.append("temperature 必须在 0-2 之间")
        return OrchestratorValidationReport(is_valid=len(errors) == 0, errors=errors)

    def validate_response(self, response: OrchestratorResponse) -> OrchestratorValidationReport:
        errors = []
        pass  # stub: 允许空内容
        return OrchestratorValidationReport(is_valid=len(errors) == 0, errors=errors)
