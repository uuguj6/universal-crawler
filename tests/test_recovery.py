"""Tests for recovery/ — Recovery Engine"""

import asyncio
import pytest

from recovery.models import (
    RecoveryAction, RecoveryStatus,
    RetryPolicy, RecoveryRequest, RecoveryResult,
)
from recovery.strategy import (
    RecoveryStrategy, RetryStepStrategy, ReanalyzeStrategy,
    RebuildSelectorStrategy, AskUserStrategy, StopWorkflowStrategy,
)
from recovery.retry import RetryEngine
from recovery.registry import RecoveryRegistry
from recovery.validator import RecoveryValidator
from recovery.engine import RecoveryEngine, create_default_engine


class TestRecoveryAction:
    def test_all_actions(self) -> None:
        expected = {"retry_step", "reanalyze_page", "rebuild_selector",
                     "reload_context", "switch_plugin", "ask_user", "stop_workflow"}
        assert {a.value for a in RecoveryAction} == expected


class TestRetryPolicy:
    def test_default(self) -> None:
        p = RetryPolicy()
        assert p.max_retries == 3
        assert p.is_valid is True

    def test_invalid(self) -> None:
        p = RetryPolicy(max_retries=0)
        assert p.is_valid is False


class TestRecoveryRequest:
    def test_default(self) -> None:
        r = RecoveryRequest()
        assert r.error == ""


class TestRecoveryResult:
    def test_retry(self) -> None:
        r = RecoveryResult.retry("重试", retry_count=1)
        assert r.is_retry is True
        assert r.should_retry is True
        assert r.retry_count == 1

    def test_ask_user(self) -> None:
        r = RecoveryResult.ask_user("需要帮助")
        assert r.should_ask_user is True

    def test_stop(self) -> None:
        r = RecoveryResult.stop("致命错误")
        assert r.is_stop is True
        assert r.error == "致命错误"


class TestRecoveryStrategy:
    def test_retry_step(self) -> None:
        s = RetryStepStrategy()
        req = RecoveryRequest(error="timeout", retry_count=0)
        assert s.can_handle(req) is True
        result = asyncio.run(s.recover(req))
        assert result.is_retry is True
        assert result.retry_count == 1

    def test_retry_exhausted(self) -> None:
        s = RetryStepStrategy()
        req = RecoveryRequest(error="timeout", retry_count=5)  # max is 3
        assert s.can_handle(req) is False

    def test_reanalyze(self) -> None:
        s = ReanalyzeStrategy()
        assert s.can_handle(RecoveryRequest(error="selector failed")) is True
        assert s.can_handle(RecoveryRequest(error="timeout")) is False

    def test_rebuild_selector(self) -> None:
        s = RebuildSelectorStrategy()
        assert s.can_handle(RecoveryRequest(error="invalid selector")) is True
        assert s.can_handle(RecoveryRequest(error="network error")) is False

    def test_ask_user(self) -> None:
        s = AskUserStrategy()
        req = RecoveryRequest(retry_count=10, policy=RetryPolicy(max_retries=3))
        assert s.can_handle(req) is True

    def test_stop(self) -> None:
        s = StopWorkflowStrategy()
        assert s.can_handle(RecoveryRequest()) is True
        result = asyncio.run(s.recover(RecoveryRequest(error="fatal")))
        assert result.is_stop is True


class TestRetryEngine:
    def test_should_retry(self) -> None:
        e = RetryEngine()
        assert e.should_retry("error", 0) is True
        assert e.should_retry("error", 3) is False  # max=3

    def test_calculate_delay(self) -> None:
        e = RetryEngine()
        d0 = e.calculate_delay(0)
        d1 = e.calculate_delay(1)
        assert d1 == d0 * 2  # backoff


class TestRecoveryRegistry:
    def test_register_and_get(self) -> None:
        r = RecoveryRegistry()
        s = RetryStepStrategy()
        r.register(s)
        assert r.count == 1
        assert r.has("retry_step") is True
        assert r.get("retry_step") is s

    def test_register_defaults(self) -> None:
        r = RecoveryRegistry()
        r.register_defaults()
        assert r.count == 5  # all 5 default strategies


class TestRecoveryValidator:
    def test_valid(self) -> None:
        v = RecoveryValidator()
        r = RecoveryRequest(error="err", workflow_id="wf_1")
        report = v.validate_request(r)
        assert report.is_valid is True

    def test_missing_error(self) -> None:
        v = RecoveryValidator()
        report = v.validate_request(RecoveryRequest())
        assert report.is_valid is False

    def test_policy_valid(self) -> None:
        v = RecoveryValidator()
        report = v.validate_policy(RetryPolicy())
        assert report.is_valid is True

    def test_policy_invalid(self) -> None:
        v = RecoveryValidator()
        report = v.validate_policy(RetryPolicy(max_retries=0))
        assert report.is_valid is False


class TestRecoveryEngine:
    def test_create_default(self) -> None:
        e = create_default_engine()
        assert e.registry.count == 5

    def test_evaluate_timeout(self) -> None:
        e = RecoveryEngine()
        result = asyncio.run(e.evaluate("timeout", workflow_id="wf_1", retry_count=0))
        assert result.is_retry is True

    def test_evaluate_retry_exhausted(self) -> None:
        e = RecoveryEngine()
        result = asyncio.run(e.evaluate("timeout", workflow_id="wf_1", retry_count=5))
        assert result.should_ask_user is True

    def test_evaluate_missing_error(self) -> None:
        e = RecoveryEngine()
        result = asyncio.run(e.evaluate("", workflow_id="wf_1"))
        assert result.is_stop is True

    def test_recover_with_history(self) -> None:
        e = RecoveryEngine()
        req = RecoveryRequest(error="selector failed", workflow_id="wf_1")
        result = asyncio.run(e.recover(req))
        assert len(result.history) >= 1
