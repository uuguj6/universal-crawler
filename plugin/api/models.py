"""API Models — API Plugin 数据模型"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Optional


class APIProtocol(str, Enum):
    REST = "rest"
    GRAPHQL = "graphql"
    WEBSOCKET = "websocket"
    GRPC = "grpc"


class APICapability(str, Enum):
    REST = "rest"
    GRAPHQL = "graphql"
    WEBSOCKET = "websocket"
    OAUTH2 = "oauth2"
    API_KEY = "api_key"
    PAGINATION = "pagination"
    RATE_LIMIT = "rate_limit"
    BATCH_REQUEST = "batch_request"
    RETRY = "retry"
    CACHING = "caching"

    @classmethod
    def has_value(cls, v: str) -> bool:
        return v in cls._value2member_map_


@dataclass
class APICapabilitySet:
    capabilities: set[APICapability] = field(default_factory=set)

    def has(self, cap: APICapability) -> bool:
        return cap in self.capabilities

    def add(self, cap: APICapability) -> None:
        self.capabilities.add(cap)

    @property
    def names(self) -> list[str]:
        return sorted([c.value for c in self.capabilities])

    @property
    def count(self) -> int:
        return len(self.capabilities)


@dataclass
class APIAuth:
    type: str = ""
    api_key: str = ""
    token: str = ""
    username: str = ""
    password: str = ""
    oauth2_client_id: str = ""
    oauth2_client_secret: str = ""
    oauth2_token_url: str = ""
    extra: dict[str, Any] = field(default_factory=dict)


@dataclass
class APIRequest:
    method: str = "GET"
    url: str = ""
    headers: dict[str, str] = field(default_factory=dict)
    params: dict[str, str] = field(default_factory=dict)
    body: Optional[Any] = None
    auth: Optional[APIAuth] = None
    timeout: int = 30
    retry_count: int = 0
    metadata: dict[str, Any] = field(default_factory=dict)

    @property
    def is_valid(self) -> bool:
        return bool(self.url)


@dataclass
class APIResponse:
    status_code: int = 0
    headers: dict[str, str] = field(default_factory=dict)
    body: Optional[Any] = None
    error: str = ""
    duration_ms: float = 0.0

    @property
    def is_success(self) -> bool:
        return 200 <= self.status_code < 300 and not self.error

    @property
    def is_error(self) -> bool:
        return self.status_code >= 400 or bool(self.error)


@dataclass
class APIResult:
    success: bool = False
    data: Any = None
    status_code: int = 0
    error: str = ""
    request: Optional[APIRequest] = None
    response: Optional[APIResponse] = None
    duration_ms: float = 0.0
    records_count: int = 0

    @classmethod
    def ok(cls, data: Any = None, records: int = 0) -> APIResult:
        return cls(success=True, data=data, records_count=records)

    @classmethod
    def failed(cls, error: str, status_code: int = 0) -> APIResult:
        return cls(success=False, error=error, status_code=status_code)

    def __bool__(self) -> bool:
        return self.success
