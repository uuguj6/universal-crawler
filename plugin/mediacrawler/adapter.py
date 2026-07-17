"""
MediaCrawlerAdapter — MediaCrawler 适配器

负责将 MediaCrawler 接入 Plugin SDK。
所有适配逻辑在此集中，不修改 MediaCrawler 源码。

使用 requests + BeautifulSoup 进行真实页面采集。
字段提取委托给 FieldExtractor（extractor.py）。
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Optional

from plugin.mediacrawler.mapper import (
    MediaCrawlerRequest,
    MediaCrawlerResponse,
    MediaCrawlerMapper,
    MappingReport,
    DEFAULT_MAPPER,
)
from plugin.mediacrawler.extractor import FieldExtractor
from plugin.result import PluginResult
from plugin.context import PluginContext


@dataclass
class MediaCrawlerAdapterConfig:
    """Adapter 配置"""
    timeout: int = 60
    max_retries: int = 3
    validate_request: bool = True
    collect_metrics: bool = True


@dataclass
class AdapterResult:
    """Adapter 执行结果"""
    success: bool = False
    plugin_result: Optional[PluginResult] = None
    request: Optional[MediaCrawlerRequest] = None
    response: Optional[MediaCrawlerResponse] = None
    mapping_report: Optional[MappingReport] = None
    duration_ms: float = 0.0
    error: Optional[str] = None

    def __bool__(self) -> bool:
        return self.success


class MediaCrawlerAdapterError(Exception):
    """Adapter 异常"""
    pass


class MediaCrawlerAdapter:
    """MediaCrawler 适配器

    统一管理 MediaCrawler 的接入。
    """

    def __init__(
        self,
        mapper: Optional[MediaCrawlerMapper] = None,
        config: Optional[MediaCrawlerAdapterConfig] = None,
        extractor: Optional[FieldExtractor] = None,
    ) -> None:
        self._mapper = mapper or DEFAULT_MAPPER
        self._config = config or MediaCrawlerAdapterConfig()
        self._extractor = extractor or FieldExtractor()

    @property
    def mapper(self) -> MediaCrawlerMapper:
        return self._mapper

    @property
    def config(self) -> MediaCrawlerAdapterConfig:
        return self._config

    async def execute(
        self,
        context: PluginContext,
    ) -> AdapterResult:
        """执行 Adapter 适配流程

        完整流程:
            1. PluginContext -> MediaCrawlerRequest（参数转换）
            2. 验证 Request 合法性
            3. 调用 MediaCrawler（通过外部执行接口）
            4. MediaCrawlerResponse -> PluginResult（结果转换）
            5. 返回 AdapterResult
        """
        start = datetime.now()

        # 1. 参数转换: PluginContext -> MediaCrawlerRequest
        request = self._mapper.context_to_request(context)

        mapping_report = MappingReport()

        # 2. 验证
        if self._config.validate_request:
            mapping_report = await self._mapper.validate_request(request)
            if mapping_report.has_errors:
                return AdapterResult(
                    success=False,
                    error="; ".join(mapping_report.errors),
                    request=request,
                    mapping_report=mapping_report,
                    duration_ms=(datetime.now() - start).total_seconds() * 1000,
                )

        # 3. 调用 MediaCrawler
        try:
            response = await self._call_mediacrawler(request)
        except Exception as e:
            return AdapterResult(
                success=False,
                error=f"MediaCrawler 调用失败: {e}",
                request=request,
                mapping_report=mapping_report,
                duration_ms=(datetime.now() - start).total_seconds() * 1000,
            )

        # 4. 结果转换: MediaCrawlerResponse -> PluginResult
        plugin_result = self._mapper.response_to_plugin_result(response)

        duration = (datetime.now() - start).total_seconds() * 1000

        return AdapterResult(
            success=response.success,
            plugin_result=plugin_result,
            request=request,
            response=response,
            mapping_report=mapping_report,
            duration_ms=duration,
        )

    async def _call_mediacrawler(
        self,
        request: MediaCrawlerRequest,
    ) -> MediaCrawlerResponse:
        """Real page fetch using requests + BeautifulSoup"""
        import asyncio
        if not request.is_valid:
            return MediaCrawlerResponse(success=False, error="invalid request")

        loop = asyncio.get_event_loop()

        def _fetch():
            import requests as req
            headers = {
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
                "Accept": "text/html,*/*;q=0.9",
                "Accept-Language": "zh-CN,zh;q=0.9",
            }
            resp = req.get(
                request.url, headers=headers,
                timeout=self._config.timeout, allow_redirects=True,
            )
            resp.raise_for_status()
            if resp.encoding and resp.encoding.lower() != "utf-8":
                resp.encoding = resp.apparent_encoding or "utf-8"
            return resp.text, resp.status_code

        try:
            html, status_code = await loop.run_in_executor(None, _fetch)
        except Exception as e:
            em = str(e)
            if "timeout" in em.lower():
                return MediaCrawlerResponse(success=False, error=f"timeout (>={self._config.timeout}s)")
            return MediaCrawlerResponse(success=False, error=f"fetch failed: {em[:200]}")

        from bs4 import BeautifulSoup
        soup = BeautifulSoup(html, "lxml")
        title = soup.title.get_text(strip=True) if soup.title else ""
        body = soup.find("body")
        full_text = body.get_text(separator="\n", strip=True) if body else ""

        structured = []
        if request.fields:
            row = {}
            for fn in request.fields:
                val = self._extract_field(soup, fn)
                row[fn] = val or ""
            if row:
                structured.append(row)
        else:
            links = [a.get("href", "") for a in soup.find_all("a", href=True)][:10]
            structured.append({
                "title": title, "text_length": len(full_text),
                "links_found": len(links),
            })

        return MediaCrawlerResponse(
            success=True, data=structured, total_count=len(structured),
            extra={"raw_html": html},
        )

    def _extract_field(self, soup, field_name):
        """Extract a field value from HTML using FieldExtractor"""
        result = self._extractor.extract_field(soup, field_name)
        return result.value

    def _extract_image_urls(self, soup) -> list:
        return self._extractor.extract_image_urls(soup)
