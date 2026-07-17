"""MCPRegistry — MCP 工具/资源/提示注册中心"""

from __future__ import annotations

from typing import Optional

from mcp.models import MCPToolDef, MCPResourceDef, MCPPromptDef


class MCPRegistry:
    def __init__(self) -> None:
        self._tools: dict[str, MCPToolDef] = {}
        self._resources: dict[str, MCPResourceDef] = {}
        self._prompts: dict[str, MCPPromptDef] = {}

    def register_tool(self, tool: MCPToolDef) -> None:
        if not tool.name:
            raise ValueError("Tool name 不能为空")
        self._tools[tool.name] = tool

    def register_resource(self, resource: MCPResourceDef) -> None:
        if not resource.uri:
            raise ValueError("Resource uri 不能为空")
        self._resources[resource.uri] = resource

    def register_prompt(self, prompt: MCPPromptDef) -> None:
        if not prompt.name:
            raise ValueError("Prompt name 不能为空")
        self._prompts[prompt.name] = prompt

    def get_tool(self, name: str) -> Optional[MCPToolDef]:
        return self._tools.get(name)

    def get_resource(self, uri: str) -> Optional[MCPResourceDef]:
        return self._resources.get(uri)

    def get_prompt(self, name: str) -> Optional[MCPPromptDef]:
        return self._prompts.get(name)

    def has_tool(self, name: str) -> bool:
        return name in self._tools

    @property
    def tools(self) -> list[MCPToolDef]:
        return list(self._tools.values())

    @property
    def resources(self) -> list[MCPResourceDef]:
        return list(self._resources.values())

    @property
    def prompts(self) -> list[MCPPromptDef]:
        return list(self._prompts.values())

    @property
    def tool_count(self) -> int:
        return len(self._tools)

    def clear(self) -> None:
        self._tools.clear()
        self._resources.clear()
        self._prompts.clear()


def create_default_registry() -> MCPRegistry:
    return MCPRegistry()
