"""Tests for plugin/runtime/ — Plugin Runtime Framework"""

import pytest

from plugin.runtime.models import (
    RuntimeState, RuntimeStatus,
    RuntimeContext, RuntimeSession,
    RuntimeResult, RuntimeMetrics,
)
from plugin.runtime.manager import RuntimeManager, create_default_manager
from plugin.runtime.validator import RuntimeValidator


class TestRuntimeState:
    def test_all(self) -> None:
        expected = {"discovered", "validated", "loaded", "initialized",
                     "ready", "executing", "completed", "cleaned_up",
                     "unloaded", "failed", "error"}
        assert {s.value for s in RuntimeState} == expected
        assert len(RuntimeState) == 11

    def test_valid_lifecycle(self) -> None:
        v = RuntimeValidator()
        assert v.validate_state_transition(RuntimeState.DISCOVERED, RuntimeState.VALIDATED).is_valid is True
        assert v.validate_state_transition(RuntimeState.VALIDATED, RuntimeState.LOADED).is_valid is True
        assert v.validate_state_transition(RuntimeState.LOADED, RuntimeState.INITIALIZED).is_valid is True
        assert v.validate_state_transition(RuntimeState.INITIALIZED, RuntimeState.READY).is_valid is True
        assert v.validate_state_transition(RuntimeState.READY, RuntimeState.EXECUTING).is_valid is True
        assert v.validate_state_transition(RuntimeState.EXECUTING, RuntimeState.COMPLETED).is_valid is True
        assert v.validate_state_transition(RuntimeState.COMPLETED, RuntimeState.CLEANED_UP).is_valid is True
        assert v.validate_state_transition(RuntimeState.CLEANED_UP, RuntimeState.UNLOADED).is_valid is True


class TestRuntimeStatus:
    def test_all(self) -> None:
        expected = {"pending", "active", "idle", "busy", "error", "terminated"}
        assert {s.value for s in RuntimeStatus} == expected


class TestRuntimeMetrics:
    def test_default(self) -> None:
        m = RuntimeMetrics()
        assert m.load_time_ms == 0.0


class TestRuntimeSession:
    def test_default(self) -> None:
        s = RuntimeSession()
        assert s.state == RuntimeState.DISCOVERED
        assert s.is_active is False

    def test_active(self) -> None:
        s = RuntimeSession(state=RuntimeState.READY)
        assert s.is_active is True

    def test_executing(self) -> None:
        s = RuntimeSession(state=RuntimeState.EXECUTING)
        assert s.is_active is True


class TestRuntimeContext:
    def test_default(self) -> None:
        ctx = RuntimeContext()
        assert ctx.plugin_name == ""


class TestRuntimeResult:
    def test_ok(self) -> None:
        r = RuntimeResult.ok(plugin_name="test")
        assert r.success is True
        assert bool(r) is True

    def test_failed(self) -> None:
        r = RuntimeResult.failed("error", plugin_name="test")
        assert r.success is False


class TestRuntimeValidator:
    def test_invalid_transition(self) -> None:
        v = RuntimeValidator()
        r = v.validate_state_transition(RuntimeState.DISCOVERED, RuntimeState.UNLOADED)
        assert r.is_valid is False

    def test_empty_plugin_name(self) -> None:
        v = RuntimeValidator()
        ctx = RuntimeContext()
        assert v.validate_context(ctx).is_valid is False


class TestRuntimeManager:
    def test_create_default(self) -> None:
        m = create_default_manager()
        assert m.validator is not None

    def test_create_session(self) -> None:
        m = RuntimeManager()
        s = m.create_session("crawler_plugin", site_name="淘宝")
        assert s.session_id != ""
        assert s.plugin_name == "crawler_plugin"
        assert s.state == RuntimeState.DISCOVERED

    def test_transition_valid(self) -> None:
        m = RuntimeManager()
        s = m.create_session("test")
        assert m.transition(s.session_id, RuntimeState.VALIDATED) is True
        assert s.state == RuntimeState.VALIDATED

    def test_transition_invalid(self) -> None:
        m = RuntimeManager()
        s = m.create_session("test")
        assert m.transition(s.session_id, RuntimeState.UNLOADED) is False  # skip all states

    def test_get_session(self) -> None:
        m = RuntimeManager()
        s = m.create_session("test")
        assert m.get_session(s.session_id) is s
        assert m.get_session("nonexistent") is None

    def test_end_session(self) -> None:
        m = RuntimeManager()
        s = m.create_session("test")
        # Must go through lifecycle to reach UNLOADED
        states = [RuntimeState.VALIDATED, RuntimeState.LOADED, RuntimeState.INITIALIZED,
                   RuntimeState.READY, RuntimeState.EXECUTING, RuntimeState.COMPLETED,
                   RuntimeState.CLEANED_UP]
        for target in states:
            m.transition(s.session_id, target)
        assert m.end_session(s.session_id) is True
        assert s.state == RuntimeState.UNLOADED

    def test_active_sessions(self) -> None:
        m = RuntimeManager()
        s1 = m.create_session("p1")
        s2 = m.create_session("p2")
        for target in [RuntimeState.VALIDATED, RuntimeState.LOADED, RuntimeState.INITIALIZED, RuntimeState.READY]:
            m.transition(s1.session_id, target)
        assert len(m.active_sessions) == 1
        assert m.active_sessions[0].plugin_name == "p1"
