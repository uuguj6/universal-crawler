"""
Tests for workflow/registry.py — Workflow Registry
"""

import pytest

from command.models import CommandType
from workflow.base import BaseWorkflow, WorkflowResult
from workflow.registry import WorkflowRegistry, create_default_registry
from workflow.stubs import (
    CreateSiteWorkflow,
    DebugWorkflow,
    FullRunWorkflow,
)


class TestWorkflowRegistryCreation:
    def test_empty_registry(self) -> None:
        registry = WorkflowRegistry()
        assert registry.count == 0
        assert registry.registered_types == []

    def test_default_registry(self) -> None:
        registry = create_default_registry()
        assert registry.count == 7

    def test_default_registry_all_types(self) -> None:
        registry = create_default_registry()
        expected_types = {
            CommandType.CREATE_SITE,
            CommandType.DEBUG,
            CommandType.FULL_RUN,
            CommandType.CHANGE_KEYWORD,
            CommandType.REANALYZE,
            CommandType.REBUILD,
            CommandType.EXPORT,
        }
        assert set(registry.registered_types) == expected_types


class TestWorkflowRegistryRegister:
    def test_register_single(self) -> None:
        registry = WorkflowRegistry()
        registry.register(CommandType.DEBUG, DebugWorkflow)
        assert registry.count == 1
        assert registry.has(CommandType.DEBUG) is True

    def test_register_all(self) -> None:
        registry = WorkflowRegistry()
        registry.register_all({
            CommandType.DEBUG: DebugWorkflow,
            CommandType.FULL_RUN: FullRunWorkflow,
        })
        assert registry.count == 2

    def test_register_non_command_type_raises(self) -> None:
        registry = WorkflowRegistry()
        with pytest.raises(TypeError, match="CommandType"):
            registry.register("not_a_type", DebugWorkflow)  # type: ignore

    def test_register_non_workflow_raises(self) -> None:
        registry = WorkflowRegistry()
        with pytest.raises(TypeError, match="BaseWorkflow"):
            registry.register(CommandType.DEBUG, str)  # type: ignore

    def test_register_twice_overwrites(self) -> None:
        """重复注册同一类型，后注册的覆盖先注册的"""
        registry = WorkflowRegistry()
        registry.register(CommandType.DEBUG, DebugWorkflow)
        registry.register(CommandType.DEBUG, FullRunWorkflow)
        cls = registry.get(CommandType.DEBUG)
        assert cls == FullRunWorkflow
        assert cls.name == "full_run"


class TestWorkflowRegistryQuery:
    def test_get_found(self) -> None:
        registry = create_default_registry()
        cls = registry.get(CommandType.DEBUG)
        assert cls is not None
        assert issubclass(cls, BaseWorkflow)

    def test_get_not_found(self) -> None:
        registry = WorkflowRegistry()
        cls = registry.get(CommandType.DEBUG)
        assert cls is None

    def test_get_or_fail_found(self) -> None:
        registry = create_default_registry()
        cls = registry.get_or_fail(CommandType.CREATE_SITE)
        assert cls is not None

    def test_get_or_fail_not_found(self) -> None:
        registry = WorkflowRegistry()
        with pytest.raises(KeyError, match="未注册"):
            registry.get_or_fail(CommandType.DEBUG)

    def test_has(self) -> None:
        registry = create_default_registry()
        assert registry.has(CommandType.DEBUG) is True
        assert registry.has(CommandType.CREATE_SITE) is True

    def test_has_not_registered(self) -> None:
        registry = WorkflowRegistry()
        assert registry.has(CommandType.DEBUG) is False


class TestWorkflowRegistryUnregister:
    def test_unregister(self) -> None:
        registry = create_default_registry()
        assert registry.count == 7
        registry.unregister(CommandType.DEBUG)
        assert registry.count == 6
        assert registry.has(CommandType.DEBUG) is False

    def test_unregister_nonexistent(self) -> None:
        registry = WorkflowRegistry()
        registry.unregister(CommandType.DEBUG)  # 不应报错

    def test_clear(self) -> None:
        registry = create_default_registry()
        assert registry.count == 7
        registry.clear()
        assert registry.count == 0


class TestWorkflowRegistryProperties:
    def test_registered_names(self) -> None:
        registry = create_default_registry()
        names = registry.registered_names
        assert "create_site" in names
        assert "debug" in names
        assert "full_run" in names
        assert len(names) == 7

    def test_all_mappings_returns_copy(self) -> None:
        registry = create_default_registry()
        mappings = registry.all_mappings()
        # 修改副本不应影响原始 registry
        mappings.clear()
        assert registry.count == 7


class TestWorkflowRegistryInstantiation:
    """从 Registry 获取 Workflow 类并实例化"""

    def test_instantiate_and_execute(self) -> None:
        import asyncio
        from command.models import Command, CommandParams
        from workflow.context import ContextManager

        registry = create_default_registry()
        cls = registry.get_or_fail(CommandType.DEBUG)
        workflow = cls()

        cmd = Command(type=CommandType.DEBUG, params=CommandParams(site_name="test"))
        ctx = ContextManager.create(site_name="test")

        result = asyncio.run(workflow.execute(cmd, ctx))
        assert result.is_success


class TestCreateDefaultRegistry:
    def test_default_has_7_workflows(self) -> None:
        registry = create_default_registry()
        assert registry.count == 7

    def test_default_has_all_command_types(self) -> None:
        registry = create_default_registry()
        for cmd_type in CommandType:
            assert registry.has(cmd_type), f"缺少 {cmd_type.value}"

    def test_default_workflows_are_stubs(self) -> None:
        registry = create_default_registry()
        for cmd_type in CommandType:
            cls = registry.get(cmd_type)
            assert cls is not None
            # 所有默认 Workflow 应该是 stubs 模块中的
            assert cls.__module__ == "workflow.stubs"
