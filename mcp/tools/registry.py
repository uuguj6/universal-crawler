"""ToolRegistry — MCP Tool 注册中心"""

from __future__ import annotations

from typing import Optional, Type

from mcp.tools.base import BaseTool
from mcp.tools.models import ToolCapability


class ToolRegistry:
    def __init__(self) -> None:
        self._tools: dict[str, Type[BaseTool]] = {}

    def register(self, tool_class: Type[BaseTool]) -> None:
        name = tool_class.metadata.name
        if not name:
            raise ValueError("Tool 必须有名称")
        if name in self._tools:
            raise ValueError(f"Tool 已注册: {name}")
        if not (isinstance(tool_class, type) and issubclass(tool_class, BaseTool)):
            raise TypeError("必须是 BaseTool 子类")
        self._tools[name] = tool_class

    def get(self, name: str) -> Optional[Type[BaseTool]]:
        return self._tools.get(name)

    def get_or_fail(self, name: str) -> Type[BaseTool]:
        if name not in self._tools:
            raise KeyError(f"Tool 未注册: {name}")
        return self._tools[name]

    def has(self, name: str) -> bool:
        return name in self._tools

    def unregister(self, name: str) -> None:
        self._tools.pop(name, None)

    def list_by_capability(self, cap: ToolCapability) -> list[Type[BaseTool]]:
        return [c for c in self._tools.values() if c.metadata.capability == cap]

    def clear(self) -> None:
        self._tools.clear()

    @property
    def count(self) -> int:
        return len(self._tools)

    @property
    def names(self) -> list[str]:
        return list(self._tools.keys())

    @property
    def all(self) -> list[Type[BaseTool]]:
        return list(self._tools.values())


def create_default_registry() -> ToolRegistry:
    return ToolRegistry()
