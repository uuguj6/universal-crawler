"""Tests for auto_workflow/ — Auto Workflow Engine"""

import asyncio
import pytest

from auto_workflow.models import (
    AutoWorkflowState, AutoWorkflowStatus,
    AutoWorkflowStep, AutoWorkflowHistory,
)
from auto_workflow.context import AutoWorkflowContext
from auto_workflow.result import AutoWorkflowResult
from auto_workflow.strategy import AutoWorkflowStrategy, create_default_strategy
from auto_workflow.manager import AutoWorkflowManager
from auto_workflow.engine import AutoWorkflowEngine, create_default_engine


class TestAutoWorkflowState:
    def test_all_states(self) -> None:
        expected = ["init", "analyzing", "understanding", "building_selector",
                     "previewing", "waiting_confirm", "running", "exporting",
                     "finished", "failed"]
        assert [s.value for s in AutoWorkflowState] == expected
        assert len(AutoWorkflowState) == 10

    def test_valid_transitions(self) -> None:
        assert AutoWorkflowState.INIT.can_transition_to(AutoWorkflowState.ANALYZING) is True
        assert AutoWorkflowState.INIT.can_transition_to(AutoWorkflowState.FAILED) is True
        assert AutoWorkflowState.ANALYZING.can_transition_to(AutoWorkflowState.UNDERSTANDING) is True
        assert AutoWorkflowState.WAITING_CONFIRM.can_transition_to(AutoWorkflowState.FINISHED) is True

    def test_invalid_transitions(self) -> None:
        assert AutoWorkflowState.INIT.can_transition_to(AutoWorkflowState.FINISHED) is False
        assert AutoWorkflowState.INIT.can_transition_to(AutoWorkflowState.EXPORTING) is False
        assert AutoWorkflowState.FINISHED.can_transition_to(AutoWorkflowState.INIT) is False

    def test_terminal_states(self) -> None:
        assert AutoWorkflowState.FINISHED.can_transition_to(AutoWorkflowState.ANALYZING) is False
        assert AutoWorkflowState.FAILED.can_transition_to(AutoWorkflowState.INIT) is False


class TestAutoWorkflowStep:
    def test_default(self) -> None:
        s = AutoWorkflowStep(state=AutoWorkflowState.INIT)
        assert s.status == AutoWorkflowStatus.PENDING


class TestAutoWorkflowHistory:
    def test_default(self) -> None:
        h = AutoWorkflowHistory()
        assert h.is_empty is True
        assert h.completed_steps == 0

    def test_add_step(self) -> None:
        h = AutoWorkflowHistory()
        h.add_step(AutoWorkflowStep(state=AutoWorkflowState.INIT, status=AutoWorkflowStatus.SUCCESS))
        h.add_step(AutoWorkflowStep(state=AutoWorkflowState.ANALYZING, status=AutoWorkflowStatus.FAILED))
        assert h.completed_steps == 1
        assert h.failed_steps == 1


class TestAutoWorkflowContext:
    def test_default(self) -> None:
        ctx = AutoWorkflowContext()
        assert ctx.is_terminal is False
        assert ctx.is_waiting_user is False

    def test_terminal(self) -> None:
        ctx = AutoWorkflowContext(current_state=AutoWorkflowState.FINISHED)
        assert ctx.is_terminal is True

    def test_waiting(self) -> None:
        ctx = AutoWorkflowContext(current_state=AutoWorkflowState.WAITING_CONFIRM)
        assert ctx.is_waiting_user is True


class TestAutoWorkflowResult:
    def test_ok(self) -> None:
        r = AutoWorkflowResult.ok("完成")
        assert r.is_success is True
        assert bool(r) is True

    def test_failed(self) -> None:
        r = AutoWorkflowResult.failed("error")
        assert r.is_success is False

    def test_awaiting(self) -> None:
        r = AutoWorkflowResult.awaiting_user("请确认")
        assert r.status == AutoWorkflowStatus.AWAITING_USER


class TestAutoWorkflowStrategy:
    def test_default_strategy(self) -> None:
        s = create_default_strategy()
        assert s.decide_next(AutoWorkflowState.INIT) == AutoWorkflowState.ANALYZING
        assert s.decide_next(AutoWorkflowState.EXPORTING) == AutoWorkflowState.FINISHED

    def test_should_ask_user(self) -> None:
        s = AutoWorkflowStrategy()
        assert s.should_ask_user(AutoWorkflowState.WAITING_CONFIRM) is True
        assert s.should_ask_user(AutoWorkflowState.INIT) is False


class TestAutoWorkflowManager:
    def test_create_workflow(self) -> None:
        m = AutoWorkflowManager()
        ctx = m.create_workflow("淘宝", "https://taobao.com", ["标题"])
        assert ctx.workflow_id != ""
        assert ctx.site_name == "淘宝"
        assert ctx.current_state == AutoWorkflowState.INIT

    def test_transition_valid(self) -> None:
        m = AutoWorkflowManager()
        m.create_workflow("test")
        r = m.transition(AutoWorkflowState.ANALYZING)
        assert r.is_success is True
        assert m.context.current_state == AutoWorkflowState.ANALYZING

    def test_transition_invalid(self) -> None:
        m = AutoWorkflowManager()
        m.create_workflow("test")
        r = m.transition(AutoWorkflowState.FINISHED)
        assert r.is_success is False  # cannot skip all states

    def test_transition_no_context(self) -> None:
        m = AutoWorkflowManager()
        r = m.transition(AutoWorkflowState.ANALYZING)
        assert r.is_success is False

    def test_run_to_completion(self) -> None:
        m = AutoWorkflowManager()
        m.create_workflow("test", "https://test.com")
        result = asyncio.run(m.run_to_completion())
        assert result.is_success is True
        assert m.context.status == AutoWorkflowStatus.SUCCESS

    def test_history_after_completion(self) -> None:
        m = AutoWorkflowManager()
        m.create_workflow("test")
        asyncio.run(m.run_to_completion())
        assert m.context.history.is_empty is False
        assert m.context.history.completed_steps >= 1


class TestAutoWorkflowEngine:
    def test_create_default(self) -> None:
        e = create_default_engine()
        assert e.manager is not None

    def test_create_and_run(self) -> None:
        e = AutoWorkflowEngine()
        e.create_workflow("淘宝", "https://taobao.com", ["标题", "价格"])
        result = asyncio.run(e.run())
        assert result.is_success is True
        assert result.data["site_name"] == "淘宝"

    def test_transition_string(self) -> None:
        e = AutoWorkflowEngine()
        e.create_workflow("test")
        r = e.transition("analyzing")
        assert r.is_success is True

    def test_transition_invalid_string(self) -> None:
        e = AutoWorkflowEngine()
        e.create_workflow("test")
        r = e.transition("invalid_state")
        assert r.is_success is False

    def test_context_access(self) -> None:
        e = AutoWorkflowEngine()
        assert e.context is None
        e.create_workflow("test")
        assert e.context is not None
        assert e.context.site_name == "test"
