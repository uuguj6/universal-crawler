"""ProviderValidator — Provider 请求校验器"""

from __future__ import annotations

from dataclasses import dataclass, field

from ai.models import ProviderRequest


@dataclass
class ProviderValidationReport:
    is_valid: bool
    errors: list[str] = field(default_factory=list)

    def __bool__(self) -> bool:
        return self.is_valid


class ProviderValidator:
    def validate(self, request: ProviderRequest) -> ProviderValidationReport:
        errors = []
        if not request.user_prompt:
            errors.append("user_prompt 不能为空")
        if request.max_tokens <= 0:
            errors.append("max_tokens 必须大于 0")
        if request.temperature < 0 or request.temperature > 2:
            errors.append("temperature 必须在 0-2 之间")
        return ProviderValidationReport(is_valid=len(errors) == 0, errors=errors)
