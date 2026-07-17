"""AutoWorkflow Models — 自动工作流数据模型"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Optional


class AutoWorkflowState(str, Enum):
    """自动工作流状态"""
    INIT = "init"
    ANALYZING = "analyzing"
    UNDERSTANDING = "understanding"
    BUILDING_SELECTOR = "building_selector"
    PREVIEWING = "previewing"
    WAITING_CONFIRM = "waiting_confirm"
    RUNNING = "running"
    EXPORTING = "exporting"
    FINISHED = "finished"
    FAILED = "failed"

    def can_transition_to(self, target: AutoWorkflowState) -> bool:
        transitions = {
            AutoWorkflowState.INIT: {AutoWorkflowState.ANALYZING, AutoWorkflowState.FAILED},
            AutoWorkflowState.ANALYZING: {AutoWorkflowState.UNDERSTANDING, AutoWorkflowState.FAILED},
            AutoWorkflowState.UNDERSTANDING: {AutoWorkflowState.BUILDING_SELECTOR, AutoWorkflowState.FAILED},
            AutoWorkflowState.BUILDING_SELECTOR: {AutoWorkflowState.PREVIEWING, AutoWorkflowState.FAILED},
            AutoWorkflowState.PREVIEWING: {AutoWorkflowState.WAITING_CONFIRM, AutoWorkflowState.FAILED},
            AutoWorkflowState.WAITING_CONFIRM: {AutoWorkflowState.RUNNING, AutoWorkflowState.FAILED, AutoWorkflowState.FINISHED},
            AutoWorkflowState.RUNNING: {AutoWorkflowState.EXPORTING, AutoWorkflowState.FAILED},
            AutoWorkflowState.EXPORTING: {AutoWorkflowState.FINISHED, AutoWorkflowState.FAILED},
            AutoWorkflowState.FINISHED: set(),
            AutoWorkflowState.FAILED: set(),
        }
        return target in transitions.get(self, set())


class AutoWorkflowStatus(str, Enum):
    PENDING = "pending"
    RUNNING = "running"
    SUCCESS = "success"
    FAILED = "failed"
    CANCELLED = "cancelled"
    AWAITING_USER = "awaiting_user"


@dataclass
class AutoWorkflowStep:
    """工作流步骤记录"""
    state: AutoWorkflowState
    status: AutoWorkflowStatus = AutoWorkflowStatus.PENDING
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    duration_ms: float = 0.0
    decision: str = ""
    error: str = ""
    details: dict[str, Any] = field(default_factory=dict)


@dataclass
class AutoWorkflowHistory:
    """工作流历史记录"""
    steps: list[AutoWorkflowStep] = field(default_factory=list)
    created_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    total_duration_ms: float = 0.0

    def add_step(self, step: AutoWorkflowStep) -> None:
        self.steps.append(step)

    @property
    def completed_steps(self) -> int:
        return sum(1 for s in self.steps if s.status == AutoWorkflowStatus.SUCCESS)

    @property
    def failed_steps(self) -> int:
        return sum(1 for s in self.steps if s.status == AutoWorkflowStatus.FAILED)

    @property
    def is_empty(self) -> bool:
        return len(self.steps) == 0
