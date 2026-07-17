"""
Tests for pipeline/ — Unified Pipeline
"""

import asyncio

import pytest

from pipeline import (
    Pipeline,
    PipelineResult,
    create_default_pipeline,
    PipelineError,
    ParseError,
    ValidationError,
    DispatchError,
    ExecutionError,
    UnderstandingError,
    EventType,
    Event,
    EventBus,
    StubEventBus,
    PipelineEvents,
    Logger,
    StubLogger,
)


# ══════════════════════════════════════════════════════════════════════════
# 异常测试
# ══════════════════════════════════════════════════════════════════════════

class TestPipelineExceptions:
    def test_parse_error(self) -> None:
        err = ParseError("无法识别", origin="hello")
        assert "无法识别" in str(err)
        assert err.source == "parse"
        assert err.origin == "hello"

    def test_validation_error(self) -> None:
        err = ValidationError("缺少 URL", field="url")
        assert err.field == "url"
        assert err.source == "validation"

    def test_dispatch_error(self) -> None:
        err = DispatchError("未注册", command_type="UNKNOWN")
        assert err.command_type == "UNKNOWN"

    def test_execution_error(self) -> None:
        err = ExecutionError("采集失败", workflow="debug")
        assert err.workflow == "debug"

    def test_understanding_error(self) -> None:
        err = UnderstandingError("页面加载失败", url="https://test.com")
        assert err.url == "https://test.com"

    def test_pipeline_error_hierarchy(self) -> None:
        """所有异常继承自 PipelineError"""
        assert issubclass(ParseError, PipelineError)
        assert issubclass(ValidationError, PipelineError)
        assert issubclass(DispatchError, PipelineError)
        assert issubclass(ExecutionError, PipelineError)
        assert issubclass(UnderstandingError, PipelineError)


# ══════════════════════════════════════════════════════════════════════════
# Events 测试
# ══════════════════════════════════════════════════════════════════════════

class TestEventType:
    def test_all_types(self) -> None:
        expected = {
            "workflow.start", "command.parsed", "command.validated",
            "dispatch.start", "dispatch.completed", "page.understood",
            "workflow.finished", "pipeline.completed", "error",
            "understanding.start",
        }
        assert {t.value for t in EventType} == expected


class TestEvent:
    def test_default_event(self) -> None:
        event = Event(type=EventType.WORKFLOW_START)
        assert event.type == EventType.WORKFLOW_START
        assert event.data == {}

    def test_with_data(self) -> None:
        event = Event(
            type=EventType.ERROR,
            data={"message": "test error"},
            source="test",
        )
        assert event.data["message"] == "test error"
        assert event.source == "test"


class TestStubEventBus:
    def test_publish(self) -> None:
        bus = StubEventBus()
        bus.publish(Event(type=EventType.WORKFLOW_START))
        assert bus.event_count == 1

    def test_subscribe_and_publish(self) -> None:
        bus = StubEventBus()
        received = []

        def handler(event: Event) -> None:
            received.append(event)

        bus.subscribe(EventType.WORKFLOW_START, handler)
        bus.publish(Event(type=EventType.WORKFLOW_START))
        assert len(received) == 1

    def test_unsubscribe(self) -> None:
        bus = StubEventBus()
        received = []

        def handler(event: Event) -> None:
            received.append(event)

        bus.subscribe(EventType.WORKFLOW_START, handler)
        bus.unsubscribe(EventType.WORKFLOW_START, handler)
        bus.publish(Event(type=EventType.WORKFLOW_START))
        assert len(received) == 0

    def test_published_events(self) -> None:
        bus = StubEventBus()
        bus.publish(Event(type=EventType.WORKFLOW_START))
        bus.publish(Event(type=EventType.WORKFLOW_FINISHED))
        assert len(bus.published_events) == 2
        assert bus.published_events[0].type == EventType.WORKFLOW_START


class TestPipelineEvents:
    def test_on_workflow_start(self) -> None:
        event = PipelineEvents.on_workflow_start("debug", "cmd_001")
        assert event.type == EventType.WORKFLOW_START
        assert event.data["workflow_name"] == "debug"

    def test_on_command_parsed(self) -> None:
        event = PipelineEvents.on_command_parsed("DEBUG", "淘宝")
        assert event.type == EventType.COMMAND_PARSED
        assert event.data["site_name"] == "淘宝"

    def test_on_page_understood(self) -> None:
        event = PipelineEvents.on_page_understood(
            "https://taobao.com", "search_result_list", 5
        )
        assert event.type == EventType.PAGE_UNDERSTOOD
        assert event.data["field_count"] == 5

    def test_on_workflow_finished(self) -> None:
        event = PipelineEvents.on_workflow_finished("debug", True, 10)
        assert event.type == EventType.WORKFLOW_FINISHED
        assert event.data["total_count"] == 10

    def test_on_error(self) -> None:
        event = PipelineEvents.on_error("parse", "failed")
        assert event.type == EventType.ERROR


# ══════════════════════════════════════════════════════════════════════════
# Logger 测试
# ══════════════════════════════════════════════════════════════════════════

class TestStubLogger:
    def test_log(self) -> None:
        logger = StubLogger()
        logger.info("test message")
        assert logger.entry_count == 1
        assert logger.entries[0]["level"] == "info"
        assert logger.entries[0]["message"] == "test message"

    def test_log_levels(self) -> None:
        logger = StubLogger()
        logger.debug("debug")
        logger.info("info")
        logger.warning("warning")
        logger.error("error")
        assert logger.entry_count == 4
        levels = [e["level"] for e in logger.entries]
        assert levels == ["debug", "info", "warning", "error"]

    def test_log_with_context(self) -> None:
        logger = StubLogger()
        logger.info("test", source="pipeline", count=42)
        assert logger.entries[0]["context"]["count"] == 42

    def test_silent(self) -> None:
        logger = StubLogger(silent=True)
        logger.info("should not print")
        assert logger.entry_count == 1


# ══════════════════════════════════════════════════════════════════════════
# Pipeline 测试
# ══════════════════════════════════════════════════════════════════════════

class TestPipelineCreation:
    def test_default_pipeline(self) -> None:
        pipeline = create_default_pipeline()
        assert pipeline.dispatcher is not None
        assert pipeline.understanding is not None
        assert pipeline.event_bus is not None
        assert pipeline.logger is not None

    def test_pipeline_with_overrides(self) -> None:
        bus = StubEventBus()
        logger = StubLogger()
        pipeline = Pipeline(event_bus=bus, logger=logger)
        assert pipeline.event_bus is bus
        assert pipeline.logger is logger

    def test_properties(self) -> None:
        pipeline = Pipeline()
        assert pipeline.dispatcher is not None
        assert pipeline.understanding is not None


class TestPipelineRun:
    def test_run_debug(self) -> None:
        """执行 '预览' 指令"""
        pipeline = create_default_pipeline()
        result = asyncio.run(pipeline.run("预览 测试站点"))
        assert result is not None
        assert isinstance(result, PipelineResult)

    def test_run_create_site(self) -> None:
        """执行 '新网站' 指令"""
        pipeline = create_default_pipeline()
        result = asyncio.run(pipeline.run(
            "新网站 测试 https://test.com 字段：标题、价格 输出：Excel"
        ))
        assert result is not None
        assert result.command is not None
        assert result.duration_ms >= 0

    def test_run_all_dsl_types(self) -> None:
        """所有 7 种 DSL 指令都能通过 Pipeline 执行"""
        pipeline = create_default_pipeline()
        commands = [
            "新网站 测试 https://test.com 字段：标题",
            "预览 测试",
            "全量 测试",
            "测试 换关键词：new",
            "重新分析 测试",
            "重新生成 测试",
            "测试 导出 JSON",
        ]
        for cmd_text in commands:
            result = asyncio.run(pipeline.run(cmd_text))
            assert result is not None, f"失败: {cmd_text}"

    def test_run_invalid_dsl(self) -> None:
        """无效 DSL 应返回错误"""
        pipeline = create_default_pipeline()
        result = asyncio.run(pipeline.run(""))
        assert result.is_failure
        assert result.error_source == "parse"

    def test_run_unknown_command(self) -> None:
        """无法识别的 DSL 应返回错误"""
        pipeline = create_default_pipeline()
        result = asyncio.run(pipeline.run("帮我查天气"))
        assert result.is_failure

    def test_run_invalid_command(self) -> None:
        """缺少必填参数的 DSL 应返回校验错误"""
        pipeline = create_default_pipeline()
        result = asyncio.run(pipeline.run("新网站"))  # 缺少 URL 和字段
        assert result.is_failure


class TestPipelineEventsDuringRun:
    def test_run_publishes_events(self) -> None:
        """Pipeline 执行时应发布事件"""
        bus = StubEventBus()
        pipeline = Pipeline(event_bus=bus)
        result = asyncio.run(pipeline.run("预览 测试"))
        assert result.events_published >= 1
        # 至少应该发布了 COMMAND_PARSED 事件
        published_types = [e.type for e in bus.published_events]
        assert EventType.COMMAND_PARSED in published_types

    def test_error_publishes_event(self) -> None:
        """错误时应发布 ERROR 事件"""
        bus = StubEventBus()
        pipeline = Pipeline(event_bus=bus)
        result = asyncio.run(pipeline.run(""))
        assert result.is_failure
        # 错误事件
        published_types = [e.type for e in bus.published_events]
        assert EventType.ERROR in published_types


class TestPipelineLogger:
    def test_run_logs_messages(self) -> None:
        """Pipeline 执行时应记录日志"""
        logger = StubLogger()
        pipeline = Pipeline(logger=logger)
        result = asyncio.run(pipeline.run("预览 测试"))
        assert logger.entry_count > 0
        assert any("DSL" in e["message"] for e in logger.entries)


class TestPipelineResult:
    def test_default_result(self) -> None:
        result = PipelineResult()
        assert result.is_success
        assert result.is_failure is False
        assert result.error is None

    def test_error_result(self) -> None:
        result = PipelineResult(success=False, error="failed", error_source="parse")
        assert result.is_failure
        assert result.is_success is False
        assert result.error_source == "parse"
