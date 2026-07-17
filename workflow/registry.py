"""
Workflow Registry — 统一的 Workflow 注册中心

职责:
    1. 管理所有 Workflow 的注册与查询
    2. 维护 CommandType → Workflow 类的映射关系
    3. 提供默认的 Stub 注册（7 种 Workflow 初始注册）
    4. 支持运行时动态注册/注销

Workflow 与 Core 严格解耦:
    - Registry 只存储 Workflow 的类引用（不存储实例）
    - Core 完全不感知 Registry 的存在
    - Registry 可以引用 Core（Workflow 可以调用 Core）
    - Core 不得依赖 Registry

使用方式:
    from workflow.registry import WorkflowRegistry, create_default_registry

    registry = create_default_registry()
    wf_class = registry.get(CommandType.DEBUG)
    if wf_class:
        workflow = wf_class()
        result = await workflow.execute(command, context)
"""

from __future__ import annotations

from typing import Optional

from command.models import CommandType

from workflow.base import BaseWorkflow
from workflow.stubs import (
    CreateSiteWorkflow,
    DebugWorkflow,
    FullRunWorkflow,
    ChangeKeywordWorkflow,
    ReanalyzeWorkflow,
    RebuildWorkflow,
    ExportWorkflow,
)


class WorkflowRegistry:
    """Workflow 注册中心

    维护 CommandType 到 Workflow 类的映射。
    所有 Workflow 查询必须通过此 Registry。

    Usage:
        registry = WorkflowRegistry()
        registry.register(CommandType.DEBUG, DebugWorkflow)
        wf_class = registry.get(CommandType.DEBUG)
    """

    def __init__(self) -> None:
        self._mappings: dict[CommandType, type[BaseWorkflow]] = {}
        """CommandType → Workflow 类的映射"""

    # ── 注册 ──────────────────────────────────────────────────────────

    def register(
        self,
        command_type: CommandType,
        workflow_class: type[BaseWorkflow],
    ) -> None:
        """注册一个 Workflow

        Args:
            command_type: 要绑定的 CommandType
            workflow_class: Workflow 类（非实例）

        Raises:
            TypeError: workflow_class 不是 BaseWorkflow 的子类
            ValueError: command_type 已注册（可调用 unregister 后重新注册）
        """
        if not isinstance(command_type, CommandType):
            raise TypeError(f"command_type 必须是 CommandType 枚举，收到 {type(command_type).__name__}")

        if not (isinstance(workflow_class, type) and issubclass(workflow_class, BaseWorkflow)):
            raise TypeError(f"workflow_class 必须是 BaseWorkflow 的子类，收到 {workflow_class}")

        self._mappings[command_type] = workflow_class

    def register_all(self, mapping: dict[CommandType, type[BaseWorkflow]]) -> None:
        """批量注册 Workflow

        Args:
            mapping: CommandType 到 Workflow 类的映射字典
        """
        for cmd_type, wf_class in mapping.items():
            self.register(cmd_type, wf_class)

    # ── 查询 ──────────────────────────────────────────────────────────

    def get(self, command_type: CommandType) -> Optional[type[BaseWorkflow]]:
        """根据 CommandType 查找 Workflow 类

        Args:
            command_type: 要查询的 CommandType

        Returns:
            Workflow 类，未找到时返回 None
        """
        return self._mappings.get(command_type)

    def get_or_fail(self, command_type: CommandType) -> type[BaseWorkflow]:
        """查找 Workflow 类，未找到时抛出 KeyError

        Args:
            command_type: 要查询的 CommandType

        Returns:
            Workflow 类

        Raises:
            KeyError: 未找到对应 Workflow
        """
        wf_class = self._mappings.get(command_type)
        if wf_class is None:
            raise KeyError(f"未注册的 CommandType: {command_type.value}")
        return wf_class

    def has(self, command_type: CommandType) -> bool:
        """检查指定 CommandType 是否已注册

        Args:
            command_type: 要检查的 CommandType

        Returns:
            True 表示已注册
        """
        return command_type in self._mappings

    # ── 注销 ──────────────────────────────────────────────────────────

    def unregister(self, command_type: CommandType) -> None:
        """注销指定 CommandType 的 Workflow

        Args:
            command_type: 要注销的 CommandType
        """
        self._mappings.pop(command_type, None)

    def clear(self) -> None:
        """清空所有注册"""
        self._mappings.clear()

    # ── 状态查询 ──────────────────────────────────────────────────────

    @property
    def count(self) -> int:
        """已注册的 Workflow 数量"""
        return len(self._mappings)

    @property
    def registered_types(self) -> list[CommandType]:
        """所有已注册的 CommandType 列表"""
        return list(self._mappings.keys())

    @property
    def registered_names(self) -> list[str]:
        """所有已注册的 Workflow 名称列表"""
        return [cls.name for cls in self._mappings.values()]

    def all_mappings(self) -> dict[CommandType, type[BaseWorkflow]]:
        """获取所有映射的只读副本"""
        return dict(self._mappings)


# ══════════════════════════════════════════════════════════════════════════
# 默认注册表工厂
# ══════════════════════════════════════════════════════════════════════════

_STUB_MAPPING: dict[CommandType, type[BaseWorkflow]] = {
    CommandType.CREATE_SITE: CreateSiteWorkflow,
    CommandType.DEBUG: DebugWorkflow,
    CommandType.FULL_RUN: FullRunWorkflow,
    CommandType.CHANGE_KEYWORD: ChangeKeywordWorkflow,
    CommandType.REANALYZE: ReanalyzeWorkflow,
    CommandType.REBUILD: RebuildWorkflow,
    CommandType.EXPORT: ExportWorkflow,
}


def create_default_registry() -> WorkflowRegistry:
    """创建默认的 WorkflowRegistry（注册全部 7 种 Stub Workflow）

    这是大多数情况下使用的工厂方法。
    返回的 Registry 中所有 Workflow 均为空实现（Stub）。

    Returns:
        配置好的 WorkflowRegistry 实例

    Usage:
        registry = create_default_registry()
        registry.count          # → 7
        registry.has(DEBUG)     # → True
    """
    registry = WorkflowRegistry()
    registry.register_all(_STUB_MAPPING)
    return registry
