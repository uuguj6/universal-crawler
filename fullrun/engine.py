"""
FullRunEngine — 全量采集执行引擎
"""

from __future__ import annotations

from datetime import datetime
from typing import Optional

from fullrun.models import (
    FullRunRequest,
    FullRunResult,
    FullRunStatistics,
    FullRunStatus,
    FullRunMetadata,
)
from fullrun.context import FullRunContext
from fullrun.scheduler import FullRunScheduler, create_default_scheduler
from fullrun.validator import FullRunValidator


class FullRunEngine:
    """全量采集执行引擎

    Usage:
        engine = FullRunEngine()
        result = await engine.run(FullRunRequest(site_name="淘宝"))
    """

    def __init__(
        self,
        scheduler: Optional[FullRunScheduler] = None,
        validator: Optional[FullRunValidator] = None,
    ) -> None:
        self._scheduler = scheduler or create_default_scheduler()
        self._validator = validator or FullRunValidator()

    @property
    def scheduler(self) -> FullRunScheduler:
        return self._scheduler

    @property
    def validator(self) -> FullRunValidator:
        return self._validator

    async def run(self, request: FullRunRequest) -> FullRunResult:
        start = datetime.now()

        report = self._validator.validate(request)
        if not report:
            return FullRunResult.failed("; ".join(report.errors))

        context = FullRunContext.from_request(request)
        result = await self._scheduler.run(request, context)
        result.duration_ms = (datetime.now() - start).total_seconds() * 1000
        result.metadata = FullRunMetadata(
            site_name=request.site_name,
            keyword=request.keyword,
            started_at=start,
            completed_at=datetime.now(),
            source=request.metadata.source,
        )
        return result

    async def run_simple(
        self,
        site_name: str,
        keyword: str = "",
        max_pages: int = 10,
    ) -> FullRunResult:
        request = FullRunRequest(
            site_name=site_name,
            keyword=keyword,
            max_pages=max_pages,
        )
        return await self.run(request)


def create_default_fullrun_engine() -> FullRunEngine:
    return FullRunEngine()
