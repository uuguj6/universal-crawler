"""
Pipeline Logging — 统一日志接口（预留）

当前仅定义接口。
日志系统将在后续 Milestone 中实现。

职责（未来）:
    - 记录 Pipeline 的完整执行轨迹
    - 记录每个阶段的耗时
    - 记录异常和错误
"""

from __future__ import annotations

from enum import Enum
from typing import Any, Optional


class LogLevel(str, Enum):
    """日志级别"""
    DEBUG = "debug"
    INFO = "info"
    WARNING = "warning"
    ERROR = "error"


class Logger:
    """日志接口

    所有 Pipeline 日志操作通过此接口。
    当前为接口定义，不实现。
    """

    def log(self, level: LogLevel, message: str, **context: Any) -> None:
        """记录日志

        Args:
            level: 日志级别
            message: 日志消息
            context: 上下文信息
        """
        raise NotImplementedError

    def debug(self, message: str, **context: Any) -> None:
        self.log(LogLevel.DEBUG, message, **context)

    def info(self, message: str, **context: Any) -> None:
        self.log(LogLevel.INFO, message, **context)

    def warning(self, message: str, **context: Any) -> None:
        self.log(LogLevel.WARNING, message, **context)

    def error(self, message: str, **context: Any) -> None:
        self.log(LogLevel.ERROR, message, **context)


class StubLogger(Logger):
    """Stub 日志实现

    输出到标准输出。用于测试和预留。
    """

    def __init__(self, silent: bool = True) -> None:
        self._silent = silent
        self._entries: list[dict[str, Any]] = []

    def log(self, level: LogLevel, message: str, **context: Any) -> None:
        entry = {"level": level.value, "message": message, "context": context}
        self._entries.append(entry)

    @property
    def entries(self) -> list[dict[str, Any]]:
        return list(self._entries)

    @property
    def entry_count(self) -> int:
        return len(self._entries)
