"""
Tests for fullrun/ — Full Run Engine
"""

import asyncio
import pytest

from fullrun.models import (
    FullRunRequest,
    FullRunResult,
    FullRunProgress,
    FullRunStatistics,
    FullRunStage,
    FullRunStatus,
)
from fullrun.engine import FullRunEngine, create_default_fullrun_engine
from fullrun.scheduler import FullRunScheduler, ScheduleMode
from fullrun.context import FullRunContext
from fullrun.validator import FullRunValidator


class TestFullRunStage:
    def test_all_stages(self) -> None:
        expected = ["init", "fetching", "processing", "exporting", "finalizing", "completed"]
        assert [s.value for s in FullRunStage] == expected


class TestFullRunStatus:
    def test_all_statuses(self) -> None:
        expected = {"pending", "running", "paused", "completed", "failed", "cancelled"}
        assert {s.value for s in FullRunStatus} == expected


class TestFullRunProgress:
    def test_default(self) -> None:
        p = FullRunProgress()
        assert p.percentage == 0.0
        assert p.is_completed is False

    def test_progress_calculation(self) -> None:
        p = FullRunProgress(total_tasks=10, finished=5)
        assert p.percentage == 50.0

    def test_completed(self) -> None:
        p = FullRunProgress(total_tasks=5, finished=3, failed=2)
        assert p.is_completed is True


class TestFullRunStatistics:
    def test_default(self) -> None:
        s = FullRunStatistics()
        assert s.total_items == 0


class TestFullRunRequest:
    def test_default(self) -> None:
        r = FullRunRequest()
        assert r.is_valid is False

    def test_valid(self) -> None:
        r = FullRunRequest(site_name="淘宝", max_pages=5)
        assert r.is_valid is True
        assert r.max_pages == 5

    def test_with_keyword(self) -> None:
        r = FullRunRequest(site_name="抖音搜索", keyword="手机")
        assert r.keyword == "手机"


class TestFullRunResult:
    def test_ok(self) -> None:
        r = FullRunResult.ok(FullRunStatistics(total_items=100))
        assert r.is_success is True
        assert bool(r) is True
        assert r.statistics.total_items == 100

    def test_failed(self) -> None:
        r = FullRunResult.failed("timeout")
        assert r.is_success is False


class TestFullRunContext:
    def test_from_request(self) -> None:
        req = FullRunRequest(site_name="淘宝", keyword="手机", max_pages=5)
        ctx = FullRunContext.from_request(req)
        assert ctx.site_name == "淘宝"
        assert ctx.keyword == "手机"


class TestFullRunValidator:
    def test_valid(self) -> None:
        v = FullRunValidator()
        r = FullRunRequest(site_name="淘宝", max_pages=5)
        report = v.validate(r)
        assert report.is_valid is True

    def test_empty_site_name(self) -> None:
        v = FullRunValidator()
        r = FullRunRequest(max_pages=5)
        report = v.validate(r)
        assert report.is_valid is False

    def test_invalid_max_pages(self) -> None:
        v = FullRunValidator()
        r = FullRunRequest(site_name="test", max_pages=0)
        report = v.validate(r)
        assert report.is_valid is False

    def test_negative_max_items(self) -> None:
        v = FullRunValidator()
        r = FullRunRequest(site_name="test", max_items=-1)
        report = v.validate(r)
        assert report.is_valid is False

    def test_no_keyword_warning(self) -> None:
        v = FullRunValidator()
        r = FullRunRequest(site_name="test")
        report = v.validate(r)
        assert len(report.warnings) >= 1


class TestFullRunScheduler:
    def test_default_scheduler(self) -> None:
        s = FullRunScheduler()
        assert s.mode == "sequential"

    def test_sequential_run(self) -> None:
        s = FullRunScheduler()
        req = FullRunRequest(site_name="test", max_pages=3)
        ctx = FullRunContext.from_request(req)
        result = asyncio.run(s.run(req, ctx))
        assert result.is_success
        assert result.statistics.total_items > 0

    def test_parallel_mode(self) -> None:
        s = FullRunScheduler(mode=ScheduleMode.PARALLEL)
        assert s.mode == "parallel"


class TestFullRunEngine:
    def test_create_default(self) -> None:
        e = create_default_fullrun_engine()
        assert e.scheduler is not None
        assert e.validator is not None

    def test_run(self) -> None:
        e = FullRunEngine()
        req = FullRunRequest(site_name="淘宝", max_pages=5)
        result = asyncio.run(e.run(req))
        assert result.is_success
        assert result.statistics.total_items > 0

    def test_run_invalid_request(self) -> None:
        e = FullRunEngine()
        req = FullRunRequest()
        result = asyncio.run(e.run(req))
        assert result.is_success is False

    def test_run_simple(self) -> None:
        e = FullRunEngine()
        result = asyncio.run(e.run_simple("抖音搜索", keyword="手机", max_pages=3))
        assert result.is_success
        assert result.statistics.total_pages == 3
