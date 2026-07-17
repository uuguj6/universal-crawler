"""MCPServer — MCP Server 核心"""

from __future__ import annotations

from datetime import datetime
from typing import Any, Optional, Callable, Awaitable

from mcp.models import (
    MCPRequest, MCPResponse,
    MCPSession, MCPContext,
    MCPToolDef, MCPResourceDef, MCPPromptDef,
    MCPServerStatus, MCPServerMetadata,
)
from mcp.registry import MCPRegistry, create_default_registry
from mcp.validator import MCPValidator


ToolHandler = Callable[[MCPContext], Awaitable[MCPResponse]]


class MCPServer:
    def __init__(
        self,
        registry: Optional[MCPRegistry] = None,
        validator: Optional[MCPValidator] = None,
        metadata: Optional[MCPServerMetadata] = None,
    ) -> None:
        self._registry = registry or create_default_registry()
        self._validator = validator or MCPValidator()
        self._metadata = metadata or MCPServerMetadata()
        self._handlers: dict[str, ToolHandler] = {}
        self._status = MCPServerStatus.INITIALIZING

    @property
    def registry(self) -> MCPRegistry:
        return self._registry

    @property
    def validator(self) -> MCPValidator:
        return self._validator

    @property
    def metadata(self) -> MCPServerMetadata:
        return self._metadata

    @property
    def status(self) -> MCPServerStatus:
        return self._status

    async def initialize(self) -> None:
        self._status = MCPServerStatus.READY

    async def handle_request(self, request: MCPRequest) -> MCPResponse:
        start = datetime.now()

        report = self._validator.validate_request(request)
        if not report:
            return MCPResponse.failed("; ".join(report.errors))

        handler = self._handlers.get(request.tool)
        if handler is None:
            return MCPResponse.failed(f"未知 tool: {request.tool}")

        ctx = MCPContext(
            request_id=request.request_id,
            tool_name=request.tool,
            arguments=request.arguments,
        )

        try:
            response = await handler(ctx)
            response.request_id = request.request_id
            response.duration_ms = (datetime.now() - start).total_seconds() * 1000
            return response
        except Exception as e:
            return MCPResponse.failed(f"处理失败: {e}")

    def register_tool_handler(self, tool_name: str, handler: ToolHandler) -> None:
        self._handlers[tool_name] = handler

    def register_tool(
        self, name: str, handler: ToolHandler,
        description: str = "", input_schema: dict | None = None,
    ) -> None:
        tool_def = MCPToolDef(name=name, description=description,
                               input_schema=input_schema or {})
        self._registry.register_tool(tool_def)
        self.register_tool_handler(name, handler)

    def list_tools(self) -> list[MCPToolDef]:
        return self._registry.tools

    async def shutdown(self) -> None:
        self._status = MCPServerStatus.SHUTDOWN
        self._handlers.clear()
        self._registry.clear()


def create_default_server() -> MCPServer:
    return MCPServer()
