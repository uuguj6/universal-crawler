"""SessionState — 会话状态模型"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Optional


class WorkflowState(str, Enum):
    IDLE = "idle"
    PARSING = "parsing"
    VALIDATING = "validating"
    DISPATCHING = "dispatching"
    EXECUTING = "executing"
    AWAITING_USER = "awaiting_user"
    COMPLETED = "completed"
    FAILED = "failed"


@dataclass
class SessionState:
    workflow_state: WorkflowState = WorkflowState.IDLE
    current_site: str = ""
    current_task_id: str = ""
    current_command_id: str = ""
    started_at: Optional[datetime] = None
    last_active_at: Optional[datetime] = None
    error: str = ""
    extra: dict[str, Any] = field(default_factory=dict)

    @property
    def is_active(self) -> bool:
        return self.workflow_state not in (WorkflowState.IDLE, WorkflowState.COMPLETED, WorkflowState.FAILED)

    @property
    def is_idle(self) -> bool:
        return self.workflow_state == WorkflowState.IDLE
