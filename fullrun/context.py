"""
FullRunContext — 全量采集执行上下文
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Optional

from fullrun.models import FullRunRequest, FullRunProgress, FullRunStage, FullRunMetadata


@dataclass
class FullRunContext:
    """全量采集上下文（Stub）"""
    site_name: str = ""
    keyword: str = ""
    max_pages: int = 10
    max_items: int = 0
    progress: FullRunProgress = field(default_factory=FullRunProgress)
    config: dict[str, Any] = field(default_factory=dict)
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)

    @classmethod
    def from_request(cls, request: FullRunRequest) -> FullRunContext:
        return cls(
            site_name=request.site_name,
            keyword=request.keyword,
            max_pages=request.max_pages,
            max_items=request.max_items,
            config=request.config,
        )
