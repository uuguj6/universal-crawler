"""Crawl4AIMapper — Crawl4AI 参数/结果映射器"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Optional

from plugin.context import PluginContext
from plugin.result import PluginResult


@dataclass
class Crawl4AIRequest:
    url: str = ""
    site_name: str = ""
    fields: list[str] = field(default_factory=list)
    keyword: str = ""
    max_depth: int = 2
    max_pages: int = 50
    cache_mode: str = "enabled"
    proxy: str = ""
    user_agent: str = ""
    extract_type: str = "raw"
    output_format: str = "json"
    extra: dict[str, Any] = field(default_factory=dict)

    @property
    def is_valid(self) -> bool:
        return bool(self.url)


@dataclass
class Crawl4AIResponse:
    success: bool = False
    data: list[dict[str, Any]] = field(default_factory=list)
    total_count: int = 0
    file_path: str = ""
    error: str = ""
    duration_ms: float = 0.0
    pages_crawled: int = 0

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


class Crawl4AIMapper:
    def context_to_request(self, context: PluginContext) -> Crawl4AIRequest:
        return Crawl4AIRequest(
            url=context.url,
            site_name=context.site_name,
            fields=list(context.fields),
            max_depth=int(context.config.get("max_depth", 2)),
            max_pages=int(context.config.get("max_pages", 50)),
            cache_mode=context.config.get("cache_mode", "enabled"),
            extract_type=context.config.get("extract_type", "raw"),
            output_format=context.config.get("output_format", "json"),
            extra=dict(context.extra),
        )

    def response_to_plugin_result(self, response: Crawl4AIResponse) -> PluginResult:
        return response.to_plugin_result()

    async def validate_request(self, request: Crawl4AIRequest) -> list[str]:
        errors = []
        if not request.url:
            errors.append("Crawl4AIRequest 缺少 URL")
        if not request.site_name:
            errors.append("Crawl4AIRequest 缺少 site_name")
        if request.max_depth <= 0:
            errors.append("max_depth 必须大于 0")
        return errors
