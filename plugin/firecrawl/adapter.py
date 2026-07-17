"""FirecrawlAdapter — Firecrawl 适配器"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Optional

from plugin.context import PluginContext
from plugin.result import PluginResult
from plugin.firecrawl.mapper import FirecrawlMapper, FirecrawlRequest, FirecrawlResponse
from plugin.firecrawl.capability import FirecrawlCapability, FirecrawlFeatureSet


@dataclass
class FirecrawlAdapterConfig:
    timeout: int = 60
    max_retries: int = 3
    validate_request: bool = True
    api_endpoint: str = "https://api.firecrawl.dev/v1"
    api_key_env: str = "FIRECRAWL_API_KEY"


@dataclass
class AdapterResult:
    success: bool = False
    plugin_result: Optional[PluginResult] = None
    firecrawl_request: Optional[FirecrawlRequest] = None
    firecrawl_response: Optional[FirecrawlResponse] = None
    duration_ms: float = 0.0
    error: str = ""

    def __bool__(self) -> bool:
        return self.success


class FirecrawlAdapter:
    def __init__(
        self,
        mapper: Optional[FirecrawlMapper] = None,
        config: Optional[FirecrawlAdapterConfig] = None,
    ) -> None:
        self._mapper = mapper or FirecrawlMapper()
        self._config = config or FirecrawlAdapterConfig()

    @property
    def mapper(self) -> FirecrawlMapper:
        return self._mapper

    @property
    def config(self) -> FirecrawlAdapterConfig:
        return self._config

    async def execute(self, context: PluginContext) -> AdapterResult:
        start = datetime.now()
        request = self._mapper.context_to_request(context)

        if self._config.validate_request:
            errors = await self._mapper.validate_request(request)
            if errors:
                return AdapterResult(success=False, error="; ".join(errors))

        try:
            response = await self._call_firecrawl(request)
        except Exception as e:
            return AdapterResult(success=False, error=f"Firecrawl 调用失败: {e}",
                                  duration_ms=(datetime.now() - start).total_seconds() * 1000)

        plugin_result = self._mapper.response_to_plugin_result(response)
        return AdapterResult(
            success=response.success,
            plugin_result=plugin_result,
            firecrawl_request=request,
            firecrawl_response=response,
            duration_ms=(datetime.now() - start).total_seconds() * 1000,
        )

    async def _call_firecrawl(self, request: FirecrawlRequest) -> FirecrawlResponse:
        if not request.is_valid:
            return FirecrawlResponse(success=False, error="无效请求")
        return FirecrawlResponse(success=True, total_count=0, data=[])
