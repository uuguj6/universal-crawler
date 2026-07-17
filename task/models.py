"""
Task Models — 任务数据模型
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Optional


class TaskType(str, Enum):
    """任务类型"""
    PREVIEW = "preview"
    FULL_RUN = "full_run"
    EXPORT = "export"
    RESOURCE = "resource"
    PLUGIN = "plugin"
    RETRY = "retry"
    RESUME = "resume"
    SCHEDULE = "schedule"

    @classmethod
    def has_value(cls, value: str) -> bool:
        return value in cls._value2member_map_


class TaskStatus(str, Enum):
    """任务状态"""
    PENDING = "pending"
    RUNNING = "running"
    WAITING = "waiting"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


@dataclass
class TaskMetadata:
    """任务元信息"""
    source: str = ""
    task_type: TaskType = TaskType.PREVIEW
    created_at: Optional[datetime] = None
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    retry_of: str = ""
    version: str = "2.0"


@dataclass
class TaskRequest:
    """任务请求"""
    task_type: TaskType = TaskType.PREVIEW
    site_name: str = ""
    keyword: str = ""
    format: str = ""
    config: dict[str, Any] = field(default_factory=dict)
    metadata: TaskMetadata = field(default_factory=TaskMetadata)


@dataclass
class TaskResult:
    """任务结果"""
    status: TaskStatus = TaskStatus.PENDING
    task_type: TaskType = TaskType.PREVIEW
    data: dict[str, Any] = field(default_factory=dict)
    error: str = ""
    duration_ms: float = 0.0
    output_files: list[str] = field(default_factory=list)

    @classmethod
    def ok(cls, data: dict | None = None) -> TaskResult:
        return cls(status=TaskStatus.COMPLETED, data=data or {})

    @classmethod
    def failed(cls, error: str) -> TaskResult:
        return cls(status=TaskStatus.FAILED, error=error)

    @property
    def is_success(self) -> bool:
        return self.status == TaskStatus.COMPLETED

    def __bool__(self) -> bool:
        return self.is_success


@dataclass
class Task:
    """任务实例"""
    task_id: str = ""
    task_type: TaskType = TaskType.PREVIEW
    status: TaskStatus = TaskStatus.PENDING
    request: TaskRequest = field(default_factory=TaskRequest)
    result: Optional[TaskResult] = None
    created_at: datetime = field(default_factory=datetime.now)
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    error: str = ""
    retry_count: int = 0
    source: str = ""
    priority: int = 0
