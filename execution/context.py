"""
ExecutionContext — 执行上下文

执行过程中传递的上下文信息。
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Optional

from execution.models import ExecutionPlan, ExecutionPlanType, ExecutionStep


@dataclass
class ExecutionContext:
    """执行上下文

    在执行过程中传递状态和数据。

    Usage:
        ctx = ExecutionContext(
            site_name="淘宝",
            plan_type=ExecutionPlanType.PREVIEW,
        )
        print(ctx.plan_type.value)
    """
    site_name: str = ""
    """目标站点"""
    site_path: str = ""
    """站点路径"""
    plan_type: ExecutionPlanType = ExecutionPlanType.PREVIEW
    """计划类型"""
    plan: Optional[ExecutionPlan] = None
    """当前执行计划"""
    current_step: int = 0
    """当前步骤索引"""
    config: dict[str, Any] = field(default_factory=dict)
    """执行配置"""
    extra: dict[str, Any] = field(default_factory=dict)
    """扩展数据"""
    errors: list[str] = field(default_factory=list)
    """执行过程中的错误"""
    warnings: list[str] = field(default_factory=list)
    """执行过程中的警告"""

    @property
    def is_completed(self) -> bool:
        return self.current_step >= len(self._steps) if hasattr(self, '_steps') else False

    def add_error(self, error: str) -> None:
        self.errors.append(error)

    def add_warning(self, warning: str) -> None:
        self.warnings.append(warning)
