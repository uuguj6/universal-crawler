"""
pipeline — 统一执行管线

连接 Command → Context → Dispatcher → Understanding → WorkflowResult 的完整数据流。

所有模块通过 Pipeline 进行通信。
Pipeline 不新增业务能力，只负责连接已有模块。
"""

from pipeline.pipeline import (
    Pipeline,
    PipelineResult,
    create_default_pipeline,
)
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
from pipeline.logging import (
    Logger,
    StubLogger,
)

__all__ = [
    "Pipeline",
    "PipelineResult",
    "create_default_pipeline",
    "PipelineError",
    "ParseError",
    "ValidationError",
    "DispatchError",
    "ExecutionError",
    "UnderstandingError",
    "EventType",
    "Event",
    "EventBus",
    "StubEventBus",
    "PipelineEvents",
    "Logger",
    "StubLogger",
]
