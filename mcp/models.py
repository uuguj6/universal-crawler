"""MCP Models — MCP Server 数据模型"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Optional


class MCPServerStatus(str, Enum):
    INITIALIZING = "initializing"
    READY = "ready"
    RUNNING = "running"
    ERROR = "error"
    SHUTDOWN = "shutdown"


@dataclass
class MCPToolDef:
    name: str = ""
    description: str = ""
    input_schema: dict[str, Any] = field(default_factory=dict)


@dataclass
class MCPResourceDef:
    uri: str = ""
    name: str = ""
    description: str = ""
    mime_type: str = ""


@dataclass
class MCPPromptDef:
    name: str = ""
    description: str = ""
    arguments: list[dict[str, Any]] = field(default_factory=list)


@dataclass
class MCPSession:
    session_id: str = ""
    created_at: Optional[datetime] = None
    last_active_at: Optional[datetime] = None
    client_info: str = ""
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass
class MCPContext:
    session: MCPSession = field(default_factory=MCPSession)
    request_id: str = ""
    tool_name: str = ""
    arguments: dict[str, Any] = field(default_factory=dict)


@dataclass
class MCPServerMetadata:
    name: str = "universal-crawler"
    version: str = "2.0.0"
    description: str = "Universal Crawler MCP Server"
    tools: list[MCPToolDef] = field(default_factory=list)
    resources: list[MCPResourceDef] = field(default_factory=list)
    prompts: list[MCPPromptDef] = field(default_factory=list)


@dataclass
class MCPRequest:
    tool: str = ""
    arguments: dict[str, Any] = field(default_factory=dict)
    request_id: str = ""
    session_id: str = ""
    metadata: dict[str, Any] = field(default_factory=dict)

    @property
    def is_valid(self) -> bool:
        return bool(self.tool)


@dataclass
class MCPResponse:
    success: bool = False
    result: Any = None
    error: str = ""
    request_id: str = ""
    duration_ms: float = 0.0
    metadata: dict[str, Any] = field(default_factory=dict)

    @classmethod
    def ok(cls, result: Any = None) -> MCPResponse:
        return cls(success=True, result=result)

    @classmethod
    def failed(cls, error: str) -> MCPResponse:
        return cls(success=False, error=error)

    def __bool__(self) -> bool:
        return self.success
