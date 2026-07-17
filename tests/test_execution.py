"""
Tests for execution/ — Execution Engine
"""

import asyncio

import pytest

from execution.models import (
    ExecutionPlan,
    ExecutionPlanType,
    ExecutionStatus,
    ExecutionResult,
    ExecutionStep,
)
from execution.context import ExecutionContext
from execution.engine import ExecutionEngine, EngineConfig, create_default_engine
from execution.scheduler import (
    ExecutionScheduler,
    ScheduleMode,
    SchedulerReport,
    create_default_scheduler,
)
from execution.exceptions import (
    ExecutionError,
    PlanCreationError,
    ScheduleError,
)


class TestExecutionPlanType:
    def test_all_types(self) -> None:
        expected = {"preview", "full_run", "export", "resource", "retry", "resume"}
        assert {t.value for t in ExecutionPlanType} == expected


class TestExecutionStatus:
    def test_all_statuses(self) -> None:
        expected = {"pending", "running", "waiting", "success", "failed",
                     "cancelled", "skipped", "timeout"}
        assert {s.value for s in ExecutionStatus} == expected


class TestExecutionStep:
    def test_default(self) -> None:
        s = ExecutionStep()
        assert s.name == ""
        assert s.status == ExecutionStatus.PENDING
        assert s.retry_count == 0

    def test_full(self) -> None:
        from datetime import datetime
        s = ExecutionStep(name="采集", order=1, plugin_name="crawler")
        assert s.name == "采集"
        assert s.order == 1


class TestExecutionPlan:
    def test_default(self) -> None:
        p = ExecutionPlan()
        assert p.is_empty is True
        assert p.step_count == 0

    def test_with_steps(self) -> None:
        steps = [ExecutionStep(name="s1"), ExecutionStep(name="s2")]
        p = ExecutionPlan(
            plan_type=ExecutionPlanType.PREVIEW,
            site_name="淘宝",
            steps=steps,
        )
        assert p.step_count == 2
        assert p.is_empty is False
        assert p.completed_steps == 0

    def test_counts(self) -> None:
        s1 = ExecutionStep(name="s1", status=ExecutionStatus.SUCCESS)
        s2 = ExecutionStep(name="s2", status=ExecutionStatus.FAILED)
        p = ExecutionPlan(steps=[s1, s2])
        assert p.completed_steps == 1
        assert p.failed_steps == 1


class TestExecutionResult:
    def test_ok(self) -> None:
        r = ExecutionResult.ok(data={"count": 10})
        assert r.is_success is True
        assert bool(r) is True
        assert r.data["count"] == 10

    def test_failed(self) -> None:
        r = ExecutionResult.failed("timeout")
        assert r.is_failed is True
        assert bool(r) is False

    def test_cancelled(self) -> None:
        r = ExecutionResult.cancelled("user abort")
        assert r.status == ExecutionStatus.CANCELLED


class TestExecutionContext:
    def test_default(self) -> None:
        ctx = ExecutionContext()
        assert ctx.site_name == ""
        assert ctx.plan_type == ExecutionPlanType.PREVIEW

    def test_add_error(self) -> None:
        ctx = ExecutionContext()
        ctx.add_error("error 1")
        assert len(ctx.errors) == 1


class TestExecutionScheduler:
    def test_default_scheduler(self) -> None:
        s = create_default_scheduler()
        assert s.mode == ScheduleMode.SEQUENTIAL
        assert s.mode_name == "sequential"

    def test_parallel_mode(self) -> None:
        s = ExecutionScheduler(mode=ScheduleMode.PARALLEL)
        assert s.mode == ScheduleMode.PARALLEL

    def test_invalid_mode(self) -> None:
        with pytest.raises(ScheduleError):
            ExecutionScheduler(mode="invalid")  # type: ignore

    def test_run_sequential_empty(self) -> None:
        s = ExecutionScheduler()
        plan = ExecutionPlan()
        ctx = ExecutionContext()
        async def handler(step, ctx): return ExecutionStatus.SUCCESS

        report = asyncio.run(s.run(plan, ctx, handler))
        assert report.status == ExecutionStatus.SKIPPED

    def test_run_sequential(self) -> None:
        s = ExecutionScheduler()
        steps = [
            ExecutionStep(name="step1", order=1),
            ExecutionStep(name="step2", order=2),
        ]
        plan = ExecutionPlan(plan_type=ExecutionPlanType.PREVIEW, steps=steps)
        ctx = ExecutionContext()

        async def handler(step, ctx):
            return ExecutionStatus.SUCCESS

        report = asyncio.run(s.run(plan, ctx, handler))
        assert report.completed == 2
        assert report.failed == 0
        assert report.total_steps == 2

    def test_run_sequential_with_failure(self) -> None:
        s = ExecutionScheduler()
        steps = [ExecutionStep(name="s1"), ExecutionStep(name="s2")]
        plan = ExecutionPlan(steps=steps)
        ctx = ExecutionContext()

        async def handler(step, ctx):
            if step.name == "s1":
                return ExecutionStatus.FAILED
            return ExecutionStatus.SUCCESS

        report = asyncio.run(s.run(plan, ctx, handler))
        assert report.failed >= 1

    def test_run_parallel(self) -> None:
        s = ExecutionScheduler(mode=ScheduleMode.PARALLEL)
        steps = [ExecutionStep(name="s1"), ExecutionStep(name="s2")]
        plan = ExecutionPlan(steps=steps)
        ctx = ExecutionContext()

        async def handler(step, ctx):
            return ExecutionStatus.SUCCESS

        report = asyncio.run(s.run(plan, ctx, handler))
        assert report.completed == 2


class TestExecutionEngine:
    def test_create_default(self) -> None:
        e = create_default_engine()
        assert e.scheduler is not None
        assert e.config is not None

    def test_execute_preview(self) -> None:
        e = ExecutionEngine()
        result = asyncio.run(e.execute(
            site_name="淘宝",
            plan_type=ExecutionPlanType.PREVIEW,
        ))
        assert result.is_success
        assert result.data["plan_type"] == "preview"

    def test_execute_full_run(self) -> None:
        e = ExecutionEngine()
        result = asyncio.run(e.execute(
            site_name="淘宝",
            plan_type=ExecutionPlanType.FULL_RUN,
        ))
        assert result.is_success

    def test_execute_export(self) -> None:
        e = ExecutionEngine()
        result = asyncio.run(e.execute(
            site_name="淘宝",
            plan_type=ExecutionPlanType.EXPORT,
        ))
        assert result.is_success

    def test_execute_with_custom_steps(self) -> None:
        e = ExecutionEngine()
        steps = [ExecutionStep(name="自定义步骤")]
        result = asyncio.run(e.execute(
            site_name="测试",
            plan_type=ExecutionPlanType.PREVIEW,
            steps=steps,
        ))
        assert result.is_success

    def test_default_step_handler(self) -> None:
        e = ExecutionEngine()
        step = ExecutionStep(name="test", plugin_name="crawler")
        ctx = ExecutionContext()
        status = asyncio.run(e._default_step_handler(step, ctx))
        assert status == ExecutionStatus.SUCCESS
        assert step.status == ExecutionStatus.SUCCESS

    def test_config_defaults(self) -> None:
        config = EngineConfig()
        assert config.max_retries == 3
        assert config.preview_limit == 2
        assert config.timeout == 300

    def test_custom_config(self) -> None:
        config = EngineConfig(max_retries=5, timeout=600)
        e = ExecutionEngine(config=config)
        assert e.config.max_retries == 5
        assert e.config.timeout == 600


class TestExecutionExceptions:
    def test_plan_creation_error(self) -> None:
        with pytest.raises(PlanCreationError):
            raise PlanCreationError("创建失败")

    def test_execution_error_hierarchy(self) -> None:
        assert issubclass(PlanCreationError, ExecutionError)
        assert issubclass(ScheduleError, ExecutionError)
