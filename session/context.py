"""SessionContext — 会话上下文"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Optional

from session.state import SessionState, WorkflowState


@dataclass
class SessionContext:
    session_id: str = ""
    state: SessionState = field(default_factory=SessionState)
    data: dict[str, Any] = field(default_factory=dict)
    config: dict[str, Any] = field(default_factory=dict)

    @property
    def is_active(self) -> bool:
        return self.state.is_active
