"""Tests for session/"""

import pytest
from session.state import SessionState, WorkflowState
from session.context import SessionContext
from session.result import SessionResult
from session.manager import SessionManager


class TestWorkflowState:
    def test_all_states(self) -> None:
        expected = {"idle", "parsing", "validating", "dispatching",
                     "executing", "awaiting_user", "completed", "failed"}
        assert {s.value for s in WorkflowState} == expected


class TestSessionState:
    def test_default(self) -> None:
        s = SessionState()
        assert s.workflow_state == WorkflowState.IDLE
        assert s.is_active is False
        assert s.is_idle is True

    def test_active(self) -> None:
        s = SessionState(workflow_state=WorkflowState.EXECUTING)
        assert s.is_active is True
        assert s.is_idle is False


class TestSessionContext:
    def test_default(self) -> None:
        ctx = SessionContext()
        assert ctx.session_id == ""
        assert ctx.is_active is False


class TestSessionResult:
    def test_ok(self) -> None:
        r = SessionResult.ok({"key": "val"})
        assert bool(r) is True
        assert r.data["key"] == "val"

    def test_failed(self) -> None:
        r = SessionResult.failed("error")
        assert bool(r) is False


class TestSessionManager:
    def test_start_session(self) -> None:
        m = SessionManager()
        ctx = m.start_session()
        assert ctx.session_id != ""
        assert ctx.state.is_idle is True

    def test_get_active_session(self) -> None:
        m = SessionManager()
        assert m.get_active_session() is None
        m.start_session("s1")
        assert m.get_active_session() is not None

    def test_update_state(self) -> None:
        m = SessionManager()
        m.start_session("s1")
        r = m.update_state(WorkflowState.EXECUTING, site="淘宝")
        assert bool(r) is True
        assert m._active_session.state.workflow_state == WorkflowState.EXECUTING
        assert m._active_session.state.current_site == "淘宝"

    def test_update_state_no_session(self) -> None:
        m = SessionManager()
        r = m.update_state(WorkflowState.EXECUTING)
        assert bool(r) is False

    def test_end_session(self) -> None:
        m = SessionManager()
        m.start_session("s1")
        r = m.end_session()
        assert bool(r) is True
        assert m.get_active_session() is None

    def test_end_session_no_session(self) -> None:
        m = SessionManager()
        r = m.end_session()
        assert bool(r) is False

    def test_has_active_session(self) -> None:
        m = SessionManager()
        assert m.has_active_session() is False
        ctx = m.start_session("s1")
        ctx.state.workflow_state = WorkflowState.EXECUTING
        assert m.has_active_session() is True
        m.end_session()
        assert m.has_active_session() is False
