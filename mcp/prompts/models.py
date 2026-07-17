"""MCP Prompt Models — 提示数据模型"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Optional


class PromptCapability(str, Enum):
    WORKFLOW = "workflow"
    SELECTOR = "selector"
    PAGE_UNDERSTANDING = "page_understanding"
    DECISION = "decision"
    RECOVERY = "recovery"
    EXPORT = "export"
    PLUGIN = "plugin"

    @classmethod
    def has_value(cls, v: str) -> bool:
        return v in cls._value2member_map_


@dataclass
class PromptVariable:
    name: str = ""
    description: str = ""
    required: bool = True
    default: str = ""


@dataclass
class PromptMetadata:
    name: str = ""
    description: str = ""
    version: str = "1.0.0"
    capability: PromptCapability = PromptCapability.WORKFLOW
    variables: list[PromptVariable] = field(default_factory=list)
    input_schema: dict[str, Any] = field(default_factory=dict)
    output_schema: dict[str, Any] = field(default_factory=dict)
    tags: list[str] = field(default_factory=list)
    extra: dict[str, Any] = field(default_factory=dict)

    @property
    def is_valid(self) -> bool:
        return bool(self.name)


@dataclass
class PromptRequest:
    prompt_name: str = ""
    arguments: dict[str, str] = field(default_factory=dict)
    metadata: dict[str, Any] = field(default_factory=dict)

    @property
    def is_valid(self) -> bool:
        return bool(self.prompt_name)


@dataclass
class PromptResponse:
    success: bool = False
    rendered: str = ""
    error: str = ""
    duration_ms: float = 0.0

    def __bool__(self) -> bool:
        return self.success


@dataclass
class PromptResult:
    success: bool = False
    prompt_name: str = ""
    rendered: str = ""
    error: str = ""
    duration_ms: float = 0.0

    @classmethod
    def ok(cls, prompt_name: str = "", rendered: str = "") -> PromptResult:
        return cls(success=True, prompt_name=prompt_name, rendered=rendered)

    @classmethod
    def failed(cls, error: str, prompt_name: str = "") -> PromptResult:
        return cls(success=False, prompt_name=prompt_name, error=error)

    def __bool__(self) -> bool:
        return self.success
