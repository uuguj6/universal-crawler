"""FirecrawlMapper — Firecrawl 参数/结果映射器"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Optional

from plugin.context import PluginContext
from plugin.result import PluginResult


@dataclass
class FirecrawlRequest:
    url: str = ""
    site_name: str = ""
    fields: list[str] = field(default_factory=list)
    keyword: str = ""
    output_format: str = "markdown"
    max_pages: int = 10
    mode: str = "scrape"
    js_render: bool = False
    proxy: str = ""
    extra: dict[str, Any] = field(default_factory=dict)

    @property
    def is_valid(self) -> bool:
        return bool(self.url) if self.mode != "search" else bool(self.keyword or self.url)


@dataclass
class FirecrawlResponse:
    success: bool = False
    data: list[dict[str, Any]] = field(default_factory=list)
    total_count: int = 0
    file_path: str = ""
    error: str = ""
    duration_ms: float = 0.0
    pages_crawled: int = 0
    credits_used: int = 0

    def to_plugin_result(self) -> PluginResult:
        if self.success:
            return PluginResult.ok(
                data={
                    "total_count": self.total_count,
                    "file_path": self.file_path,
                    "pages_crawled": self.pages_crawled,
                    "items": self.data,
                },
                output_files=[self.file_path] if self.file_path else [],
            )
        return PluginResult.failed(error=self.error)


class FirecrawlMapper:
    def context_to_request(self, context: PluginContext) -> FirecrawlRequest:
        return FirecrawlRequest(
            url=context.url,
            site_name=context.site_name,
            fields=list(context.fields),
            output_format=context.config.get("output_format", "markdown"),
            max_pages=int(context.config.get("max_pages", 10)),
            mode=context.config.get("mode", "scrape"),
            js_render=bool(context.config.get("js_render", False)),
            extra=dict(context.extra),
        )

    def response_to_plugin_result(self, response: FirecrawlResponse) -> PluginResult:
        return response.to_plugin_result()

    async def validate_request(self, request: FirecrawlRequest) -> list[str]:
        errors = []
        if request.mode != "search" and not request.url:
            errors.append("FirecrawlRequest 缺少 URL")
        if not request.site_name:
            errors.append("FirecrawlRequest 缺少 site_name")
        if request.max_pages <= 0:
            errors.append("max_pages 必须大于 0")
        return errors
