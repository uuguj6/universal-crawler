"""RecoveryValidator — 恢复请求校验器"""

from __future__ import annotations

from dataclasses import dataclass, field

from recovery.models import RecoveryRequest, RetryPolicy


@dataclass
class RecoveryValidationReport:
    is_valid: bool
    errors: list[str] = field(default_factory=list)

    def __bool__(self) -> bool:
        return self.is_valid


class RecoveryValidator:
    def validate_request(self, request: RecoveryRequest) -> RecoveryValidationReport:
        errors = []
        if not request.error:
            errors.append("error 不能为空")
        if not request.workflow_id:
            errors.append("workflow_id 不能为空")
        return RecoveryValidationReport(is_valid=len(errors) == 0, errors=errors)

    def validate_policy(self, policy: RetryPolicy) -> RecoveryValidationReport:
        errors = []
        if policy.max_retries <= 0:
            errors.append("max_retries 必须大于 0")
        if policy.retry_interval_ms < 0:
            errors.append("retry_interval_ms 不能为负数")
        return RecoveryValidationReport(is_valid=len(errors) == 0, errors=errors)
