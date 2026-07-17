"""RuntimeManager — Plugin 运行时管理器（Stub）"""

from __future__ import annotations

from datetime import datetime
from typing import Optional

from plugin.runtime.models import (
    RuntimeState, RuntimeStatus,
    RuntimeContext, RuntimeSession,
    RuntimeResult, RuntimeMetrics,
)
from plugin.runtime.validator import RuntimeValidator


class RuntimeManager:
    def __init__(self, validator: Optional[RuntimeValidator] = None) -> None:
        self._validator = validator or RuntimeValidator()
        self._sessions: dict[str, RuntimeSession] = {}

    @property
    def validator(self) -> RuntimeValidator:
        return self._validator

    def create_session(self, plugin_name: str, plugin_version: str = "",
                        site_name: str = "") -> RuntimeSession:
        import uuid
        session = RuntimeSession(
            session_id=f"rs_{uuid.uuid4().hex[:8]}",
            plugin_name=plugin_name,
            state=RuntimeState.DISCOVERED,
            started_at=datetime.now(),
            last_active_at=datetime.now(),
        )
        self._sessions[session.session_id] = session
        return session

    def transition(self, session_id: str, target: RuntimeState) -> bool:
        session = self._sessions.get(session_id)
        if not session:
            return False
        report = self._validator.validate_state_transition(session.state, target)
        if not report:
            return False
        session.state = target
        session.last_active_at = datetime.now()
        return True

    def get_session(self, session_id: str) -> Optional[RuntimeSession]:
        return self._sessions.get(session_id)

    def end_session(self, session_id: str) -> bool:
        return self.transition(session_id, RuntimeState.UNLOADED)

    @property
    def active_sessions(self) -> list[RuntimeSession]:
        return [s for s in self._sessions.values() if s.is_active]

    @property
    def session_count(self) -> int:
        return len(self._sessions)


def create_default_manager() -> RuntimeManager:
    return RuntimeManager()
