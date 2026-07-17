"""AutoWorkflowResult — 自动工作流结果"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from auto_workflow.models import AutoWorkflowStatus


@dataclass
class AutoWorkflowResult:
    status: AutoWorkflowStatus = AutoWorkflowStatus.PENDING
    summary: str = ""
    data: dict[str, Any] = field(default_factory=dict)
    output_files: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    error: str = ""
    duration_ms: float = 0.0

    @classmethod
    def ok(cls, summary: str = "", data: dict | None = None) -> AutoWorkflowResult:
        return cls(status=AutoWorkflowStatus.SUCCESS, summary=summary, data=data or {})

    @classmethod
    def failed(cls, error: str) -> AutoWorkflowResult:
        return cls(status=AutoWorkflowStatus.FAILED, error=error)

    @classmethod
    def awaiting_user(cls, summary: str = "") -> AutoWorkflowResult:
        return cls(status=AutoWorkflowStatus.AWAITING_USER, summary=summary)

    @property
    def is_success(self) -> bool:
        return self.status == AutoWorkflowStatus.SUCCESS

    def __bool__(self) -> bool:
        return self.is_success
