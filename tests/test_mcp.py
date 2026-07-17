"""Tests for mcp/ — MCP Server Foundation"""

import asyncio
import pytest

from mcp.models import (
    MCPRequest, MCPResponse,
    MCPSession, MCPContext,
    MCPToolDef, MCPResourceDef, MCPPromptDef,
    MCPServerStatus, MCPServerMetadata,
)
from mcp.server import MCPServer, create_default_server
from mcp.registry import MCPRegistry, create_default_registry
from mcp.validator import MCPValidator


class TestMCPServerStatus:
    def test_all(self) -> None:
        expected = {"initializing", "ready", "running", "error", "shutdown"}
        assert {s.value for s in MCPServerStatus} == expected


class TestMCPToolDef:
    def test_default(self) -> None:
        t = MCPToolDef()
        assert t.name == ""


class TestMCPRequest:
    def test_default(self) -> None:
        r = MCPRequest()
        assert r.is_valid is False

    def test_valid(self) -> None:
        r = MCPRequest(tool="crawl")
        assert r.is_valid is True


class TestMCPResponse:
    def test_ok(self) -> None:
        r = MCPResponse.ok({"pages": 5})
        assert r.success is True
        assert bool(r) is True
        assert r.result["pages"] == 5

    def test_failed(self) -> None:
        r = MCPResponse.failed("error")
        assert r.success is False


class TestMCPSession:
    def test_default(self) -> None:
        s = MCPSession()
        assert s.session_id == ""


class TestMCPRegistry:
    def test_register_tool(self) -> None:
        r = MCPRegistry()
        r.register_tool(MCPToolDef(name="crawl", description="Crawl a website"))
        assert r.tool_count == 1
        assert r.has_tool("crawl") is True

    def test_register_resource(self) -> None:
        r = MCPRegistry()
        r.register_resource(MCPResourceDef(uri="site://taobao", name="淘宝"))
        assert len(r.resources) == 1

    def test_register_prompt(self) -> None:
        r = MCPRegistry()
        r.register_prompt(MCPPromptDef(name="analyze", description="Analyze"))
        assert len(r.prompts) == 1

    def test_get_not_found(self) -> None:
        r = MCPRegistry()
        assert r.get_tool("none") is None


class TestMCPValidator:
    def test_valid(self) -> None:
        v = MCPValidator()
        assert v.validate_request(MCPRequest(tool="crawl")).is_valid is True

    def test_missing_tool(self) -> None:
        v = MCPValidator()
        assert v.validate_request(MCPRequest()).is_valid is False


class TestMCPServer:
    def test_create_default(self) -> None:
        s = create_default_server()
        assert s.status == MCPServerStatus.INITIALIZING
        assert s.registry is not None

    def test_initialize(self) -> None:
        s = MCPServer()
        asyncio.run(s.initialize())
        assert s.status == MCPServerStatus.READY

    def test_register_tool_handler(self) -> None:
        s = MCPServer()
        async def handler(ctx):
            return MCPResponse.ok({"done": True})
        s.register_tool_handler("crawl", handler)
        req = MCPRequest(tool="crawl")
        resp = asyncio.run(s.handle_request(req))
        assert resp.success is True

    def test_register_tool_convenience(self) -> None:
        s = MCPServer()
        async def handler(ctx):
            return MCPResponse.ok({"url": ctx.arguments.get("url")})
        s.register_tool("fetch", handler, description="Fetch a URL")
        assert s.registry.has_tool("fetch") is True
        req = MCPRequest(tool="fetch", arguments={"url": "https://test.com"})
        resp = asyncio.run(s.handle_request(req))
        assert resp.result["url"] == "https://test.com"

    def test_unknown_tool(self) -> None:
        s = MCPServer()
        req = MCPRequest(tool="nonexistent")
        resp = asyncio.run(s.handle_request(req))
        assert resp.success is False

    def test_invalid_request(self) -> None:
        s = MCPServer()
        resp = asyncio.run(s.handle_request(MCPRequest()))
        assert resp.success is False

    def test_list_tools(self) -> None:
        s = MCPServer()
        async def h(ctx):
            return MCPResponse.ok()
        s.register_tool("t1", h, "Tool 1")
        s.register_tool("t2", h, "Tool 2")
        assert len(s.list_tools()) == 2

    def test_shutdown(self) -> None:
        s = MCPServer()
        async def h(ctx):
            return MCPResponse.ok()
        s.register_tool("t1", h, "Tool 1")
        asyncio.run(s.shutdown())
        assert s.status == MCPServerStatus.SHUTDOWN
        assert s.registry.tool_count == 0

    def test_handler_exception(self) -> None:
        s = MCPServer()
        async def bad_handler(ctx):
            raise ValueError("oops")
        s.register_tool_handler("bad", bad_handler)
        resp = asyncio.run(s.handle_request(MCPRequest(tool="bad")))
        assert resp.success is False
        assert "oops" in resp.error
