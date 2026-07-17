"""SessionResult — 会话操作结果"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class SessionResult:
    success: bool = True
    error: str = ""
    data: dict[str, Any] = field(default_factory=dict)

    @classmethod
    def ok(cls, data: dict | None = None) -> SessionResult:
        return cls(data=data or {})

    @classmethod
    def failed(cls, error: str) -> SessionResult:
        return cls(success=False, error=error)

    def __bool__(self) -> bool:
        return self.success
