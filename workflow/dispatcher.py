"""
Workflow Dispatcher — Command → Workflow → Result 的调度管线

职责:
    1. 接收一个已校验的 Command
    2. 通过 WorkflowRegistry 查找对应的 Workflow 类
    3. 创建/加载 Context
    4. 通过 WorkflowManager 执行 Workflow 生命周期
    5. 返回 WorkflowResult

Dispatcher 与 Core 的解耦:
    - Dispatcher 不直接引用任何 core/ 模块
    - Dispatcher 通过 BaseWorkflow 接口与 Workflow 交互
    - Workflow 实现类可以调用 core/（但 core/ 不感知 Workflow）
    - Dispatcher 可以做所有调度工作，不需要 core/ 的任何支持

使用方式:
    from workflow.dispatcher import WorkflowDispatcher, create_default_dispatcher

    dispatcher = create_default_dispatcher()
    result = await dispatcher.dispatch(command)
"""

from __future__ import annotations

from typing import Optional

from command.models import Command, CommandType
from command.validator import validate as validate_command

from workflow.base import (
    BaseWorkflow,
    WorkflowResult,
    WorkflowError,
)
from workflow.context import (
    SiteContext,
    ContextManager,
    ContextNotFoundError,
)
from workflow.engine import WorkflowManager
from workflow.registry import WorkflowRegistry, create_default_registry


class WorkflowDispatcher:
    """Workflow Dispatcher

    负责调度 Command → Workflow → Result 的完整管线。

    Dispatcher 是 Workflow 层的公共入口点。
    所有外部模块（CLI、MCP、Plugin）都通过 Dispatcher 提交 Command。

    Usage:
        dispatcher = WorkflowDispatcher()

        # 同步分发
        result = await dispatcher.dispatch(command)

        # 异步通知（fire-and-forget）
        await dispatcher.dispatch_async(command)
    """

    def __init__(
        self,
        registry: Optional[WorkflowRegistry] = None,
    ) -> None:
        self.registry = registry or create_default_registry()
        """Workflow 注册中心"""

    # ── 分发入口 ──────────────────────────────────────────────────────

    async def dispatch(self, command: Command) -> WorkflowResult:
        """分发一个 Command 到对应 Workflow

        这是 Dispatcher 的核心方法。
        执行完整的 Command → Workflow → Result 管线。

        管线流程:
            1. 校验 Command 合法性
            2. 在 Registry 中查找对应的 Workflow 类
            3. 实例化 Workflow
            4. 创建/加载 Context
            5. 通过 WorkflowManager 执行生命周期
            6. 返回 WorkflowResult

        Args:
            command: 要分发的 Command（应已通过 parse() 解析）

        Returns:
            WorkflowResult 对象
                result.is_success → True 表示执行成功
                result.is_failed  → True 表示执行失败

        Usage:
            result = await dispatcher.dispatch(cmd)
            if result.is_success:
                print(f"成功: {result.data}")
            else:
                print(f"失败: {result.error}")
        """
        # 1. 校验
        validation = validate_command(command)
        if not validation:
            errors = "; ".join(f"{e.field}: {e.message}" for e in validation.errors)
            return WorkflowResult.failed(
                error=f"Command 校验失败: {errors}",
                command_id=command.id,
            )

        # 2. 查找 Workflow
        try:
            workflow_class = self.registry.get_or_fail(command.type)
        except KeyError as e:
            return WorkflowResult.failed(
                error=str(e),
                command_id=command.id,
            )

        # 3. 实例化 Workflow
        workflow = workflow_class()

        # 4. 创建/加载 Context
        context = self._resolve_context(command)

        # 5. 通过 WorkflowManager 执行
        manager = WorkflowManager(command, context)
        result = await manager.run(workflow)

        # 6. 返回结果
        if not result.context_id:
            result.context_id = context.context_id
        return result

    async def dispatch_async(
        self,
        command: Command,
    ) -> WorkflowResult:
        """异步分发（与 dispatch 行为相同，保留 fire-and-forget 接口）

        dispatch_async 当前行为与 dispatch 相同。
        未来版本中，dispatch_async 可能支持后台执行并立即返回。

        Args:
            command: 要分发的 Command

        Returns:
            WorkflowResult 对象
        """
        return await self.dispatch(command)

    # ── 快捷方法 ──────────────────────────────────────────────────────

    async def dispatch_parse(
        self,
        dsl_text: str,
    ) -> WorkflowResult:
        """解析 DSL 并分发（一步完成）

        将 parse() 和 dispatch() 合并为一个调用。

        Args:
            dsl_text: DSL 指令文本

        Returns:
            WorkflowResult 对象
        """
        from command.parser import parse as parse_dsl

        try:
            command = parse_dsl(dsl_text)
        except Exception as e:
            return WorkflowResult.failed(error=f"DSL 解析失败: {e}")

        return await self.dispatch(command)

    # ── 注册代理 ─────────────────────────────────────────────────────

    def register_workflow(
        self,
        command_type: CommandType,
        workflow_class: type[BaseWorkflow],
    ) -> None:
        """注册一个 Workflow（代理到 Registry）

        Args:
            command_type: 要绑定的 CommandType
            workflow_class: Workflow 类

        Usage:
            dispatcher.register_workflow(CommandType.DEBUG, MyDebugWorkflow)
        """
        self.registry.register(command_type, workflow_class)

    # ── 内部方法 ──────────────────────────────────────────────────────

    def _resolve_context(self, command: Command) -> SiteContext:
        """解析 Context

        优先从磁盘加载已有 Context，否则创建新的。

        Args:
            command: 当前 Command

        Returns:
            SiteContext 对象
        """
        site_name = command.params.site_name or command.params.site_path or ""

        if site_name and ContextManager.exists(site_name):
            try:
                return ContextManager.load(site_name)
            except ContextNotFoundError:
                pass

        return ContextManager.create(
            site_name=site_name,
            entry_url=command.params.url or "",
            source=command.metadata.source.value if command.metadata else "manual",
        )

    # ── 字符串表示 ────────────────────────────────────────────────────

    def __repr__(self) -> str:
        return (
            f"WorkflowDispatcher("
            f"registry_count={self.registry.count}, "
            f"types={[t.value for t in self.registry.registered_types]}"
            f")"
        )


# ══════════════════════════════════════════════════════════════════════════
# 工厂函数
# ══════════════════════════════════════════════════════════════════════════

def create_default_dispatcher() -> WorkflowDispatcher:
    """创建默认的 WorkflowDispatcher

    使用默认的 WorkflowRegistry（含全部 7 种 Stub Workflow）。

    Returns:
        配置好的 WorkflowDispatcher 实例

    Usage:
        dispatcher = create_default_dispatcher()
        result = await dispatcher.dispatch(cmd)
    """
    registry = create_default_registry()
    return WorkflowDispatcher(registry=registry)
