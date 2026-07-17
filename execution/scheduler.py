"""
ExecutionScheduler — 执行调度器

负责执行计划的调度。
当前仅支持串行（Sequential）模式。
并行（Parallel）仅保留接口。
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Optional, Callable, Awaitable

from execution.models import (
    ExecutionPlan,
    ExecutionStep,
    ExecutionStatus,
    ExecutionResult,
    ExecutionMetadata,
)
from execution.context import ExecutionContext
from execution.exceptions import ScheduleError


class ScheduleMode(str, Enum):
    """调度模式"""
    SEQUENTIAL = "sequential"
    """串行执行（当前支持）"""
    PARALLEL = "parallel"
    """并行执行（预留）"""


@dataclass
class SchedulerReport:
    """调度报告"""
    total_steps: int = 0
    completed: int = 0
    failed: int = 0
    skipped: int = 0
    status: ExecutionStatus = ExecutionStatus.PENDING
    duration_ms: float = 0.0
    errors: list[str] = field(default_factory=list)


StepHandler = Callable[[ExecutionStep, ExecutionContext], Awaitable[ExecutionStatus]]


class ExecutionScheduler:
    """执行调度器

    负责执行计划的调度。

    Usage:
        scheduler = ExecutionScheduler()
        report = await scheduler.run(plan, ctx, handler)
    """

    def __init__(self, mode: ScheduleMode = ScheduleMode.SEQUENTIAL) -> None:
        if mode not in (ScheduleMode.SEQUENTIAL, ScheduleMode.PARALLEL):
            raise ScheduleError(f"不支持的调度模式: {mode}")
        self._mode = mode

    @property
    def mode(self) -> ScheduleMode:
        return self._mode

    @property
    def mode_name(self) -> str:
        return self._mode.value

    async def run(
        self,
        plan: ExecutionPlan,
        context: ExecutionContext,
        step_handler: StepHandler,
    ) -> SchedulerReport:
        """执行计划

        Args:
            plan: 执行计划
            context: 执行上下文
            step_handler: 步骤处理函数

        Returns:
            SchedulerReport 对象
        """
        if plan.is_empty:
            return SchedulerReport(status=ExecutionStatus.SKIPPED)

        if self._mode == ScheduleMode.SEQUENTIAL:
            return await self._run_sequential(plan, context, step_handler)
        else:
            return await self._run_parallel(plan, context, step_handler)

    async def _run_sequential(
        self,
        plan: ExecutionPlan,
        context: ExecutionContext,
        step_handler: StepHandler,
    ) -> SchedulerReport:
        """串行执行"""
        start = datetime.now()
        report = SchedulerReport(
            total_steps=plan.step_count,
            status=ExecutionStatus.RUNNING,
        )

        for step in plan.steps:
            if context.errors:
                step.status = ExecutionStatus.SKIPPED
                report.skipped += 1
                continue

            step.status = ExecutionStatus.RUNNING
            try:
                result_status = await step_handler(step, context)
                step.status = result_status
                if result_status == ExecutionStatus.SUCCESS:
                    report.completed += 1
                else:
                    report.failed += 1
                    report.errors.append(f"步骤 {step.order} ({step.name}) 失败")
            except Exception as e:
                step.status = ExecutionStatus.FAILED
                report.failed += 1
                report.errors.append(f"步骤 {step.order} ({step.name}): {e}")

        duration = (datetime.now() - start).total_seconds() * 1000
        report.duration_ms = duration
        report.status = ExecutionStatus.SUCCESS if report.failed == 0 else ExecutionStatus.FAILED
        return report

    async def _run_parallel(
        self,
        plan: ExecutionPlan,
        context: ExecutionContext,
        step_handler: StepHandler,
    ) -> SchedulerReport:
        """并行执行（预留）"""
        import asyncio
        start = datetime.now()
        report = SchedulerReport(
            total_steps=plan.step_count,
            status=ExecutionStatus.RUNNING,
        )

        tasks = [step_handler(step, context) for step in plan.steps]
        results = await asyncio.gather(*tasks, return_exceptions=True)

        for i, result in enumerate(results):
            if isinstance(result, Exception):
                plan.steps[i].status = ExecutionStatus.FAILED
                report.failed += 1
                report.errors.append(f"步骤 {i+1}: {result}")
            elif result == ExecutionStatus.SUCCESS:
                plan.steps[i].status = result
                report.completed += 1
            else:
                plan.steps[i].status = result or ExecutionStatus.FAILED
                report.failed += 1

        report.duration_ms = (datetime.now() - start).total_seconds() * 1000
        report.status = ExecutionStatus.SUCCESS if report.failed == 0 else ExecutionStatus.FAILED
        return report


def create_default_scheduler() -> ExecutionScheduler:
    """创建默认串行调度器"""
    return ExecutionScheduler(mode=ScheduleMode.SEQUENTIAL)
