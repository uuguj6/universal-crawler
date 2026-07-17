"""SessionManager — 会话管理器（Stub）"""

from __future__ import annotations

from datetime import datetime
from typing import Optional

from session.context import SessionContext
from session.state import SessionState, WorkflowState
from session.result import SessionResult


class SessionManager:
    def __init__(self) -> None:
        self._active_session: Optional[SessionContext] = None

    def start_session(self, session_id: str = "") -> SessionContext:
        import uuid
        ctx = SessionContext(
            session_id=session_id or f"session_{uuid.uuid4().hex[:8]}",
            state=SessionState(
                workflow_state=WorkflowState.IDLE,
                started_at=datetime.now(),
                last_active_at=datetime.now(),
            ),
        )
        self._active_session = ctx
        return ctx

    def get_active_session(self) -> Optional[SessionContext]:
        return self._active_session

    def update_state(self, workflow_state: WorkflowState, site: str = "", **kwargs) -> SessionResult:
        if not self._active_session:
            return SessionResult.failed("没有活跃会话")
        self._active_session.state.workflow_state = workflow_state
        if site:
            self._active_session.state.current_site = site
        self._active_session.state.last_active_at = datetime.now()
        for k, v in kwargs.items():
            setattr(self._active_session.state, k, v)
        return SessionResult.ok()

    def end_session(self) -> SessionResult:
        if not self._active_session:
            return SessionResult.failed("没有活跃会话")
        self._active_session.state.workflow_state = WorkflowState.COMPLETED
        self._active_session = None
        return SessionResult.ok()

    def has_active_session(self) -> bool:
        return self._active_session is not None and self._active_session.is_active
