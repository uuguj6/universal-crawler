"""
Tests for workflow/engine.py — Workflow Engine
"""

import asyncio

import pytest

from command.models import Command, CommandType, CommandParams
from workflow.base import (
    BaseWorkflow,
    WorkflowResult,
    WorkflowState,
    WorkflowStatus,
    WorkflowError,
    WorkflowExecutionError,
)
from workflow.context import SiteContext, ContextManager, SiteStatus, TaskStatus
from workflow.engine import WorkflowEngine, WorkflowManager, create_default_engine


# ══════════════════════════════════════════════════════════════════════════
# WorkflowManager 测试
# ══════════════════════════════════════════════════════════════════════════

class TestWorkflowManager:
    def test_initial_state(self) -> None:
        cmd = Command(type=CommandType.DEBUG, params=CommandParams(site_name="test"))
        ctx = ContextManager.create(site_name="test")
        mgr = WorkflowManager(cmd, ctx)
        assert mgr.state == WorkflowState.START
        assert mgr.is_terminal is False

    def test_transition(self) -> None:
        cmd = Command(type=CommandType.DEBUG, params=CommandParams(site_name="test"))
        ctx = ContextManager.create(site_name="test")
        mgr = WorkflowManager(cmd, ctx)
        mgr.transition(WorkflowState.VALIDATE)
        assert mgr.state == WorkflowState.VALIDATE

    def test_invalid_transition_raises(self) -> None:
        cmd = Command(type=CommandType.DEBUG, params=CommandParams(site_name="test"))
        ctx = ContextManager.create(site_name="test")
        mgr = WorkflowManager(cmd, ctx)
        with pytest.raises(WorkflowError):
            mgr.transition(WorkflowState.FINISH)  # 不能从 START 直接 FINISH

    def test_terminal_states(self) -> None:
        cmd = Command(type=CommandType.DEBUG, params=CommandParams(site_name="test"))
        ctx = ContextManager.create(site_name="test")
        mgr = WorkflowManager(cmd, ctx)

        # FINISH 是终点
        mgr.state = WorkflowState.FINISH
        assert mgr.is_terminal is True

        # FAIL 是终点
        mgr.state = WorkflowState.FAIL
        assert mgr.is_terminal is True


# ══════════════════════════════════════════════════════════════════════════
# WorkflowEngine 测试
# ══════════════════════════════════════════════════════════════════════════

class TestWorkflowEngine:
    def test_engine_creation(self) -> None:
        engine = WorkflowEngine()
        assert engine.count == 0

    def test_register_workflow(self) -> None:
        engine = WorkflowEngine()
        class TestWF(BaseWorkflow):
            name = "test_wf"
            description = "测试"
            async def execute(self, command, context):
                return WorkflowResult.ok()

        engine.register(TestWF())
        assert engine.count == 1
        assert "test_wf" in engine.registered_names

    def test_register_all(self) -> None:
        engine = WorkflowEngine()
        class WF1(BaseWorkflow):
            name = "wf1"
            description = ""
            async def execute(self, command, context):
                return WorkflowResult.ok()
        class WF2(BaseWorkflow):
            name = "wf2"
            description = ""
            async def execute(self, command, context):
                return WorkflowResult.ok()

        engine.register_all([WF1(), WF2()])
        assert engine.count == 2

    def test_get_workflow(self) -> None:
        engine = WorkflowEngine()
        class TestWF(BaseWorkflow):
            name = "test_wf"
            description = "测试"
            async def execute(self, command, context):
                return WorkflowResult.ok()

        engine.register(TestWF())
        wf = engine.get_workflow("test_wf")
        assert wf is not None
        assert wf.name == "test_wf"

    def test_get_workflow_not_found(self) -> None:
        engine = WorkflowEngine()
        assert engine.get_workflow("nonexistent") is None

    def test_register_empty_name_raises(self) -> None:
        engine = WorkflowEngine()
        class BadWF(BaseWorkflow):
            name = ""
            description = ""
            async def execute(self, command, context):
                return WorkflowResult.ok()

        with pytest.raises(WorkflowError):
            engine.register(BadWF())

    def test_route_debug(self) -> None:
        engine = create_default_engine()
        cmd = Command(type=CommandType.DEBUG, params=CommandParams(site_name="test"))
        cmd.mark_valid()
        wf = engine.route(cmd)
        assert wf is not None
        assert wf.name == "debug"

    def test_route_create_site(self) -> None:
        engine = create_default_engine()
        cmd = Command(type=CommandType.CREATE_SITE, params=CommandParams(
            site_name="淘宝", url="https://taobao.com", fields=["标题"],
        ))
        cmd.mark_valid()
        wf = engine.route(cmd)
        assert wf is not None
        assert wf.name == "create_site"

    def test_route_all_types(self) -> None:
        """所有 7 种 CommandType 都能正确路由"""
        engine = create_default_engine()
        mapping = {
            CommandType.CREATE_SITE: "create_site",
            CommandType.DEBUG: "debug",
            CommandType.FULL_RUN: "full_run",
            CommandType.CHANGE_KEYWORD: "change_keyword",
            CommandType.REANALYZE: "reanalyze",
            CommandType.REBUILD: "rebuild",
            CommandType.EXPORT: "export",
        }
        for cmd_type, expected_name in mapping.items():
            params = CommandParams(
                site_name="test",
                url="https://test.com",
                fields=["标题"],
                keyword="test",
                output_format="json",
            )
            cmd = Command(type=cmd_type, params=params)
            cmd.mark_valid()
            wf = engine.route(cmd)
            assert wf is not None, f"{cmd_type.value} 路由失败"
            assert wf.name == expected_name, f"{cmd_type.value} → 期望 {expected_name}, 得到 {wf.name}"


class TestDefaultEngine:
    def test_create_default(self) -> None:
        engine = create_default_engine()
        assert engine.count == 7  # 全部 7 种 Workflow

    def test_default_has_all_types(self) -> None:
        engine = create_default_engine()
        expected_names = {
            "create_site", "debug", "full_run", "change_keyword",
            "reanalyze", "rebuild", "export",
        }
        assert set(engine.registered_names) == expected_names


# ══════════════════════════════════════════════════════════════════════════
# 集成测试
# ══════════════════════════════════════════════════════════════════════════

class TestWorkflowEngineExecute:
    def test_execute_debug_returns_result(self) -> None:
        """DEBUG Workflow 执行返回结果"""
        engine = create_default_engine()
        cmd = Command(type=CommandType.DEBUG, params=CommandParams(site_name="_test_exec_debug"))
        cmd.mark_valid()

        result = asyncio.run(engine.execute(cmd))
        assert result is not None
        assert result.status == WorkflowStatus.SUCCESS

    def test_execute_create_site_returns_result(self) -> None:
        """CREATE_SITE Workflow 执行返回结果"""
        engine = create_default_engine()
        cmd = Command(type=CommandType.CREATE_SITE, params=CommandParams(
            site_name="_test_exec_cs", url="https://test.com", fields=["标题"],
        ))
        cmd.mark_valid()

        result = asyncio.run(engine.execute(cmd))
        assert result is not None
        assert result.status == WorkflowStatus.SUCCESS
        assert result.context_id != ""

    def test_execute_unregistered_workflow(self) -> None:
        """未注册的 Workflow 类型应返回失败"""
        engine = WorkflowEngine()  # 空 engine，没有注册任何 Workflow
        cmd = Command(type=CommandType.DEBUG, params=CommandParams(site_name="test"))
        cmd.mark_valid()

        result = asyncio.run(engine.execute(cmd))
        assert result.is_failed
        assert "未注册" in (result.error or "")

    def test_execute_saves_context(self) -> None:
        """执行后 Context 应保存到磁盘"""
        engine = create_default_engine()
        site_name = "_test_exec_ctx"
        cmd = Command(type=CommandType.DEBUG, params=CommandParams(site_name=site_name))
        cmd.mark_valid()

        asyncio.run(engine.execute(cmd))
        assert ContextManager.exists(site_name)

        # 验证 Context 内容
        ctx = ContextManager.load(site_name)
        assert ctx.task.command_id == cmd.id
        assert ctx.task.command_type == "DEBUG"

        # 清理（环境限制可能无法删除，不阻塞测试）
        import shutil
        import os
        from pathlib import Path
        try:
            import shutil
            shutil.rmtree(Path("sites") / site_name, ignore_errors=True)
        except PermissionError:
            pass


class TestWorkflowManagerExecute:
    def test_manager_run_success(self) -> None:
        """WorkflowManager 的完整执行流程"""
        engine = create_default_engine()
        cmd = Command(type=CommandType.DEBUG, params=CommandParams(site_name="_test_mgr_run"))
        cmd.mark_valid()
        ctx = ContextManager.create(site_name="_test_mgr_run")

        # Get the workflow
        wf = engine.route(cmd)
        assert wf is not None

        # Run through manager
        mgr = WorkflowManager(cmd, ctx)
        result = asyncio.run(mgr.run(wf))
        assert result.is_success
        assert mgr.state == WorkflowState.FINISH

    def test_manager_run_fail_on_invalid_command(self) -> None:
        """无效的 Command 应导致 FAIL"""
        engine = create_default_engine()
        cmd = Command(type=CommandType.CREATE_SITE)  # 缺少必填参数
        ctx = ContextManager.create(site_name="_test_mgr_fail")
        wf = engine.route(cmd)
        assert wf is not None

        mgr = WorkflowManager(cmd, ctx)
        result = asyncio.run(mgr.run(wf))
        assert result.is_failed
        assert mgr.state == WorkflowState.FAIL
