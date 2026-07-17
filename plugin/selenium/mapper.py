"""SeleniumMapper — Selenium 参数/结果映射器"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from plugin.context import PluginContext
from plugin.result import PluginResult


@dataclass
class SeleniumRequest:
    url: str = ""
    site_name: str = ""
    fields: list[str] = field(default_factory=list)
    browser_name: str = "chrome"
    headless: bool = True
    screenshot: bool = False
    extract_dom: bool = True
    timeout: int = 30
    implicit_wait: int = 10
    proxy: str = ""
    extra: dict[str, Any] = field(default_factory=dict)

    @property
    def is_valid(self) -> bool:
        return bool(self.url)


@dataclass
class SeleniumResponse:
    success: bool = False
    html: str = ""
    dom_json: str = ""
    screenshot_path: str = ""
    data: list[dict[str, Any]] = field(default_factory=list)
    total_count: int = 0
    error: str = ""
    duration_ms: float = 0.0

    def to_plugin_result(self) -> PluginResult:
        if self.success:
            return PluginResult.ok(data={"html_length": len(self.html), "total_count": self.total_count})
        return PluginResult.failed(error=self.error)


class SeleniumMapper:
    def context_to_request(self, context: PluginContext) -> SeleniumRequest:
        return SeleniumRequest(
            url=context.url, site_name=context.site_name, fields=list(context.fields),
            browser_name=context.config.get("browser_name", "chrome"),
            headless=bool(context.config.get("headless", True)),
            screenshot=bool(context.config.get("screenshot", False)),
            timeout=int(context.config.get("timeout", 30)),
            extra=dict(context.extra),
        )

    def response_to_plugin_result(self, response: SeleniumResponse) -> PluginResult:
        return response.to_plugin_result()

    async def validate_request(self, request: SeleniumRequest) -> list[str]:
        errors = []
        if not request.url:
            errors.append("SeleniumRequest 缺少 URL")
        if not request.site_name:
            errors.append("SeleniumRequest 缺少 site_name")
        return errors
