"""RecoveryEngine — 统一恢复引擎"""

from __future__ import annotations

from datetime import datetime
from typing import Optional

from recovery.models import (
    RecoveryAction, RecoveryStatus,
    RecoveryRequest, RecoveryResult, RecoveryContext,
    RecoveryHistoryEntry,
)
from recovery.strategy import RecoveryStrategy, DEFAULT_STRATEGIES
from recovery.retry import RetryEngine, create_default_retry_engine
from recovery.registry import RecoveryRegistry
from recovery.validator import RecoveryValidator


class RecoveryEngine:
    def __init__(
        self,
        registry: Optional[RecoveryRegistry] = None,
        retry_engine: Optional[RetryEngine] = None,
        validator: Optional[RecoveryValidator] = None,
    ) -> None:
        self._registry = registry or RecoveryRegistry()
        self._retry = retry_engine or create_default_retry_engine()
        self._validator = validator or RecoveryValidator()
        self._registry.register_defaults()

    @property
    def registry(self) -> RecoveryRegistry:
        return self._registry

    @property
    def retry(self) -> RetryEngine:
        return self._retry

    @property
    def validator(self) -> RecoveryValidator:
        return self._validator

    async def recover(self, request: RecoveryRequest) -> RecoveryResult:
        start = datetime.now()
        report = self._validator.validate_request(request)
        if not report:
            return RecoveryResult.stop("; ".join(report.errors))

        ctx = RecoveryContext(request=request, started_at=start)

        for strategy in self._registry.names:
            s = self._registry.get(strategy)
            if s is None or not s.can_handle(request):
                continue
            result = await s.recover(request)
            entry = RecoveryHistoryEntry(
                action=result.action,
                status=RecoveryStatus.EVALUATING,
                timestamp=datetime.now(),
                retry_count=result.retry_count,
                decision=s.name,
            )
            ctx.history.append(entry)
            result.history = ctx.history
            result.duration_ms = (datetime.now() - start).total_seconds() * 1000
            return result

        return RecoveryResult.stop(error="无可用恢复策略")

    async def evaluate(
        self,
        error: str,
        workflow_id: str = "",
        current_state: str = "",
        site_name: str = "",
        retry_count: int = 0,
    ) -> RecoveryResult:
        request = RecoveryRequest(
            error=error,
            workflow_id=workflow_id,
            current_state=current_state,
            site_name=site_name,
            retry_count=retry_count,
        )
        return await self.recover(request)


def create_default_engine() -> RecoveryEngine:
    return RecoveryEngine()
