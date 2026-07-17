"""RuntimeValidator — Plugin Runtime 校验器"""

from __future__ import annotations

from dataclasses import dataclass, field

from plugin.runtime.models import RuntimeState, RuntimeContext


@dataclass
class RuntimeValidationReport:
    is_valid: bool
    errors: list[str] = field(default_factory=list)

    def __bool__(self) -> bool:
        return self.is_valid


class RuntimeValidator:
    def validate_state_transition(self, current: RuntimeState, target: RuntimeState) -> RuntimeValidationReport:
        errors = []
        valid_transitions = {
            RuntimeState.DISCOVERED: {RuntimeState.VALIDATED, RuntimeState.FAILED},
            RuntimeState.VALIDATED: {RuntimeState.LOADED, RuntimeState.FAILED},
            RuntimeState.LOADED: {RuntimeState.INITIALIZED, RuntimeState.FAILED},
            RuntimeState.INITIALIZED: {RuntimeState.READY, RuntimeState.FAILED},
            RuntimeState.READY: {RuntimeState.EXECUTING, RuntimeState.CLEANED_UP, RuntimeState.FAILED},
            RuntimeState.EXECUTING: {RuntimeState.COMPLETED, RuntimeState.FAILED, RuntimeState.ERROR},
            RuntimeState.COMPLETED: {RuntimeState.CLEANED_UP, RuntimeState.FAILED},
            RuntimeState.CLEANED_UP: {RuntimeState.UNLOADED, RuntimeState.FAILED},
            RuntimeState.UNLOADED: set(),
            RuntimeState.FAILED: {RuntimeState.UNLOADED},
            RuntimeState.ERROR: {RuntimeState.FAILED, RuntimeState.CLEANED_UP},
        }
        allowed = valid_transitions.get(current, set())
        if target not in allowed:
            errors.append(f"非法状态转换: {current.value} → {target.value}")
        return RuntimeValidationReport(is_valid=len(errors) == 0, errors=errors)

    def validate_context(self, context: RuntimeContext) -> RuntimeValidationReport:
        errors = []
        if not context.plugin_name:
            errors.append("plugin_name 不能为空")
        return RuntimeValidationReport(is_valid=len(errors) == 0, errors=errors)
