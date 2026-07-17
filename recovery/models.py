"""Recovery Models — 恢复引擎数据模型"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Optional


class RecoveryAction(str, Enum):
    RETRY_STEP = "retry_step"
    REANALYZE_PAGE = "reanalyze_page"
    REBUILD_SELECTOR = "rebuild_selector"
    RELOAD_CONTEXT = "reload_context"
    SWITCH_PLUGIN = "switch_plugin"
    ASK_USER = "ask_user"
    STOP_WORKFLOW = "stop_workflow"


class RecoveryStatus(str, Enum):
    PENDING = "pending"
    EVALUATING = "evaluating"
    RECOVERING = "recovering"
    SUCCESS = "success"
    FAILED = "failed"
    ESCALATED = "escalated"


@dataclass
class RetryPolicy:
    max_retries: int = 3
    retry_interval_ms: float = 1000.0
    backoff_multiplier: float = 2.0
    conditions: list[str] = field(default_factory=list)
    retry_on_timeout: bool = True
    retry_on_error: bool = True
    max_total_duration_ms: float = 300000.0

    @property
    def is_valid(self) -> bool:
        return self.max_retries > 0 and self.retry_interval_ms >= 0


@dataclass
class RecoveryRequest:
    error: str = ""
    workflow_id: str = ""
    current_state: str = ""
    site_name: str = ""
    failed_step: str = ""
    retry_count: int = 0
    context: dict[str, Any] = field(default_factory=dict)
    policy: RetryPolicy = field(default_factory=RetryPolicy)


@dataclass
class RecoveryHistoryEntry:
    action: RecoveryAction
    status: RecoveryStatus
    timestamp: Optional[datetime] = None
    retry_count: int = 0
    error: str = ""
    decision: str = ""
    duration_ms: float = 0.0


@dataclass
class RecoveryResult:
    action: RecoveryAction = RecoveryAction.STOP_WORKFLOW
    status: RecoveryStatus = RecoveryStatus.PENDING
    should_retry: bool = False
    should_ask_user: bool = False
    message: str = ""
    error: str = ""
    retry_count: int = 0
    history: list[RecoveryHistoryEntry] = field(default_factory=list)
    duration_ms: float = 0.0

    @classmethod
    def retry(cls, message: str = "", retry_count: int = 0) -> RecoveryResult:
        return cls(action=RecoveryAction.RETRY_STEP, status=RecoveryStatus.RECOVERING,
                    should_retry=True, message=message, retry_count=retry_count)

    @classmethod
    def ask_user(cls, message: str = "") -> RecoveryResult:
        return cls(action=RecoveryAction.ASK_USER, status=RecoveryStatus.ESCALATED,
                    should_ask_user=True, message=message)

    @classmethod
    def stop(cls, error: str = "") -> RecoveryResult:
        return cls(action=RecoveryAction.STOP_WORKFLOW, status=RecoveryStatus.FAILED, error=error)

    @property
    def is_retry(self) -> bool:
        return self.action == RecoveryAction.RETRY_STEP

    @property
    def is_stop(self) -> bool:
        return self.action == RecoveryAction.STOP_WORKFLOW


@dataclass
class RecoveryContext:
    request: RecoveryRequest = field(default_factory=RecoveryRequest)
    result: Optional[RecoveryResult] = None
    history: list[RecoveryHistoryEntry] = field(default_factory=list)
    started_at: Optional[datetime] = None
