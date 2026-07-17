"""SeleniumAdapter — Selenium 适配器"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Optional

from plugin.context import PluginContext
from plugin.result import PluginResult
from plugin.selenium.mapper import SeleniumMapper, SeleniumRequest, SeleniumResponse


@dataclass
class SeleniumAdapterConfig:
    timeout: int = 60
    max_retries: int = 3
    validate_request: bool = True


@dataclass
class AdapterResult:
    success: bool = False
    plugin_result: Optional[PluginResult] = None
    sel_request: Optional[SeleniumRequest] = None
    sel_response: Optional[SeleniumResponse] = None
    duration_ms: float = 0.0
    error: str = ""

    def __bool__(self) -> bool:
        return self.success


class SeleniumAdapter:
    def __init__(self, mapper: Optional[SeleniumMapper] = None,
                 config: Optional[SeleniumAdapterConfig] = None) -> None:
        self._mapper = mapper or SeleniumMapper()
        self._config = config or SeleniumAdapterConfig()

    @property
    def mapper(self) -> SeleniumMapper:
        return self._mapper

    async def execute(self, context: PluginContext) -> AdapterResult:
        start = datetime.now()
        request = self._mapper.context_to_request(context)
        if self._config.validate_request:
            errors = await self._mapper.validate_request(request)
            if errors:
                return AdapterResult(success=False, error="; ".join(errors),
                                      duration_ms=(datetime.now() - start).total_seconds() * 1000)
        try:
            response = await self._call_selenium(request)
        except Exception as e:
            return AdapterResult(success=False, error=f"Selenium 调用失败: {e}")
        pr = self._mapper.response_to_plugin_result(response)
        return AdapterResult(success=response.success, plugin_result=pr,
                              sel_request=request, sel_response=response,
                              duration_ms=(datetime.now() - start).total_seconds() * 1000)

    async def _call_selenium(self, request: SeleniumRequest) -> SeleniumResponse:
        if not request.is_valid:
            return SeleniumResponse(success=False, error="无效请求")
        return SeleniumResponse(success=True, html="", data=[])
