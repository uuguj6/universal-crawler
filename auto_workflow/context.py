"""AutoWorkflowContext — 自动工作流上下文"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Optional

from auto_workflow.models import AutoWorkflowState, AutoWorkflowStatus, AutoWorkflowHistory


@dataclass
class AutoWorkflowContext:
    workflow_id: str = ""
    site_name: str = ""
    entry_url: str = ""
    user_fields: list[str] = field(default_factory=list)
    keyword: str = ""
    output_format: str = "csv"
    current_state: AutoWorkflowState = AutoWorkflowState.INIT
    status: AutoWorkflowStatus = AutoWorkflowStatus.PENDING
    history: AutoWorkflowHistory = field(default_factory=AutoWorkflowHistory)
    config: dict[str, Any] = field(default_factory=dict)
    errors: list[str] = field(default_factory=list)

    @property
    def is_terminal(self) -> bool:
        return self.current_state in (AutoWorkflowState.FINISHED, AutoWorkflowState.FAILED)

    @property
    def is_waiting_user(self) -> bool:
        return self.current_state == AutoWorkflowState.WAITING_CONFIRM
