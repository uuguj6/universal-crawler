"""
Workflow Engine — Workflow 调度与执行引擎

职责:
    1. 管理 Workflow 状态转换（START → VALIDATE → DISPATCH → WAIT → FINISH/FAIL）
    2. 路由 Command 到对应的 Workflow 实现
    3. 管理 Workflow 生命周期
    4. 统一错误处理

使用方式:
    from workflow.engine import WorkflowEngine, create_default_engine

    engine = create_default_engine()
    result = await engine.execute(command)
"""

from __future__ import annotations

from typing import Optional

from command.dispatcher import dispatch
from command.models import Command, CommandType, CommandStatus
from command.validator import validate as validate_command

from workflow.base import (
    BaseWorkflow,
    WorkflowResult,
    WorkflowState,
    WorkflowStatus,
    WorkflowError,
    WorkflowValidationError,
    WorkflowExecutionError,
    WorkflowCancelledError,
    WorkflowStateTransitionError,
    validate_state_transition,
)
from workflow.context import (
    ContextManager,
    ContextNotFoundError,
    SiteContext,
    SiteStatus,
    TaskStatus,
)


def _get_all_workflows():
    """Lazy load ALL_WORKFLOWS to avoid circular imports"""
    from workflow.stubs import ALL_WORKFLOWS
    return ALL_WORKFLOWS


class WorkflowManager:
    """Workflow 生命周期管理器

    管理单个 Workflow 执行实例的状态转换。
    每次 execute() 调用创建一个 WorkflowManager 实例。

    Usage:
        mgr = WorkflowManager(command, context)
        await mgr.run()
        result = mgr.result
    """

    def __init__(
        self,
        command: Command,
        context: SiteContext,
    ) -> None:
        self.command = command
        self.context = context
        self.state: WorkflowState = WorkflowState.START
        self.result: Optional[WorkflowResult] = None

    # ── 状态管理 ──────────────────────────────────────────────────────

    def transition(self, to_state: WorkflowState) -> None:
        """执行状态转换

        Args:
            to_state: 目标状态

        Raises:
            WorkflowStateTransitionError: 转换非法
        """
        validate_state_transition(self.state, to_state)
        self.state = to_state

    @property
    def is_terminal(self) -> bool:
        """是否已到达终点状态"""
        return self.state in (WorkflowState.FINISH, WorkflowState.FAIL)

    # ── 执行流程 ──────────────────────────────────────────────────────

    async def run(self, workflow: BaseWorkflow) -> WorkflowResult:
        """执行完整的 Workflow 生命周期

        Args:
            workflow: 具体 Workflow 实现

        Returns:
            WorkflowResult 执行结果
        """
        try:
            # START (already in START state)
            self.context = self._on_start()

            # VALIDATE
            self.transition(WorkflowState.VALIDATE)
            self._on_validate()

            # DISPATCH
            self.transition(WorkflowState.DISPATCH)
            self._on_dispatch()

            # WAIT (execute workflow)
            self.transition(WorkflowState.WAIT)
            result = await self._on_execute(workflow)

            # FINISH
            self.transition(WorkflowState.FINISH)
            self._on_finish(result)

            return result

        except WorkflowCancelledError as e:
            self.state = WorkflowState.FAIL
            result = WorkflowResult.cancelled(
                command_id=self.command.id,
                context_id=self.context.context_id,
            )
            self._on_fail(self.context, e)
            return result

        except WorkflowError as e:
            self.state = WorkflowState.FAIL
            result = WorkflowResult.failed(
                error=str(e),
                command_id=self.command.id,
                context_id=self.context.context_id,
            )
            self._on_fail(self.context, e)
            return result

        except Exception as e:
            self.state = WorkflowState.FAIL
            result = WorkflowResult.failed(
                error=f"未预期的错误: {e}",
                command_id=self.command.id,
                context_id=self.context.context_id,
            )
            self._on_fail(self.context, e)
            return result

    # ── 内部步骤 ──────────────────────────────────────────────────────

    def _on_start(self) -> SiteContext:
        """START 步骤：设置 Context 初始状态"""
        ctx = self.context
        ctx.task.command_id = self.command.id
        ctx.task.command_type = self.command.type.value
        ctx.task.mode = "debug"  # 默认 debug
        ctx.task.started_at = __import__("datetime").datetime.now()
        ctx.task.status = TaskStatus.RUNNING
        ctx.site.status = SiteStatus.NEW
        ctx.task.current_step = 1
        ctx.task.total_steps = 5  # START→VALIDATE→DISPATCH→WAIT→FINISH

        # 从 Command 同步字段
        if self.command.params.fields:
            ctx.fields.user_requested = list(self.command.params.fields)
        if self.command.params.keyword:
            ctx.task.keyword = self.command.params.keyword
        if self.command.params.output_format:
            ctx.config.output_format = self.command.params.output_format

        ContextManager.save(ctx)
        return ctx

    def _on_validate(self) -> None:
        """VALIDATE 步骤：校验 Command 和 Context"""
        result = validate_command(self.command)
        if not result:
            errors = "; ".join(f"{e.field}: {e.message}" for e in result.errors)
            raise WorkflowValidationError(f"Command 校验失败: {errors}")

        if not self.context.site.name:
            raise WorkflowValidationError("Context 缺少站点名")

        self.context.task.current_step = 2
        ContextManager.save(self.context)

    def _on_dispatch(self) -> None:
        """DISPATCH 步骤：派发 Command"""
        from command.dispatcher import dispatch as dispatch_command
        routing = dispatch_command(self.command)
        self.context.metadata.workflow_name = routing.workflow_name
        self.context.task.current_step = 3
        ContextManager.save(self.context)

    async def _on_execute(self, workflow: BaseWorkflow) -> WorkflowResult:
        """WAIT 步骤：执行具体 Workflow"""
        result = await workflow.execute(self.command, self.context)
        result.command_id = self.command.id
        result.context_id = self.context.context_id
        self.context.task.current_step = 4
        ContextManager.save(self.context)
        return result

    def _on_finish(self, result: WorkflowResult) -> None:
        """FINISH 步骤：完成处理"""
        self.context.task.status = TaskStatus.COMPLETED
        self.context.site.status = SiteStatus.COMPLETED
        self.context.task.current_step = 5

        # 同步结果到 Context
        if result.preview_data:
            self.context.output.preview_data = list(result.preview_data)
        if result.file_path:
            self.context.output.full_data_path = result.file_path
        if result.data.get("total_count"):
            self.context.output.total_count = result.data["total_count"]

        ContextManager.save(self.context)

    def _on_fail(self, context: SiteContext, error: Exception) -> None:
        """FAIL 步骤：失败处理"""
        context.task.status = TaskStatus.FAILED
        context.site.status = SiteStatus.FAILED
        ContextManager.save(context)


# ══════════════════════════════════════════════════════════════════════════
# Workflow Engine
# ══════════════════════════════════════════════════════════════════════════

class WorkflowEngine:
    """Workflow Engine

    负责：
        1. 注册 Workflow 实现
        2. 将 Command 路由到对应的 Workflow
        3. 创建/加载 Context
        4. 调度 WorkflowManager 执行

    Usage:
        engine = WorkflowEngine()
        engine.register(create_site_workflow)
        await engine.execute(command)
    """

    def __init__(self) -> None:
        self._workflows: dict[str, BaseWorkflow] = {}

    # ── 注册 ──────────────────────────────────────────────────────────

    def register(self, workflow: BaseWorkflow) -> None:
        """注册一个 Workflow

        Args:
            workflow: BaseWorkflow 实例
        """
        if not workflow.name:
            raise WorkflowError(f"Workflow 缺少名称: {workflow}")
        self._workflows[workflow.name] = workflow

    def register_all(self, workflows: list[BaseWorkflow]) -> None:
        """批量注册 Workflow

        Args:
            workflows: BaseWorkflow 实例列表
        """
        for wf in workflows:
            self.register(wf)

    def get_workflow(self, name: str) -> Optional[BaseWorkflow]:
        """根据名称获取 Workflow

        Args:
            name: Workflow 名称

        Returns:
            BaseWorkflow 实例，未找到时返回 None
        """
        return self._workflows.get(name)

    @property
    def registered_names(self) -> list[str]:
        """已注册的所有 Workflow 名称"""
        return list(self._workflows.keys())

    @property
    def count(self) -> int:
        """已注册的 Workflow 数量"""
        return len(self._workflows)

    # ── 路由 ──────────────────────────────────────────────────────────

    def route(self, command: Command) -> Optional[BaseWorkflow]:
        """根据 Command 类型路由到对应的 Workflow

        使用 command.dispatcher 获取目标 Workflow 名称，
        然后从注册表中查找对应的 Workflow 实例。

        Args:
            command: 已校验的 Command

        Returns:
            BaseWorkflow 实例，未找到时返回 None
        """
        from command.dispatcher import dispatch as dispatch_command
        routing = dispatch_command(command)
        return self._workflows.get(routing.workflow_name)

    # ── 执行 ──────────────────────────────────────────────────────────

    async def execute(self, command: Command) -> WorkflowResult:
        """执行完整的 Workflow 流程

        1. 创建/加载 Context
        2. 路由到对应 Workflow
        3. 通过 WorkflowManager 执行生命周期
        4. 返回结果

        Args:
            command: 要执行的 Command（需已通过校验）

        Returns:
            WorkflowResult 执行结果

        Usage:
            cmd = parse("新网站 淘宝 https://taobao.com 字段：标题")
            result = validate(cmd)
            if result.is_valid:
                wf_result = await engine.execute(cmd)
        """
        # 创建或加载 Context
        context = self._resolve_context(command)

        # 路由到对应 Workflow
        workflow = self.route(command)
        if workflow is None:
            from command.dispatcher import dispatch as dispatch_command
            routing = dispatch_command(command)
            return WorkflowResult.failed(
                error=f"Workflow '{routing.workflow_name}' 未注册",
                command_id=command.id,
                context_id=context.context_id,
            )

        # 通过 WorkflowManager 执行
        manager = WorkflowManager(command, context)
        result = await manager.run(workflow)

        # 如果结果是失败且没有 context_id，补上
        if not result.context_id:
            result.context_id = context.context_id

        return result

    # ── 内部 ──────────────────────────────────────────────────────────

    def _resolve_context(self, command: Command) -> SiteContext:
        """解析 Context

        优先从磁盘加载已有 Context（根据 site_name 或 site_path）。
        如果没有则创建新的。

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

        # 创建新 Context
        ctx = ContextManager.create(
            site_name=site_name,
            entry_url=command.params.url or "",
            source=command.metadata.source.value if command.metadata else "manual",
        )
        return ctx

    def __repr__(self) -> str:
        return f"WorkflowEngine(workflows={len(self._workflows)})"


# ══════════════════════════════════════════════════════════════════════════
# 工厂函数
# ══════════════════════════════════════════════════════════════════════════


def create_default_engine() -> WorkflowEngine:
    """创建默认的 WorkflowEngine（注册全部 7 种 Workflow）"""
    engine = WorkflowEngine()
    engine.register_all(_get_all_workflows())
    return engine
