"""Crawl4AIAdapter — Crawl4AI 适配器"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Optional

from plugin.context import PluginContext
from plugin.result import PluginResult
from plugin.crawl4ai.mapper import Crawl4AIMapper, Crawl4AIRequest, Crawl4AIResponse


@dataclass
class Crawl4AIAdapterConfig:
    timeout: int = 60
    max_retries: int = 3
    validate_request: bool = True
    default_cache: str = "enabled"


@dataclass
class AdapterResult:
    success: bool = False
    plugin_result: Optional[PluginResult] = None
    crawl4ai_request: Optional[Crawl4AIRequest] = None
    crawl4ai_response: Optional[Crawl4AIResponse] = None
    duration_ms: float = 0.0
    error: str = ""

    def __bool__(self) -> bool:
        return self.success


class Crawl4AIAdapter:
    def __init__(
        self,
        mapper: Optional[Crawl4AIMapper] = None,
        config: Optional[Crawl4AIAdapterConfig] = None,
    ) -> None:
        self._mapper = mapper or Crawl4AIMapper()
        self._config = config or Crawl4AIAdapterConfig()

    @property
    def mapper(self) -> Crawl4AIMapper:
        return self._mapper

    @property
    def config(self) -> Crawl4AIAdapterConfig:
        return self._config

    async def execute(self, context: PluginContext) -> AdapterResult:
        start = datetime.now()
        request = self._mapper.context_to_request(context)

        if self._config.validate_request:
            errors = await self._mapper.validate_request(request)
            if errors:
                return AdapterResult(success=False, error="; ".join(errors),
                                      duration_ms=(datetime.now() - start).total_seconds() * 1000)

        try:
            response = await self._call_crawl4ai(request)
        except Exception as e:
            return AdapterResult(success=False, error=f"Crawl4AI 调用失败: {e}",
                                  duration_ms=(datetime.now() - start).total_seconds() * 1000)

        plugin_result = self._mapper.response_to_plugin_result(response)
        return AdapterResult(
            success=response.success,
            plugin_result=plugin_result,
            crawl4ai_request=request,
            crawl4ai_response=response,
            duration_ms=(datetime.now() - start).total_seconds() * 1000,
        )

    async def _call_crawl4ai(self, request: Crawl4AIRequest) -> Crawl4AIResponse:
        if not request.is_valid:
            return Crawl4AIResponse(success=False, error="无效请求")
        return Crawl4AIResponse(success=True, total_count=0, data=[])
