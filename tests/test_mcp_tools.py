"""Tests for mcp/tools/ — MCP Tool Framework"""

import asyncio
import pytest

from mcp.tools.models import (
    ToolCapability, ToolMetadata,
    ToolRequest, ToolResponse, ToolResult,
)
from mcp.tools.base import BaseTool
from mcp.tools.registry import ToolRegistry, create_default_registry
from mcp.tools.manager import ToolManager
from mcp.tools.validator import ToolValidator


class TestToolCapability:
    def test_all(self) -> None:
        expected = {"workflow", "preview", "full_run", "export",
                     "plugin", "resource", "project", "session"}
        assert {c.value for c in ToolCapability} == expected
        assert ToolCapability.has_value("workflow") is True


class TestToolMetadata:
    def test_default(self) -> None:
        m = ToolMetadata()
        assert m.is_valid is False

    def test_valid(self) -> None:
        m = ToolMetadata(name="crawl", capability=ToolCapability.WORKFLOW)
        assert m.is_valid is True


class TestToolRequest:
    def test_default(self) -> None:
        r = ToolRequest()
        assert r.is_valid is False

    def test_valid(self) -> None:
        r = ToolRequest(tool_name="crawl")
        assert r.is_valid is True


class TestToolResult:
    def test_ok(self) -> None:
        r = ToolResult.ok(tool_name="crawl", data={"pages": 5})
        assert r.success is True
        assert bool(r) is True

    def test_failed(self) -> None:
        r = ToolResult.failed("error", tool_name="crawl")
        assert r.success is False


class TestBaseTool:
    def test_concrete_tool(self) -> None:
        class CrawlTool(BaseTool):
            metadata = ToolMetadata(name="crawl", description="爬取网页",
                                     capability=ToolCapability.WORKFLOW)
            async def execute(self, request):
                return ToolResult.ok(tool_name=self.name, data={"url": request.arguments.get("url")})

        t = CrawlTool()
        assert t.name == "crawl"
        assert t.capability == ToolCapability.WORKFLOW

        req = ToolRequest(tool_name="crawl", arguments={"url": "https://test.com"})
        assert asyncio.run(t.validate(req)) is True
        result = asyncio.run(t.execute(req))
        assert result.data["url"] == "https://test.com"


class TestToolRegistry:
    def test_register(self) -> None:
        class T(BaseTool):
            metadata = ToolMetadata(name="test_tool")
            async def execute(self, request):
                return ToolResult.ok()

        r = ToolRegistry()
        r.register(T)
        assert r.count == 1
        assert r.has("test_tool") is True

    def test_register_duplicate(self) -> None:
        class T(BaseTool):
            metadata = ToolMetadata(name="dup")
            async def execute(self, request):
                return ToolResult.ok()
        r = ToolRegistry()
        r.register(T)
        with pytest.raises(ValueError):
            r.register(T)

    def test_list_by_capability(self) -> None:
        class WFT(BaseTool):
            metadata = ToolMetadata(name="wf", capability=ToolCapability.WORKFLOW)
            async def execute(self, request):
                return ToolResult.ok()
        class PT(BaseTool):
            metadata = ToolMetadata(name="pv", capability=ToolCapability.PREVIEW)
            async def execute(self, request):
                return ToolResult.ok()

        r = ToolRegistry()
        r.register(WFT)
        r.register(PT)
        assert len(r.list_by_capability(ToolCapability.WORKFLOW)) == 1


class TestToolManager:
    def test_execute(self) -> None:
        class EchoTool(BaseTool):
            metadata = ToolMetadata(name="echo", capability=ToolCapability.WORKFLOW)
            async def execute(self, request):
                return ToolResult.ok(tool_name=self.name,
                                      data={"echo": request.arguments.get("msg")})

        r = ToolRegistry()
        r.register(EchoTool)
        m = ToolManager(registry=r)
        result = asyncio.run(m.execute("echo", {"msg": "hello"}))
        assert result.success is True
        assert result.data["echo"] == "hello"

    def test_execute_not_found(self) -> None:
        m = ToolManager()
        result = asyncio.run(m.execute("nonexistent"))
        assert result.success is False


class TestToolValidator:
    def test_valid_metadata(self) -> None:
        v = ToolValidator()
        m = ToolMetadata(name="test", capability=ToolCapability.WORKFLOW)
        assert v.validate_metadata(m).is_valid is True

    def test_empty_name(self) -> None:
        v = ToolValidator()
        assert v.validate_metadata(ToolMetadata()).is_valid is False

    def test_valid_request(self) -> None:
        v = ToolValidator()
        assert v.validate_request(ToolRequest(tool_name="test")).is_valid is True
