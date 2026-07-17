"""
Tests for workflow/stubs.py — Workflow Stubs
"""

import asyncio

import pytest

from command.models import Command, CommandType, CommandParams
from workflow.base import WorkflowStatus
from workflow.context import ContextManager
from workflow.stubs import (
    CreateSiteWorkflow,
    DebugWorkflow,
    FullRunWorkflow,
    ChangeKeywordWorkflow,
    ReanalyzeWorkflow,
    RebuildWorkflow,
    ExportWorkflow,
    ALL_WORKFLOWS,
)


class TestCreateSiteWorkflow:
    def test_name(self) -> None:
        wf = CreateSiteWorkflow()
        assert wf.name == "create_site"
        assert "建站" in wf.description

    def test_execute_returns_result(self) -> None:
        """Runtime: CreateSiteWorkflow calls MediaCrawler for real data"""
        wf = CreateSiteWorkflow()
        cmd = Command(type=CommandType.CREATE_SITE, params=CommandParams(
            site_name="测试站点", url="https://example.com", fields=["标题"],
        ))
        ctx = ContextManager.create(site_name="测试站点", entry_url="https://example.com")
        result = asyncio.run(wf.execute(cmd, ctx))
        # Runtime: may succeed or fail depending on network
        # Neither case crashes the workflow
        if result.is_success:
            assert result.data.get("site_name") == "测试站点"
            assert result.data.get("entry_url") == "https://example.com"
        else:
            assert result.error is not None


class TestDebugWorkflow:
    def test_name(self) -> None:
        wf = DebugWorkflow()
        assert wf.name == "debug"

    def test_execute_returns_preview(self) -> None:
        """Runtime: DebugWorkflow calls MediaCrawler for preview"""
        wf = DebugWorkflow()
        cmd = Command(type=CommandType.DEBUG, params=CommandParams(site_name="example"))
        ctx = ContextManager.create(site_name="example", entry_url="https://example.com")
        result = asyncio.run(wf.execute(cmd, ctx))
        # Runtime: may succeed or fail depending on network
        if result.is_success:
            assert isinstance(result.preview_data, list)
        else:
            assert result.error is not None


class TestFullRunWorkflow:
    def test_name(self) -> None:
        wf = FullRunWorkflow()
        assert wf.name == "full_run"

    def test_execute_returns_count(self) -> None:
        wf = FullRunWorkflow()
        cmd = Command(type=CommandType.FULL_RUN, params=CommandParams(site_name="test"))
        ctx = ContextManager.create(site_name="test")
        result = asyncio.run(wf.execute(cmd, ctx))
        assert result.is_success
        assert result.data.get("total_count") == 0  # stub, 无数据


class TestChangeKeywordWorkflow:
    def test_name(self) -> None:
        wf = ChangeKeywordWorkflow()
        assert wf.name == "change_keyword"

    def test_execute_with_keyword(self) -> None:
        wf = ChangeKeywordWorkflow()
        cmd = Command(type=CommandType.CHANGE_KEYWORD, params=CommandParams(
            site_name="淘宝", keyword="iPhone 15",
        ))
        ctx = ContextManager.create(site_name="淘宝")
        result = asyncio.run(wf.execute(cmd, ctx))
        assert result.is_success
        assert result.data.get("keyword") == "iPhone 15"

    def test_execute_without_keyword(self) -> None:
        wf = ChangeKeywordWorkflow()
        cmd = Command(type=CommandType.CHANGE_KEYWORD, params=CommandParams(site_name="test"))
        ctx = ContextManager.create(site_name="test")
        result = asyncio.run(wf.execute(cmd, ctx))
        assert result.data.get("keyword") == ""


class TestReanalyzeWorkflow:
    def test_name(self) -> None:
        wf = ReanalyzeWorkflow()
        assert wf.name == "reanalyze"

    def test_execute(self) -> None:
        wf = ReanalyzeWorkflow()
        cmd = Command(type=CommandType.REANALYZE, params=CommandParams(site_name="淘宝"))
        ctx = ContextManager.create(site_name="淘宝")
        result = asyncio.run(wf.execute(cmd, ctx))
        assert result.is_success


class TestRebuildWorkflow:
    def test_name(self) -> None:
        wf = RebuildWorkflow()
        assert wf.name == "rebuild"

    def test_execute(self) -> None:
        wf = RebuildWorkflow()
        cmd = Command(type=CommandType.REBUILD, params=CommandParams(site_name="淘宝"))
        ctx = ContextManager.create(site_name="淘宝")
        result = asyncio.run(wf.execute(cmd, ctx))
        assert result.is_success


class TestExportWorkflow:
    def test_name(self) -> None:
        wf = ExportWorkflow()
        assert wf.name == "export"

    def test_execute_json(self) -> None:
        wf = ExportWorkflow()
        cmd = Command(type=CommandType.EXPORT, params=CommandParams(
            site_name="淘宝", output_format="json",
        ))
        ctx = ContextManager.create(site_name="淘宝")
        result = asyncio.run(wf.execute(cmd, ctx))
        assert result.is_success
        assert result.data.get("format") == "json"


class TestAllWorkflows:
    def test_all_workflows_count(self) -> None:
        assert len(ALL_WORKFLOWS) == 7

    def test_all_workflows_names(self) -> None:
        names = {w.name for w in ALL_WORKFLOWS}
        expected = {
            "create_site", "debug", "full_run", "change_keyword",
            "reanalyze", "rebuild", "export",
        }
        assert names == expected

    def test_all_workflows_have_names(self) -> None:
        for wf in ALL_WORKFLOWS:
            assert wf.name != "", f"某个 Workflow 缺少名称"
            assert wf.description != "", f"{wf.name} 缺少描述"

    def test_all_workflows_can_execute(self) -> None:
        """所有 Workflow 都能执行（不崩溃）"""
        for wf in ALL_WORKFLOWS:
            site_name = "test"
            params = CommandParams(site_name=site_name)
            # CreateSiteWorkflow and DebugWorkflow need URL
            if wf.name in ("create_site", "debug"):
                params.url = "https://example.com"
            cmd = Command(type=CommandType.REBUILD, params=params)
            ctx = ContextManager.create(site_name=site_name, entry_url=params.url or "")
            result = asyncio.run(wf.execute(cmd, ctx))
            assert result is not None
