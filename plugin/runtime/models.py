"""Runtime Models — Plugin Runtime 数据模型"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Optional


class RuntimeState(str, Enum):
    """Plugin 运行时生命周期状态"""
    DISCOVERED = "discovered"
    VALIDATED = "validated"
    LOADED = "loaded"
    INITIALIZED = "initialized"
    READY = "ready"
    EXECUTING = "executing"
    COMPLETED = "completed"
    CLEANED_UP = "cleaned_up"
    UNLOADED = "unloaded"
    FAILED = "failed"
    ERROR = "error"


class RuntimeStatus(str, Enum):
    PENDING = "pending"
    ACTIVE = "active"
    IDLE = "idle"
    BUSY = "busy"
    ERROR = "error"
    TERMINATED = "terminated"


@dataclass
class RuntimeMetrics:
    load_time_ms: float = 0.0
    init_time_ms: float = 0.0
    execute_time_ms: float = 0.0
    total_time_ms: float = 0.0
    memory_usage_mb: float = 0.0
    error_count: int = 0
    success_count: int = 0


@dataclass
class RuntimeSession:
    session_id: str = ""
    plugin_name: str = ""
    state: RuntimeState = RuntimeState.DISCOVERED
    started_at: Optional[datetime] = None
    last_active_at: Optional[datetime] = None
    metrics: RuntimeMetrics = field(default_factory=RuntimeMetrics)
    errors: list[str] = field(default_factory=list)

    @property
    def is_active(self) -> bool:
        return self.state in (RuntimeState.READY, RuntimeState.EXECUTING)


@dataclass
class RuntimeContext:
    plugin_name: str = ""
    plugin_version: str = ""
    site_name: str = ""
    session: RuntimeSession = field(default_factory=RuntimeSession)
    config: dict[str, Any] = field(default_factory=dict)
    extra: dict[str, Any] = field(default_factory=dict)


@dataclass
class RuntimeResult:
    success: bool = False
    plugin_name: str = ""
    plugin_version: str = ""
    state: RuntimeState = RuntimeState.COMPLETED
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    duration_ms: float = 0.0
    error: str = ""
    warnings: list[str] = field(default_factory=list)
    metrics: RuntimeMetrics = field(default_factory=RuntimeMetrics)
    data: dict[str, Any] = field(default_factory=dict)

    @classmethod
    def ok(cls, plugin_name: str = "") -> RuntimeResult:
        return cls(success=True, plugin_name=plugin_name, state=RuntimeState.COMPLETED)

    @classmethod
    def failed(cls, error: str, plugin_name: str = "") -> RuntimeResult:
        return cls(success=False, plugin_name=plugin_name, error=error, state=RuntimeState.FAILED)

    def __bool__(self) -> bool:
        return self.success
