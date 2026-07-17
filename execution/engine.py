"""
ExecutionEngine — 统一执行引擎

Workflow 通过 ExecutionEngine 执行采集任务。
Engine 负责创建计划、调度执行、汇总结果。
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Optional

from execution.models import (
    ExecutionPlan,
    ExecutionPlanType,
    ExecutionStatus,
    ExecutionResult,
    ExecutionMetadata,
    ExecutionStep,
)
from execution.context import ExecutionContext
from execution.scheduler import (
    ExecutionScheduler,
    ScheduleMode,
    SchedulerReport,
    StepHandler,
    create_default_scheduler,
)
from execution.exceptions import (
    ExecutionError,
    PlanCreationError,
    PlanExecutionError,
)


@dataclass
class EngineConfig:
    """引擎配置"""
    max_retries: int = 3
    """最大重试次数"""
    preview_limit: int = 2
    """预览条数限制"""
    timeout: int = 300
    """执行超时秒数"""
    collect_metrics: bool = True
    """是否收集指标"""


class ExecutionEngine:
    """统一执行引擎

    Workflow 通过此引擎执行所有采集任务。

    Usage:
        engine = ExecutionEngine()
        result = await engine.execute(
            site_name="淘宝",
            plan_type=ExecutionPlanType.PREVIEW,
        )
    """

    def __init__(
        self,
        scheduler: Optional[ExecutionScheduler] = None,
        config: Optional[EngineConfig] = None,
    ) -> None:
        self._scheduler = scheduler or create_default_scheduler()
        self._config = config or EngineConfig()

    @property
    def scheduler(self) -> ExecutionScheduler:
        return self._scheduler

    @property
    def config(self) -> EngineConfig:
        return self._config

    # ── 执行入口 ──────────────────────────────────────────────────────

    async def execute(
        self,
        site_name: str,
        plan_type: ExecutionPlanType = ExecutionPlanType.PREVIEW,
        steps: Optional[list[ExecutionStep]] = None,
        **kwargs: Any,
    ) -> ExecutionResult:
        """执行采集任务

        Args:
            site_name: 目标站点名称
            plan_type: 执行计划类型
            steps: 执行步骤（None 时使用默认步骤）
            **kwargs: 额外参数（传入 config）

        Returns:
            ExecutionResult 对象
        """
        start = datetime.now()

        # 1. 创建执行计划
        try:
            plan = self._create_plan(site_name, plan_type, steps, kwargs)
        except Exception as e:
            return ExecutionResult.failed(error=f"计划创建失败: {e}")

        # 2. 创建执行上下文
        context = ExecutionContext(
            site_name=site_name,
            plan_type=plan_type,
            plan=plan,
            config=kwargs,
        )

        # 3. 调度执行
        try:
            report = await self._scheduler.run(
                plan=plan,
                context=context,
                step_handler=self._default_step_handler,
            )
        except Exception as e:
            return ExecutionResult.failed(error=f"调度执行失败: {e}")

        # 4. 汇总结果
        duration = (datetime.now() - start).total_seconds() * 1000
        plan.metadata.completed_at = datetime.now()

        if report.status == ExecutionStatus.SUCCESS:
            return ExecutionResult.ok(
                data={
                    "plan_type": plan_type.value,
                    "site_name": site_name,
                    "steps_completed": report.completed,
                    "total_steps": report.total_steps,
                },
                output_files=[],
                warnings=[],
            )
        else:
            return ExecutionResult.failed(
                error="; ".join(report.errors) if report.errors else "执行失败",
                data={"plan_type": plan_type.value, "site_name": site_name},
            )

    # ── 计划创建 ──────────────────────────────────────────────────────

    def _create_plan(
        self,
        site_name: str,
        plan_type: ExecutionPlanType,
        steps: Optional[list[ExecutionStep]],
        config: dict[str, Any],
    ) -> ExecutionPlan:
        """创建执行计划"""
        plan_steps = steps or self._default_steps(plan_type)
        if not plan_steps:
            raise PlanCreationError(f"计划类型 {plan_type.value} 没有默认步骤")

        now = datetime.now()
        for i, step in enumerate(plan_steps):
            step.order = i + 1

        return ExecutionPlan(
            plan_id=f"plan_{now.strftime('%Y%m%d_%H%M%S')}",
            plan_type=plan_type,
            site_name=site_name,
            steps=plan_steps,
            metadata=ExecutionMetadata(
                plan_type=plan_type,
                created_at=now,
                source=config.get("source", "workflow"),
            ),
            config=config,
        )

    def _default_steps(
        self,
        plan_type: ExecutionPlanType,
    ) -> list[ExecutionStep]:
        """根据计划类型获取默认步骤"""
        if plan_type == ExecutionPlanType.PREVIEW:
            return [
                ExecutionStep(name="初始化", order=1, plugin_name="init"),
                ExecutionStep(name="采集预览", order=2, plugin_name="crawler"),
                ExecutionStep(name="展示预览", order=3, plugin_name="preview"),
            ]
        elif plan_type == ExecutionPlanType.FULL_RUN:
            return [
                ExecutionStep(name="初始化", order=1, plugin_name="init"),
                ExecutionStep(name="全量采集", order=2, plugin_name="crawler"),
                ExecutionStep(name="保存数据", order=3, plugin_name="storage"),
            ]
        elif plan_type == ExecutionPlanType.EXPORT:
            return [
                ExecutionStep(name="读取数据", order=1, plugin_name="loader"),
                ExecutionStep(name="转换格式", order=2, plugin_name="converter"),
                ExecutionStep(name="保存文件", order=3, plugin_name="storage"),
            ]
        elif plan_type == ExecutionPlanType.RESOURCE:
            return [
                ExecutionStep(name="资源识别", order=1, plugin_name="resource_detector"),
                ExecutionStep(name="资源处理", order=2, plugin_name="resource_handler"),
            ]
        return []

    # ── 步骤处理器 ──────────────────────────────────────────────────

    async def _default_step_handler(
        self,
        step: ExecutionStep,
        context: ExecutionContext,
    ) -> ExecutionStatus:
        """默认步骤处理器（Stub: 始终返回成功）"""
        step.started_at = datetime.now()
        step.status = ExecutionStatus.SUCCESS
        step.completed_at = datetime.now()
        return ExecutionStatus.SUCCESS


def create_default_engine() -> ExecutionEngine:
    """创建默认执行引擎"""
    return ExecutionEngine(
        scheduler=create_default_scheduler(),
        config=EngineConfig(),
    )
