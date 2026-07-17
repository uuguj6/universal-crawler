"""AI Models — Provider 数据模型"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Optional


class AIProviderCapability(str, Enum):
    VISION = "vision"
    TEXT = "text"
    FUNCTION_CALLING = "function_calling"
    JSON_OUTPUT = "json_output"
    LONG_CONTEXT = "long_context"
    STREAMING = "streaming"

    @classmethod
    def has_value(cls, v: str) -> bool:
        return v in cls._value2member_map_


@dataclass
class CapabilitySet:
    capabilities: set[AIProviderCapability] = field(default_factory=set)

    def has(self, cap: AIProviderCapability) -> bool:
        return cap in self.capabilities

    def add(self, cap: AIProviderCapability) -> None:
        self.capabilities.add(cap)

    @property
    def names(self) -> list[str]:
        return sorted([c.value for c in self.capabilities])

    @property
    def count(self) -> int:
        return len(self.capabilities)


class ProviderStatus(str, Enum):
    READY = "ready"
    BUSY = "busy"
    ERROR = "error"
    UNAVAILABLE = "unavailable"


@dataclass
class ProviderUsage:
    prompt_tokens: int = 0
    completion_tokens: int = 0
    total_tokens: int = 0
    cost_usd: float = 0.0
    duration_ms: float = 0.0


@dataclass
class ProviderRequest:
    system_prompt: str = ""
    user_prompt: str = ""
    context: str = ""
    history: list[dict[str, str]] = field(default_factory=list)
    max_tokens: int = 4096
    temperature: float = 0.7
    capabilities: list[str] = field(default_factory=list)
    metadata: dict[str, Any] = field(default_factory=dict)

    @property
    def is_valid(self) -> bool:
        return bool(self.user_prompt)


@dataclass
class ProviderResponse:
    content: str = ""
    structured_output: dict[str, Any] = field(default_factory=dict)
    confidence: float = 0.0
    usage: ProviderUsage = field(default_factory=ProviderUsage)
    success: bool = False
    error: str = ""
    metadata: dict[str, Any] = field(default_factory=dict)

    @classmethod
    def ok(cls, content: str) -> ProviderResponse:
        return cls(content=content, success=True)

    @classmethod
    def failed(cls, error: str) -> ProviderResponse:
        return cls(success=False, error=error)

    def __bool__(self) -> bool:
        return self.success
