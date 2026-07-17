"""
Pipeline — 统一执行管线

连接 Command → Context → Dispatcher → Understanding → WorkflowResult 的完整数据流。

Pipeline 是 Universal Crawler 的顶层入口。
所有外部调用（CLI / MCP / API）都通过 Pipeline 执行。

数据流:
    Natural Language
        ↓
    parse() → Command
        ↓
    validate() → valid Command
        ↓
    ContextManager → Context
        ↓
    WorkflowDispatcher.dispatch() → WorkflowManager → Workflow
        ↓
    UnderstandingEngine.analyze() → PageKnowledge (if needed)
        ↓
    WorkflowResult
        ↓
    PipelineResult
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Optional

from command.parser import parse as parse_dsl
from command.models import Command

from workflow.context import ContextManager
from workflow.dispatcher import WorkflowDispatcher, create_default_dispatcher
from workflow.base import WorkflowResult, WorkflowStatus
from workflow.registry import WorkflowRegistry

from understanding.engine import (
    UnderstandingEngine,
    create_default_engine as create_default_understanding,
)
from understanding.models import PageKnowledge, UnderstandingResult

from pipeline.exceptions import (
    PipelineError,
    ParseError,
    ValidationError,
    DispatchError,
    ExecutionError,
    UnderstandingError,
)
from pipeline.events import (
    EventType,
    Event,
    EventBus,
    StubEventBus,
    PipelineEvents,
)
from pipeline.logging import Logger, StubLogger


@dataclass
class PipelineResult:
    """Pipeline 执行结果

    包含完整的执行链路信息。
    """
    success: bool = True
    """是否成功"""
    command: Optional[Command] = None
    """解析后的 Command"""
    workflow_result: Optional[WorkflowResult] = None
    """Workflow 执行结果"""
    knowledge: Optional[PageKnowledge] = None
    """页面理解结果（如有）"""
    error: Optional[str] = None
    """错误信息"""
    error_source: str = ""
    """错误来源（pipeline / parse / validation / dispatch / execution / understanding）"""
    duration_ms: float = 0.0
    """总耗时（毫秒）"""
    events_published: int = 0
    """发布的事件数"""

    @property
    def is_success(self) -> bool:
        return self.success

    @property
    def is_failure(self) -> bool:
        return not self.success


class Pipeline:
    """统一执行管线

    Pipeline 是整个 Universal Crawler 的顶层入口。
    所有外部调用通过 Pipeline 执行。

    Pipeline 不新增业务能力，只负责连接已有模块。
    所有业务逻辑在底层的 Workflow / Understanding 中。

    Usage:
        pipeline = create_default_pipeline()
        result = await pipeline.run("新网站 淘宝 https://taobao.com 字段：标题、价格")
        if result.is_success:
            print(result.workflow_result)
        else:
            print(f"错误: {result.error}")
    """

    def __init__(
        self,
        dispatcher: Optional[WorkflowDispatcher] = None,
        understanding: Optional[UnderstandingEngine] = None,
        event_bus: Optional[EventBus] = None,
        logger: Optional[Logger] = None,
    ) -> None:
        self._dispatcher = dispatcher or create_default_dispatcher()
        """Workflow 分发器"""
        self._understanding = understanding or create_default_understanding()
        """Understanding Engine"""
        self._event_bus = event_bus or StubEventBus()
        """事件总线"""
        self._logger = logger or StubLogger()
        """日志记录器"""
        self._events = PipelineEvents()
        """事件工厂"""

    # ── 属性 ──────────────────────────────────────────────────────────

    @property
    def dispatcher(self) -> WorkflowDispatcher:
        return self._dispatcher

    @property
    def understanding(self) -> UnderstandingEngine:
        return self._understanding

    @property
    def event_bus(self) -> EventBus:
        return self._event_bus

    @property
    def logger(self) -> Logger:
        return self._logger

    # ── 核心方法 ──────────────────────────────────────────────────────

    async def run(
        self,
        dsl_text: str,
    ) -> PipelineResult:
        """执行完整的 Pipeline

        数据流:
            1. 解析 DSL → Command
            2. 校验 Command
            3. 创建/加载 Context
            4. 分发到 Workflow
            5. 执行 Workflow（可能调用 Understanding）
            6. 返回 PipelineResult

        Args:
            dsl_text: 用户输入的 DSL 指令

        Returns:
            PipelineResult 对象

        Usage:
            result = await pipeline.run("预览 淘宝")
            result = await pipeline.run("新网站 淘宝 https://taobao.com 字段：标题")
        """
        start = datetime.now()
        events_count = 0

        # ── Step 1: 解析 DSL → Command ───────────────────────────────
        try:
            command = parse_dsl(dsl_text)
            self._logger.info("DSL 解析完成", command_type=command.type.value)
            self._event_bus.publish(
                self._events.on_command_parsed(command.type.value)
            )
            events_count += 1
        except Exception as e:
            return self._error_result(
                error=f"DSL 解析失败: {e}",
                source="parse",
                start=start,
            )

        # ── Step 2: 校验 Command ─────────────────────────────────────
        from command.validator import validate

        validation = validate(command)
        if not validation:
            errors = "; ".join(f"{e.field}: {e.message}" for e in validation.errors)
            return self._error_result(
                error=f"Command 校验失败: {errors}",
                source="validation",
                start=start,
            )

        self._logger.info("Command 校验通过", command_id=command.id)

        # ── Step 3: 创建/加载 Context ────────────────────────────────
        site_name = command.params.site_name or command.params.site_path or ""
        if site_name and ContextManager.exists(site_name):
            context = ContextManager.load(site_name)
            self._logger.info("Context 已存在", site_name=site_name)
        else:
            context = ContextManager.create(
                site_name=site_name,
                entry_url=command.params.url or "",
            )
            self._logger.info("Context 已创建", site_name=site_name)

        # ── Step 4: 分发到 Workflow ──────────────────────────────────
        try:
            workflow_result = await self._dispatcher.dispatch(command)
            events_count += 1
        except Exception as e:
            return self._error_result(
                error=f"Workflow 执行失败: {e}",
                source="execution",
                start=start,
            )

        # ── Step 5: 触发 Understanding 如果 Workflow 需要 ────────────
        knowledge = None
        if (
            workflow_result.is_success
            and context.site.entry_url
        ):
            try:
                self._event_bus.publish(
                    Event(
                        type=EventType.UNDERSTANDING_START,
                        data={"url": context.site.entry_url},
                    )
                )
                events_count += 1

                understanding_result = await self._understanding.analyze(
                    url=context.site.entry_url,
                    user_fields=context.fields.user_requested,
                )

                if understanding_result.success:
                    knowledge = understanding_result.knowledge
                    self._event_bus.publish(
                        self._events.on_page_understood(
                            url=context.site.entry_url,
                            page_type=knowledge.page_type.value if knowledge else "",
                            field_count=knowledge.field_count if knowledge else 0,
                        )
                    )
                    events_count += 1
            except Exception as e:
                self._logger.warning("页面理解失败", error=str(e))

        # ── Step 6: 完成 ─────────────────────────────────────────────
        pipeline_result = PipelineResult(
            success=workflow_result.is_success,
            command=command,
            workflow_result=workflow_result,
            knowledge=knowledge,
            duration_ms=(datetime.now() - start).total_seconds() * 1000,
            events_published=events_count,
        )

        self._event_bus.publish(
            self._events.on_workflow_finished(
                workflow_name=command.type.value,
                success=workflow_result.is_success,
                total_count=workflow_result.data.get("total_count", 0)
                if workflow_result.data else 0,
            )
        )

        self._event_bus.publish(
            Event(
                type=EventType.PIPELINE_COMPLETED,
                data={
                    "success": pipeline_result.success,
                    "duration_ms": pipeline_result.duration_ms,
                },
            )
        )
        events_count += 2

        pipeline_result.events_published = events_count
        return pipeline_result

    # ── 快捷方法 ─────────────────────────────────────────────────────

    async def run_command(
        self,
        command: Command,
    ) -> PipelineResult:
        """直接执行已解析的 Command（跳过 parse 步骤）

        用于 CLI / MCP / API 直接传入 Command。

        Args:
            command: 已解析的 Command

        Returns:
            PipelineResult 对象
        """
        return await self.run(command.origin or str(command.type.value))

    # ── 内部方法 ─────────────────────────────────────────────────────

    def _error_result(
        self,
        error: str,
        source: str = "",
        start: Optional[datetime] = None,
    ) -> PipelineResult:
        """创建错误结果（统一错误处理）"""
        duration = 0.0
        if start:
            duration = (datetime.now() - start).total_seconds() * 1000

        self._logger.error(error, source=source)
        self._event_bus.publish(self._events.on_error(source=source, message=error))

        return PipelineResult(
            success=False,
            error=error,
            error_source=source,
            duration_ms=duration,
            events_published=1,
        )


# ══════════════════════════════════════════════════════════════════════════
# 工厂函数
# ══════════════════════════════════════════════════════════════════════════

def create_default_pipeline() -> Pipeline:
    """创建默认的 Pipeline

    使用默认的 WorkflowDispatcher 和 UnderstandingEngine。
    所有业务能力均为 Stub。

    Returns:
        配置好的 Pipeline 实例

    Usage:
        pipeline = create_default_pipeline()
        result = await pipeline.run("预览 测试")
    """
    return Pipeline(
        dispatcher=create_default_dispatcher(),
        understanding=create_default_understanding(),
        event_bus=StubEventBus(),
        logger=StubLogger(silent=True),
    )
