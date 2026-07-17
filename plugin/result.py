"""
PluginResult — Plugin 执行结果

定义 Plugin 执行完成后的统一返回格式。
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Optional


class PluginStatus(str, Enum):
    """Plugin 执行状态"""
    PENDING = "pending"
    RUNNING = "running"
    SUCCESS = "success"
    FAILED = "failed"
    SKIPPED = "skipped"


@dataclass
class PluginResult:
    """Plugin 执行结果

    所有 Plugin 的 execute() 方法必须返回 PluginResult。

    Usage:
        return PluginResult.ok(data={"count": 10})
        return PluginResult.failed("采集失败", error="timeout")
    """
    status: PluginStatus = PluginStatus.PENDING
    """执行状态"""
    data: dict[str, Any] = field(default_factory=dict)
    """结果数据"""
    error: Optional[str] = None
    """错误信息"""
    duration_ms: float = 0.0
    """耗时（毫秒）"""
    output_files: list[str] = field(default_factory=list)
    """输出文件路径列表"""

    @classmethod
    def ok(
        cls,
        data: dict[str, Any] | None = None,
        output_files: list[str] | None = None,
    ) -> PluginResult:
        return cls(
            status=PluginStatus.SUCCESS,
            data=data or {},
            output_files=output_files or [],
        )

    @classmethod
    def failed(
        cls,
        error: str,
        data: dict[str, Any] | None = None,
    ) -> PluginResult:
        return cls(
            status=PluginStatus.FAILED,
            data=data or {},
            error=error,
        )

    @classmethod
    def skipped(cls, reason: str = "") -> PluginResult:
        return cls(
            status=PluginStatus.SKIPPED,
            error=reason or "skipped",
        )

    @property
    def is_success(self) -> bool:
        return self.status == PluginStatus.SUCCESS

    @property
    def is_failed(self) -> bool:
        return self.status == PluginStatus.FAILED

    def __bool__(self) -> bool:
        return self.is_success
