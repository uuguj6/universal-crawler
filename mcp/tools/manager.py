"""ToolManager — MCP Tool 管理器（Stub）"""

from __future__ import annotations

from datetime import datetime
from typing import Optional, Type

from mcp.tools.base import BaseTool
from mcp.tools.models import ToolRequest, ToolResult
from mcp.tools.registry import ToolRegistry, create_default_registry


class ToolManager:
    def __init__(self, registry: Optional[ToolRegistry] = None) -> None:
        self._registry = registry or create_default_registry()

    @property
    def registry(self) -> ToolRegistry:
        return self._registry

    async def execute(self, name: str, arguments: dict | None = None) -> ToolResult:
        tool_class = self._registry.get(name)
        if tool_class is None:
            return ToolResult.failed(f"Tool 未注册: {name}", tool_name=name)
        tool = tool_class()
        await tool.initialize()
        request = ToolRequest(tool_name=name, arguments=arguments or {})
        if not await tool.validate(request):
            return ToolResult.failed("参数校验失败", tool_name=name)
        result = await tool.execute(request)
        await tool.cleanup()
        return result
