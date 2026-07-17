"""ResourceManager — MCP Resource 管理器（Stub）"""

from __future__ import annotations

from typing import Optional

from mcp.resources.base import BaseResource
from mcp.resources.models import ResourceRequest, ResourceResult
from mcp.resources.registry import ResourceRegistry, create_default_registry


class ResourceManager:
    def __init__(self, registry: Optional[ResourceRegistry] = None) -> None:
        self._registry = registry or create_default_registry()

    @property
    def registry(self) -> ResourceRegistry:
        return self._registry

    async def read(self, name: str, uri: str = "") -> ResourceResult:
        resource_class = self._registry.get(name)
        if resource_class is None:
            return ResourceResult.failed(f"Resource 未注册: {name}", resource_name=name)
        resource = resource_class()
        await resource.initialize()
        request = ResourceRequest(uri=uri or resource.uri_pattern)
        if not await resource.validate(request):
            return ResourceResult.failed("参数校验失败", resource_name=name)
        result = await resource.read(request)
        await resource.cleanup()
        return result
