"""MCP Tool Models — 工具数据模型"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Optional


class ToolCapability(str, Enum):
    WORKFLOW = "workflow"
    PREVIEW = "preview"
    FULL_RUN = "full_run"
    EXPORT = "export"
    PLUGIN = "plugin"
    RESOURCE = "resource"
    PROJECT = "project"
    SESSION = "session"

    @classmethod
    def has_value(cls, v: str) -> bool:
        return v in cls._value2member_map_


@dataclass
class ToolMetadata:
    name: str = ""
    description: str = ""
    version: str = "1.0.0"
    capability: ToolCapability = ToolCapability.WORKFLOW
    input_schema: dict[str, Any] = field(default_factory=dict)
    output_schema: dict[str, Any] = field(default_factory=dict)
    tags: list[str] = field(default_factory=list)
    extra: dict[str, Any] = field(default_factory=dict)

    @property
    def is_valid(self) -> bool:
        return bool(self.name)


@dataclass
class ToolRequest:
    tool_name: str = ""
    arguments: dict[str, Any] = field(default_factory=dict)
    metadata: dict[str, Any] = field(default_factory=dict)

    @property
    def is_valid(self) -> bool:
        return bool(self.tool_name)


@dataclass
class ToolResponse:
    success: bool = False
    result: Any = None
    error: str = ""
    duration_ms: float = 0.0

    def __bool__(self) -> bool:
        return self.success


@dataclass
class ToolResult:
    success: bool = False
    tool_name: str = ""
    data: Any = None
    error: str = ""
    duration_ms: float = 0.0

    @classmethod
    def ok(cls, tool_name: str = "", data: Any = None) -> ToolResult:
        return cls(success=True, tool_name=tool_name, data=data)

    @classmethod
    def failed(cls, error: str, tool_name: str = "") -> ToolResult:
        return cls(success=False, tool_name=tool_name, error=error)

    def __bool__(self) -> bool:
        return self.success
