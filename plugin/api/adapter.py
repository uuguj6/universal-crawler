"""APIAdapter — API Plugin 适配器"""

from __future__ import annotations

from typing import Optional, Type

from plugin.base import BasePlugin
from plugin.metadata import PluginMetadata, PluginCapability, PluginCapabilitySet
from plugin.context import PluginContext
from plugin.result import PluginResult
from plugin.api.base import BaseAPIPlugin
from plugin.api.models import APIRequest, APIResult


class APIAdapter(BasePlugin):
    """将任意 BaseAPIPlugin 包装为标准 BasePlugin"""
    metadata = PluginMetadata(name="api_adapter", version="1.0.0")
    capabilities = PluginCapabilitySet({PluginCapability.PARSER})

    def __init__(self, api_plugin: BaseAPIPlugin) -> None:
        super().__init__()
        self._api_plugin = api_plugin
        self.metadata = PluginMetadata(
            name=f"api_{api_plugin.name}",
            version="1.0.0",
            description=api_plugin.description or f"API Plugin: {api_plugin.name}",
        )

    async def initialize(self) -> None:
        await self._api_plugin.initialize()
        await self._api_plugin.authenticate()

    async def execute(self, context: PluginContext) -> PluginResult:
        request = await self._api_plugin.build_request(
            url=context.url,
            method=context.config.get("method", "GET"),
        )
        result = await self._api_plugin.execute(request)
        if result.success:
            return PluginResult.ok(data={"records": result.records_count, "data": result.data})
        return PluginResult.failed(error=result.error)
