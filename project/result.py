"""ProjectResult — 项目操作结果"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class ProjectResult:
    success: bool = True
    error: str = ""
    data: dict[str, Any] = field(default_factory=dict)

    @classmethod
    def ok(cls, data: dict | None = None) -> ProjectResult:
        return cls(data=data or {})

    @classmethod
    def failed(cls, error: str) -> ProjectResult:
        return cls(success=False, error=error)

    def __bool__(self) -> bool:
        return self.success
