"""
FullRunScheduler — 全量采集调度器
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Optional

from fullrun.models import (
    FullRunRequest,
    FullRunResult,
    FullRunProgress,
    FullRunStage,
    FullRunStatistics,
    FullRunStatus,
)
from fullrun.context import FullRunContext


class ScheduleMode(str, Enum):
    SEQUENTIAL = "sequential"
    PARALLEL = "parallel"


@dataclass
class SchedulerConfig:
    batch_size: int = 1
    delay_between_batches: float = 0.0
    max_retries: int = 3


class FullRunScheduler:
    """全量采集调度器（Stub）"""

    def __init__(self, mode: ScheduleMode = ScheduleMode.SEQUENTIAL):
        self._mode = mode
        self._config = SchedulerConfig()

    @property
    def mode(self) -> str:
        return self._mode.value

    async def run(
        self,
        request: FullRunRequest,
        context: FullRunContext,
    ) -> FullRunResult:
        start = datetime.now()
        progress = FullRunProgress(
            stage=FullRunStage.FETCHING,
            total_pages=request.max_pages,
            total_tasks=request.max_pages,
            stage_started_at=start,
        )

        progress.stage = FullRunStage.PROCESSING
        progress.finished = request.max_pages
        progress.current_page = request.max_pages

        progress.stage = FullRunStage.EXPORTING
        progress.items_collected = 100

        progress.stage = FullRunStage.COMPLETED
        duration = (datetime.now() - start).total_seconds() * 1000

        return FullRunResult(
            status=FullRunStatus.COMPLETED,
            statistics=FullRunStatistics(
                total_items=100,
                total_pages=request.max_pages,
                duration_ms=duration,
            ),
            progress=progress,
            duration_ms=duration,
        )


def create_default_scheduler() -> FullRunScheduler:
    return FullRunScheduler()
