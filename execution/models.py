"""
Execution Models — 执行引擎数据模型

定义执行计划、状态和结果的数据结构。
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Optional


class ExecutionPlanType(str, Enum):
    """执行计划类型"""
    PREVIEW = "preview"
    """预览执行（2条）"""
    FULL_RUN = "full_run"
    """全量执行"""
    EXPORT = "export"
    """导出执行"""
    RESOURCE = "resource"
    """资源处理"""
    RETRY = "retry"
    """重试执行（预留）"""
    RESUME = "resume"
    """恢复执行（预留）"""


class ExecutionStatus(str, Enum):
    """执行状态"""
    PENDING = "pending"
    """等待执行"""
    RUNNING = "running"
    """正在执行"""
    WAITING = "waiting"
    """等待外部输入"""
    SUCCESS = "success"
    """执行成功"""
    FAILED = "failed"
    """执行失败"""
    CANCELLED = "cancelled"
    """已取消"""
    SKIPPED = "skipped"
    """已跳过"""
    TIMEOUT = "timeout"
    """超时（预留）"""


@dataclass
class ExecutionStep:
    """执行步骤

    描述执行计划中的一个步骤。
    """
    name: str = ""
    """步骤名称"""
    order: int = 0
    """执行顺序"""
    plugin_name: str = ""
    """关联的 Plugin 名称"""
    status: ExecutionStatus = ExecutionStatus.PENDING
    """执行状态"""
    started_at: Optional[datetime] = None
    """开始时间"""
    completed_at: Optional[datetime] = None
    """完成时间"""
    error: str = ""
    """错误信息"""
    result: Optional[dict[str, Any]] = None
    """步骤结果"""
    retry_count: int = 0
    """重试次数"""


@dataclass
class ExecutionMetadata:
    """执行元信息"""
    plan_type: ExecutionPlanType = ExecutionPlanType.PREVIEW
    """计划类型"""
    created_at: Optional[datetime] = None
    """创建时间"""
    started_at: Optional[datetime] = None
    """开始时间"""
    completed_at: Optional[datetime] = None
    """完成时间"""
    total_duration_ms: float = 0.0
    """总耗时"""
    source: str = ""
    """执行来源: workflow / cli / api / plugin"""
    retry_of: str = ""
    """重试来源的 execution_id（预留）"""
    version: str = "1.0.0"


@dataclass
class ExecutionPlan:
    """执行计划

    描述一次完整的执行任务。

    Usage:
        plan = ExecutionPlan(
            plan_type=ExecutionPlanType.PREVIEW,
            site_name="淘宝",
            steps=[
                ExecutionStep(name="采集", order=1, plugin_name="crawler"),
            ],
        )
    """
    plan_id: str = ""
    """计划唯一标识"""
    plan_type: ExecutionPlanType = ExecutionPlanType.PREVIEW
    """计划类型"""
    site_name: str = ""
    """目标站点"""
    site_path: str = ""
    """站点路径"""
    steps: list[ExecutionStep] = field(default_factory=list)
    """执行步骤"""
    metadata: ExecutionMetadata = field(default_factory=ExecutionMetadata)
    """执行元信息"""
    config: dict[str, Any] = field(default_factory=dict)
    """额外配置"""

    @property
    def step_count(self) -> int:
        return len(self.steps)

    @property
    def is_empty(self) -> bool:
        return len(self.steps) == 0

    @property
    def completed_steps(self) -> int:
        return sum(1 for s in self.steps if s.status == ExecutionStatus.SUCCESS)

    @property
    def failed_steps(self) -> int:
        return sum(1 for s in self.steps if s.status == ExecutionStatus.FAILED)


@dataclass
class ExecutionResult:
    """执行结果

    执行完成后返回的完整结果。
    """
    status: ExecutionStatus = ExecutionStatus.PENDING
    """最终状态"""
    plan: Optional[ExecutionPlan] = None
    """关联的执行计划"""
    data: dict[str, Any] = field(default_factory=dict)
    """结果数据"""
    output_files: list[str] = field(default_factory=list)
    """输出文件列表"""
    warnings: list[str] = field(default_factory=list)
    """警告列表"""
    error: str = ""
    """错误信息"""
    duration_ms: float = 0.0
    """总耗时"""

    @classmethod
    def ok(
        cls,
        data: dict[str, Any] | None = None,
        output_files: list[str] | None = None,
        warnings: list[str] | None = None,
    ) -> ExecutionResult:
        return cls(
            status=ExecutionStatus.SUCCESS,
            data=data or {},
            output_files=output_files or [],
            warnings=warnings or [],
        )

    @classmethod
    def failed(
        cls,
        error: str,
        data: dict[str, Any] | None = None,
    ) -> ExecutionResult:
        return cls(
            status=ExecutionStatus.FAILED,
            data=data or {},
            error=error,
        )

    @classmethod
    def cancelled(cls, reason: str = "") -> ExecutionResult:
        return cls(
            status=ExecutionStatus.CANCELLED,
            error=reason or "已取消",
        )

    @property
    def is_success(self) -> bool:
        return self.status == ExecutionStatus.SUCCESS

    @property
    def is_failed(self) -> bool:
        return self.status in (ExecutionStatus.FAILED, ExecutionStatus.TIMEOUT)

    def __bool__(self) -> bool:
        return self.is_success
