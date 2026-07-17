"""
Pipeline Events — 统一事件系统（接口定义）

当前仅定义事件类型和接口。
事件系统将在后续 Milestone 中实现。

职责（未来）:
    - ON_WORKFLOW_START:      Workflow 开始执行
    - ON_COMMAND_PARSED:      DSL 解析完成
    - ON_PAGE_UNDERSTOOD:     页面理解完成
    - ON_WORKFLOW_FINISHED:   Workflow 执行完成
    - ON_ERROR:               发生异常
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Callable, Optional


class EventType(str, Enum):
    """事件类型枚举

    定义 Pipeline 中所有可能触发的事件。
    """
    WORKFLOW_START = "workflow.start"
    """Workflow 开始执行"""
    COMMAND_PARSED = "command.parsed"
    """DSL 解析完成"""
    COMMAND_VALIDATED = "command.validated"
    """Command 校验完成"""
    DISPATCH_START = "dispatch.start"
    """开始派发"""
    DISPATCH_COMPLETED = "dispatch.completed"
    """派发完成"""
    PAGE_UNDERSTOOD = "page.understood"
    """页面理解完成"""
    WORKFLOW_FINISHED = "workflow.finished"
    """Workflow 执行完成"""
    PIPELINE_COMPLETED = "pipeline.completed"
    """Pipeline 执行完成"""
    ERROR = "error"
    """发生异常"""
    UNDERSTANDING_START = "understanding.start"
    """页面理解开始"""


@dataclass
class Event:
    """统一事件对象

    所有通过 EventBus 传递的事件使用此格式。
    """
    type: EventType
    """事件类型"""
    timestamp: datetime = field(default_factory=datetime.now)
    """事件发生时间"""
    data: dict[str, Any] = field(default_factory=dict)
    """事件数据"""
    source: str = ""
    """事件来源"""


class EventBus:
    """事件总线接口

    负责事件的发布与订阅。
    当前为接口定义，不实现。
    """

    def publish(self, event: Event) -> None:
        """发布事件

        Args:
            event: 要发布的事件
        """
        raise NotImplementedError

    def subscribe(
        self,
        event_type: EventType,
        handler: Callable[[Event], None],
    ) -> None:
        """订阅事件

        Args:
            event_type: 要订阅的事件类型
            handler: 事件处理函数
        """
        raise NotImplementedError

    def unsubscribe(
        self,
        event_type: EventType,
        handler: Callable[[Event], None],
    ) -> None:
        """取消订阅"""
        raise NotImplementedError


class StubEventBus(EventBus):
    """Stub 事件总线

    记录事件但不处理。用于接口测试和预留。
    """

    def __init__(self) -> None:
        self._events: list[Event] = []
        self._handlers: dict[EventType, list[Callable]] = {}

    def publish(self, event: Event) -> None:
        self._events.append(event)
        handlers = self._handlers.get(event.type, [])
        for handler in handlers:
            handler(event)

    def subscribe(
        self,
        event_type: EventType,
        handler: Callable[[Event], None],
    ) -> None:
        if event_type not in self._handlers:
            self._handlers[event_type] = []
        self._handlers[event_type].append(handler)

    def unsubscribe(
        self,
        event_type: EventType,
        handler: Callable[[Event], None],
    ) -> None:
        handlers = self._handlers.get(event_type, [])
        if handler in handlers:
            handlers.remove(handler)

    @property
    def published_events(self) -> list[Event]:
        return list(self._events)

    @property
    def event_count(self) -> int:
        return len(self._events)


class PipelineEvents:
    """Pipeline 事件工具

    封装常用事件的创建方法。

    Usage:
        events = PipelineEvents()
        event_bus.publish(events.on_workflow_start(workflow_name="debug"))
    """

    @staticmethod
    def on_workflow_start(
        workflow_name: str,
        command_id: str = "",
    ) -> Event:
        return Event(
            type=EventType.WORKFLOW_START,
            data={"workflow_name": workflow_name, "command_id": command_id},
        )

    @staticmethod
    def on_command_parsed(
        command_type: str,
        site_name: str = "",
    ) -> Event:
        return Event(
            type=EventType.COMMAND_PARSED,
            data={"command_type": command_type, "site_name": site_name},
        )

    @staticmethod
    def on_page_understood(
        url: str,
        page_type: str = "",
        field_count: int = 0,
    ) -> Event:
        return Event(
            type=EventType.PAGE_UNDERSTOOD,
            data={
                "url": url,
                "page_type": page_type,
                "field_count": field_count,
            },
        )

    @staticmethod
    def on_workflow_finished(
        workflow_name: str,
        success: bool = False,
        total_count: int = 0,
    ) -> Event:
        return Event(
            type=EventType.WORKFLOW_FINISHED,
            data={
                "workflow_name": workflow_name,
                "success": success,
                "total_count": total_count,
            },
        )

    @staticmethod
    def on_error(
        source: str = "",
        message: str = "",
    ) -> Event:
        return Event(
            type=EventType.ERROR,
            data={"source": source, "message": message},
        )
