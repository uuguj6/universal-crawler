"""
Tests for workflow/dispatcher.py — Workflow Dispatcher
"""

import asyncio

import pytest

from command.models import Command, CommandType, CommandParams
from command.parser import ParseError

from workflow.base import (
    BaseWorkflow,
    WorkflowResult,
    WorkflowStatus,
    WorkflowError,
)
from workflow.context import ContextManager
from workflow.registry import WorkflowRegistry, create_default_registry
from workflow.dispatcher import WorkflowDispatcher, create_default_dispatcher


class TestWorkflowDispatcherCreation:
    def test_default_dispatcher(self) -> None:
        dispatcher = create_default_dispatcher()
        assert dispatcher.registry.count == 7
        assert "WorkflowDispatcher" in repr(dispatcher)

    def test_dispatcher_with_custom_registry(self) -> None:
        registry = WorkflowRegistry()
        dispatcher = WorkflowDispatcher(registry=registry)
        assert dispatcher.registry.count == 0

    def test_dispatcher_without_registry(self) -> None:
        dispatcher = WorkflowDispatcher()
        assert dispatcher.registry.count == 7  # 使用默认注册表


class TestWorkflowDispatcherDispatch:
    def test_dispatch_debug(self) -> None:
        """DEBUG Command 可以正确分发"""
        dispatcher = create_default_dispatcher()
        cmd = Command(type=CommandType.DEBUG, params=CommandParams(site_name="_test_disp_debug"))
        result = asyncio.run(dispatcher.dispatch(cmd))
        assert result is not None
        assert result.is_success

    def test_dispatch_create_site(self) -> None:
        """CREATE_SITE Command 可以正确分发"""
        dispatcher = create_default_dispatcher()
        cmd = Command(type=CommandType.CREATE_SITE, params=CommandParams(
            site_name="_test_disp_cs",
            url="https://taobao.com",
            fields=["标题"],
        ))
        result = asyncio.run(dispatcher.dispatch(cmd))
        assert result.is_success
        assert result.context_id != ""

    def test_dispatch_all_types(self) -> None:
        """所有 7 种 CommandType 都能正确分发"""
        dispatcher = create_default_dispatcher()
        params_map = {
            CommandType.CREATE_SITE: dict(site_name="_test_all", url="https://test.com", fields=["标题"]),
            CommandType.DEBUG: dict(site_name="test"),
            CommandType.FULL_RUN: dict(site_name="test"),
            CommandType.CHANGE_KEYWORD: dict(site_name="test", keyword="test"),
            CommandType.REANALYZE: dict(site_name="test"),
            CommandType.REBUILD: dict(site_name="test"),
            CommandType.EXPORT: dict(site_name="test", output_format="json"),
        }
        for cmd_type, params_kwargs in params_map.items():
            cmd = Command(type=cmd_type, params=CommandParams(**params_kwargs))
            result = asyncio.run(dispatcher.dispatch(cmd))
            assert result.is_success, f"{cmd_type.value} 分发失败: {result.error}"

    def test_dispatch_invalid_command(self) -> None:
        """无效的 Command 应返回错误结果"""
        dispatcher = create_default_dispatcher()
        cmd = Command(type=CommandType.CREATE_SITE)  # 缺少 url 和 fields
        result = asyncio.run(dispatcher.dispatch(cmd))
        assert result.is_failed
        assert "校验失败" in (result.error or "")

    def test_dispatch_unregistered_type(self) -> None:
        """未注册的 Workflow 类型应返回错误"""
        registry = WorkflowRegistry()  # 空 registry，不含任何 Workflow
        dispatcher = WorkflowDispatcher(registry=registry)
        cmd = Command(type=CommandType.DEBUG, params=CommandParams(site_name="test"))
        result = asyncio.run(dispatcher.dispatch(cmd))
        assert result.is_failed
        assert "未注册" in (result.error or "")


class TestWorkflowDispatcherRegister:
    def test_register_workflow_through_dispatcher(self) -> None:
        """通过 Dispatcher 注册 Workflow"""

        class CustomWF(BaseWorkflow):
            name = "custom"
            description = "自定义"
            async def execute(self, command, context):
                return WorkflowResult.ok(data={"custom": True})

        registry = WorkflowRegistry()
        dispatcher = WorkflowDispatcher(registry=registry)
        dispatcher.register_workflow(CommandType.DEBUG, CustomWF)

        cmd = Command(type=CommandType.DEBUG, params=CommandParams(site_name="test"))
        result = asyncio.run(dispatcher.dispatch(cmd))
        assert result.is_success
        assert result.data.get("custom") is True


class TestWorkflowDispatcherDispatchParse:
    def test_dispatch_parse_debug(self) -> None:
        """dispatch_parse 可以解析 DSL 并分发"""
        dispatcher = create_default_dispatcher()
        result = asyncio.run(dispatcher.dispatch_parse("预览 测试"))
        assert result is not None

    def test_dispatch_parse_invalid_dsl(self) -> None:
        """无效 DSL 应返回错误"""
        dispatcher = create_default_dispatcher()
        result = asyncio.run(dispatcher.dispatch_parse(""))
        assert result.is_failed
        assert "解析失败" in (result.error or "")


class TestWorkflowDispatcherContext:
    def test_dispatch_creates_context(self) -> None:
        """分发后应该创建 Context"""
        dispatcher = create_default_dispatcher()
        cmd = Command(type=CommandType.DEBUG, params=CommandParams(site_name="_test_disp_ctx"))
        result = asyncio.run(dispatcher.dispatch(cmd))
        assert ContextManager.exists("_test_disp_ctx")

    def test_dispatch_reuses_context(self) -> None:
        """再次分发生成应该复用已有 Context"""
        dispatcher = create_default_dispatcher()
        site_name = "_test_disp_reuse"

        # 第一次分发
        cmd1 = Command(type=CommandType.DEBUG, params=CommandParams(site_name=site_name))
        result1 = asyncio.run(dispatcher.dispatch(cmd1))

        # 第二次分发（同一个站点名）
        cmd2 = Command(type=CommandType.DEBUG, params=CommandParams(site_name=site_name))
        result2 = asyncio.run(dispatcher.dispatch(cmd2))

        assert result2.is_success


class TestWorkflowDispatcherAsync:
    def test_dispatch_async_behavior(self) -> None:
        """dispatch_async 行为与 dispatch 相同"""
        dispatcher = create_default_dispatcher()
        cmd = Command(type=CommandType.DEBUG, params=CommandParams(site_name="_test_async"))
        result = asyncio.run(dispatcher.dispatch_async(cmd))
        assert result.is_success


class TestWorkflowDispatcherCustomWorkflow:
    def test_custom_registration_and_dispatch(self) -> None:
        """完整的自定义 Workflow 注册与分发流程"""
        registry = WorkflowRegistry()
        dispatcher = WorkflowDispatcher(registry=registry)

        # 注册自定义 Workflow
        class AnalyzeWF(BaseWorkflow):
            name = "custom_analyze"
            description = "自定义分析"
            async def execute(self, command, context):
                return WorkflowResult.ok(
                    data={"site": context.site.name, "custom": True},
                )

        registry.register(CommandType.CREATE_SITE, AnalyzeWF)
        assert registry.has(CommandType.CREATE_SITE) is True

        # 分发
        cmd = Command(type=CommandType.CREATE_SITE, params=CommandParams(
            site_name="_test_custom",
            url="https://test.com",
            fields=["标题"],
        ))
        result = asyncio.run(dispatcher.dispatch(cmd))
        assert result.is_success
        assert result.data.get("custom") is True

        # 清理
        import shutil
        from pathlib import Path
        try:
            shutil.rmtree(Path("sites") / "_test_custom", ignore_errors=True)
        except PermissionError:
            pass
