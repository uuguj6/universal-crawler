"""MCP Resource Models — 资源数据模型"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Optional


class ResourceCapability(str, Enum):
    PROJECT = "project"
    SITE_CONFIG = "site_config"
    SESSION = "session"
    WORKFLOW = "workflow"
    PLUGIN = "plugin"
    PREVIEW = "preview"
    EXPORT = "export"
    TASK = "task"

    @classmethod
    def has_value(cls, v: str) -> bool:
        return v in cls._value2member_map_


@dataclass
class ResourceMetadata:
    name: str = ""
    description: str = ""
    version: str = "1.0.0"
    uri_pattern: str = ""
    mime_type: str = "application/json"
    capability: ResourceCapability = ResourceCapability.PROJECT
    tags: list[str] = field(default_factory=list)
    extra: dict[str, Any] = field(default_factory=dict)

    @property
    def is_valid(self) -> bool:
        return bool(self.name) and bool(self.uri_pattern)


@dataclass
class ResourceRequest:
    uri: str = ""
    params: dict[str, str] = field(default_factory=dict)
    metadata: dict[str, Any] = field(default_factory=dict)

    @property
    def is_valid(self) -> bool:
        return bool(self.uri)


@dataclass
class ResourceResponse:
    success: bool = False
    data: Any = None
    mime_type: str = "application/json"
    error: str = ""
    duration_ms: float = 0.0

    def __bool__(self) -> bool:
        return self.success


@dataclass
class ResourceResult:
    success: bool = False
    resource_name: str = ""
    data: Any = None
    error: str = ""
    duration_ms: float = 0.0

    @classmethod
    def ok(cls, resource_name: str = "", data: Any = None) -> ResourceResult:
        return cls(success=True, resource_name=resource_name, data=data)

    @classmethod
    def failed(cls, error: str, resource_name: str = "") -> ResourceResult:
        return cls(success=False, resource_name=resource_name, error=error)

    def __bool__(self) -> bool:
        return self.success
