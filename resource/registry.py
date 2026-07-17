"""
ResourceRegistry — 资源处理器注册中心

统一管理未来资源处理器的注册和查找。
当前全部为 Stub。
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Optional, Callable, Awaitable

from resource.models import ResourceType, ResourceMetadata, ResourceResult


HandlerFunc = Callable[..., Awaitable[ResourceResult]]


@dataclass
class HandlerEntry:
    """处理器注册条目"""
    resource_type: ResourceType
    handler: HandlerFunc
    name: str = ""
    description: str = ""


class ResourceRegistry:
    """资源处理器注册中心

    管理所有资源类型对应的处理器。
    当前全部为 Stub。

    Usage:
        registry = ResourceRegistry()
        registry.register(ResourceType.IMAGE, my_image_handler)
        handler = registry.get(ResourceType.IMAGE)
    """

    def __init__(self) -> None:
        self._handlers: dict[ResourceType, list[HandlerEntry]] = {}

    def register(
        self,
        resource_type: ResourceType,
        handler: HandlerFunc,
        name: str = "",
        description: str = "",
    ) -> None:
        """注册资源处理器

        Args:
            resource_type: 处理的资源类型
            handler: 处理器函数
            name: 处理器名称
            description: 处理器描述
        """
        if resource_type not in self._handlers:
            self._handlers[resource_type] = []
        self._handlers[resource_type].append(HandlerEntry(
            resource_type=resource_type,
            handler=handler,
            name=name or f"{resource_type.value}_handler",
            description=description,
        ))

    def get(
        self,
        resource_type: ResourceType,
    ) -> list[HandlerEntry]:
        """获取指定资源类型的所有处理器

        Args:
            resource_type: 资源类型

        Returns:
            处理器列表
        """
        return self._handlers.get(resource_type, [])

    def has_handler(self, resource_type: ResourceType) -> bool:
        """检查是否有指定类型的处理器"""
        return resource_type in self._handlers and len(self._handlers[resource_type]) > 0

    def supported_types(self) -> list[ResourceType]:
        """列出所有已注册处理器支持的资源类型"""
        return list(self._handlers.keys())

    @property
    def count(self) -> int:
        return sum(len(handlers) for handlers in self._handlers.values())

    def clear(self) -> None:
        self._handlers.clear()
