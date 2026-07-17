"""RetryEngine — 重试引擎（Stub）"""

from __future__ import annotations

from recovery.models import RetryPolicy, RecoveryResult


class RetryEngine:
    def __init__(self, policy: RetryPolicy | None = None) -> None:
        self._policy = policy or RetryPolicy()

    @property
    def policy(self) -> RetryPolicy:
        return self._policy

    def should_retry(self, error: str, retry_count: int) -> bool:
        if retry_count >= self._policy.max_retries:
            return False
        if not self._policy.retry_on_error and error:
            return False
        return True

    def calculate_delay(self, retry_count: int) -> float:
        delay = self._policy.retry_interval_ms * (self._policy.backoff_multiplier ** retry_count)
        return min(delay, self._policy.max_total_duration_ms)


def create_default_retry_engine() -> RetryEngine:
    return RetryEngine()
