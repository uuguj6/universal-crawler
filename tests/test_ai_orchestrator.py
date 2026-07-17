"""Tests for ai/orchestrator/ — AI Orchestrator"""

import asyncio
import pytest

from ai.orchestrator.models import (
    OrchestratorRequest, OrchestratorResponse, OrchestratorDecision,
    OrchestratorStrategyType,
)
from ai.orchestrator.engine import AIOrchestrator, create_default_orchestrator
from ai.orchestrator.strategy import (
    OrchestratorStrategy, CostFirstStrategy, SpeedFirstStrategy, QualityFirstStrategy,
)
from ai.orchestrator.registry import OrchestratorRegistry
from ai.orchestrator.validator import OrchestratorValidator


class TestOrchestratorStrategyType:
    def test_all_types(self) -> None:
        expected = {"cost_first", "speed_first", "quality_first", "local_first", "manual"}
        assert {t.value for t in OrchestratorStrategyType} == expected


class TestOrchestratorRequest:
    def test_default(self) -> None:
        r = OrchestratorRequest()
        assert r.is_valid is False

    def test_valid(self) -> None:
        r = OrchestratorRequest(query="analyze this page")
        assert r.is_valid is True


class TestOrchestratorResponse:
    def test_ok(self) -> None:
        r = OrchestratorResponse.ok("result", OrchestratorDecision.CONTINUE)
        assert r.success is True
        assert bool(r) is True
        assert r.decision == OrchestratorDecision.CONTINUE

    def test_failed(self) -> None:
        r = OrchestratorResponse.failed("error")
        assert r.success is False


class TestOrchestratorStrategy:
    def test_cost_first(self) -> None:
        s = CostFirstStrategy()
        assert s.type == OrchestratorStrategyType.COST_FIRST

    def test_speed_first(self) -> None:
        s = SpeedFirstStrategy()
        assert s.type == OrchestratorStrategyType.SPEED_FIRST

    def test_quality_first(self) -> None:
        s = QualityFirstStrategy()
        assert s.type == OrchestratorStrategyType.QUALITY_FIRST


class TestOrchestratorRegistry:
    def test_defaults(self) -> None:
        r = OrchestratorRegistry()
        assert r.count == 3
        assert r.has_strategy("speed_first") is True
        assert r.has_strategy("cost_first") is True
        assert r.has_strategy("quality_first") is True

    def test_get_strategy(self) -> None:
        r = OrchestratorRegistry()
        s = r.get_strategy("speed_first")
        assert s is not None


class TestOrchestratorValidator:
    def test_valid_request(self) -> None:
        v = OrchestratorValidator()
        r = OrchestratorRequest(query="hi", max_tokens=100, temperature=0.5)
        report = v.validate_request(r)
        assert report.is_valid is True

    def test_empty_query(self) -> None:
        v = OrchestratorValidator()
        report = v.validate_request(OrchestratorRequest())
        assert report.is_valid is False


class TestAIOrchestrator:
    def test_create_default(self) -> None:
        o = create_default_orchestrator()
        assert o.registry.count == 3
        assert o.validator is not None

    def test_execute(self) -> None:
        o = AIOrchestrator()
        r = OrchestratorRequest(query="分析页面", strategy=OrchestratorStrategyType.SPEED_FIRST)
        result = asyncio.run(o.execute(r))
        assert result.success is True

    def test_execute_invalid_request(self) -> None:
        o = AIOrchestrator()
        result = asyncio.run(o.execute(OrchestratorRequest()))
        assert result.success is False

    def test_decide(self) -> None:
        o = AIOrchestrator()
        result = asyncio.run(o.decide("what next?", {"site": "test"}))
        assert result.success is True
