"""PlaywrightMapper — Playwright 参数/结果映射器

支持 cookies 字段从 PluginContext 提取。
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from plugin.context import PluginContext
from plugin.result import PluginResult


@dataclass
class PlaywrightRequest:
    url: str = ""
    site_name: str = ""
    fields: list[str] = field(default_factory=list)
    browser_type: str = "chromium"
    headless: bool = True
    viewport_width: int = 1920
    viewport_height: int = 1080
    screenshot: bool = False
    extract_dom: bool = True
    timeout: int = 30
    wait_until: str = "networkidle"
    proxy: str = ""
    cookies: Any = ""
    js_script: str = ""
    js_args: dict[str, Any] = field(default_factory=dict)
    extra: dict[str, Any] = field(default_factory=dict)

    @property
    def is_valid(self) -> bool:
        return bool(self.url)


@dataclass
class PlaywrightResponse:
    success: bool = False
    html: str = ""
    dom_json: str = ""
    screenshot_path: str = ""
    pdf_path: str = ""
    data: list[dict[str, Any]] = field(default_factory=list)
    total_count: int = 0
    error: str = ""
    duration_ms: float = 0.0

    def to_plugin_result(self) -> PluginResult:
        if self.success:
            return PluginResult.ok(data={"total_count": self.total_count, "items": len(self.data)})
        return PluginResult.failed(error=self.error)


class PlaywrightMapper:
    def context_to_request(self, context: PluginContext) -> PlaywrightRequest:
        return PlaywrightRequest(
            url=context.url,
            site_name=context.site_name,
            fields=list(context.fields),
            browser_type=context.config.get("browser_type", "chromium"),
            headless=bool(context.config.get("headless", True)),
            screenshot=bool(context.config.get("screenshot", False)),
            timeout=int(context.config.get("timeout", 30)),
            cookies=context.config.get("cookies", ""),
            js_script=context.config.get("js_script", ""),
            js_args=context.config.get("js_args", {}),
            extra=dict(context.extra),
        )

    def response_to_plugin_result(self, response: PlaywrightResponse) -> PluginResult:
        return response.to_plugin_result()

    async def validate_request(self, request: PlaywrightRequest) -> list[str]:
        errors = []
        if not request.url:
            errors.append("PlaywrightRequest 缺少 URL")
        if not request.site_name:
            errors.append("PlaywrightRequest 缺少 site_name")
        return errors
