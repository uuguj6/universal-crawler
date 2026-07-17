"""BrowserUseAdapter — Browser Use 适配器"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Optional

from plugin.context import PluginContext
from plugin.result import PluginResult
from plugin.browser_use.mapper import BrowserUseMapper, BrowserUseRequest, BrowserUseResponse


@dataclass
class BrowserUseAdapterConfig:
    timeout: int = 60
    max_retries: int = 3
    validate_request: bool = True
    default_headless: bool = True


@dataclass
class AdapterResult:
    success: bool = False
    plugin_result: Optional[PluginResult] = None
    browser_request: Optional[BrowserUseRequest] = None
    browser_response: Optional[BrowserUseResponse] = None
    duration_ms: float = 0.0
    error: str = ""

    def __bool__(self) -> bool:
        return self.success


class BrowserUseAdapter:
    def __init__(
        self,
        mapper: Optional[BrowserUseMapper] = None,
        config: Optional[BrowserUseAdapterConfig] = None,
    ) -> None:
        self._mapper = mapper or BrowserUseMapper()
        self._config = config or BrowserUseAdapterConfig()

    @property
    def mapper(self) -> BrowserUseMapper:
        return self._mapper

    @property
    def config(self) -> BrowserUseAdapterConfig:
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
            response = await self._call_browser_use(request)
        except Exception as e:
            return AdapterResult(success=False, error=f"Browser Use 调用失败: {e}",
                                  duration_ms=(datetime.now() - start).total_seconds() * 1000)

        plugin_result = self._mapper.response_to_plugin_result(response)
        return AdapterResult(
            success=response.success,
            plugin_result=plugin_result,
            browser_request=request,
            browser_response=response,
            duration_ms=(datetime.now() - start).total_seconds() * 1000,
        )

    async def _call_browser_use(self, request: BrowserUseRequest) -> BrowserUseResponse:
        if not request.is_valid:
            return BrowserUseResponse(success=False, error="无效请求")
        return BrowserUseResponse(success=True, total_count=0, data=[])
