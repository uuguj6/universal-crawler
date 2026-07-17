"""BrowserUseMapper — Browser Use 参数/结果映射器"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from plugin.context import PluginContext
from plugin.result import PluginResult


@dataclass
class BrowserUseRequest:
    url: str = ""
    site_name: str = ""
    fields: list[str] = field(default_factory=list)
    actions: list[str] = field(default_factory=list)
    screenshot: bool = False
    extract_dom: bool = True
    timeout: int = 30
    headless: bool = True
    proxy: str = ""
    cookies: str = ""
    extra: dict[str, Any] = field(default_factory=dict)

    @property
    def is_valid(self) -> bool:
        return bool(self.url) or len(self.actions) > 0


@dataclass
class BrowserUseResponse:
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
            return PluginResult.ok(
                data={
                    "html_length": len(self.html),
                    "total_count": self.total_count,
                    "dom_extracted": bool(self.dom_json),
                    "screenshot_taken": bool(self.screenshot_path),
                    "items": self.data,
                },
            )
        return PluginResult.failed(error=self.error)


class BrowserUseMapper:
    def context_to_request(self, context: PluginContext) -> BrowserUseRequest:
        return BrowserUseRequest(
            url=context.url,
            site_name=context.site_name,
            fields=list(context.fields),
            screenshot=bool(context.config.get("screenshot", False)),
            extract_dom=bool(context.config.get("extract_dom", True)),
            timeout=int(context.config.get("timeout", 30)),
            headless=bool(context.config.get("headless", True)),
            cookies=context.config.get("cookies", ""),
            extra=dict(context.extra),
        )

    def response_to_plugin_result(self, response: BrowserUseResponse) -> PluginResult:
        return response.to_plugin_result()

    async def validate_request(self, request: BrowserUseRequest) -> list[str]:
        errors = []
        if not request.url and not request.actions:
            errors.append("BrowserUseRequest 需要 URL 或 actions")
        if not request.site_name:
            errors.append("BrowserUseRequest 缺少 site_name")
        return errors
