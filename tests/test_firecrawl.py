"""Tests for plugin/firecrawl/ — Firecrawl Plugin Adapter"""

import asyncio
import pytest

from plugin.context import PluginContext
from plugin.result import PluginResult
from plugin.registry import PluginRegistry
from plugin.manager import PluginManager
from plugin.metadata import PluginCapability

from plugin.firecrawl import (
    FirecrawlPlugin, FIRECRAWL_CAPABILITIES,
    FirecrawlAdapter, FirecrawlAdapterConfig,
    FirecrawlMapper, FirecrawlCapability, FirecrawlFeatureSet,
)
from plugin.firecrawl.mapper import FirecrawlRequest, FirecrawlResponse


class TestFirecrawlCapability:
    def test_all_capabilities(self) -> None:
        expected = {"web_scrape", "web_crawl", "map", "search",
                     "llm_extract", "screenshot", "batch_scrape",
                     "javascript_rendering"}
        assert {c.value for c in FirecrawlCapability} == expected


class TestFirecrawlFeatureSet:
    def test_default(self) -> None:
        fs = FirecrawlFeatureSet.default()
        assert fs.has(FirecrawlCapability.WEB_SCRAPE) is True
        assert fs.has(FirecrawlCapability.WEB_CRAWL) is True
        assert fs.has(FirecrawlCapability.SCREENSHOT) is False


class TestFirecrawlRequest:
    def test_default(self) -> None:
        r = FirecrawlRequest()
        assert r.is_valid is False

    def test_valid(self) -> None:
        r = FirecrawlRequest(url="https://test.com", site_name="test")
        assert r.is_valid is True

    def test_search_valid(self) -> None:
        r = FirecrawlRequest(mode="search", keyword="hello", site_name="test")
        assert r.is_valid is True


class TestFirecrawlResponse:
    def test_ok(self) -> None:
        r = FirecrawlResponse(success=True, total_count=10)
        pr = r.to_plugin_result()
        assert pr.is_success is True
        assert pr.data["total_count"] == 10

    def test_failed(self) -> None:
        r = FirecrawlResponse(success=False, error="api error")
        pr = r.to_plugin_result()
        assert pr.is_failed is True


class TestFirecrawlMapper:
    def test_context_to_request(self) -> None:
        mapper = FirecrawlMapper()
        ctx = PluginContext(
            site_name="test", url="https://test.com",
            fields=["title"],
            config={"output_format": "markdown", "mode": "scrape"},
        )
        req = mapper.context_to_request(ctx)
        assert req.url == "https://test.com"
        assert req.mode == "scrape"

    def test_validate_missing_url(self) -> None:
        mapper = FirecrawlMapper()
        req = FirecrawlRequest(site_name="test")
        errors = asyncio.run(mapper.validate_request(req))
        assert len(errors) >= 1

    def test_validate_valid(self) -> None:
        mapper = FirecrawlMapper()
        req = FirecrawlRequest(url="https://test.com", site_name="test")
        errors = asyncio.run(mapper.validate_request(req))
        assert len(errors) == 0


class TestFirecrawlAdapter:
    def test_default(self) -> None:
        a = FirecrawlAdapter()
        assert a.mapper is not None
        assert a.config is not None

    def test_execute_valid(self) -> None:
        a = FirecrawlAdapter()
        ctx = PluginContext(site_name="test", url="https://test.com")
        result = asyncio.run(a.execute(ctx))
        assert result.success is True

    def test_execute_invalid(self) -> None:
        a = FirecrawlAdapter()
        ctx = PluginContext(site_name="test")
        result = asyncio.run(a.execute(ctx))
        assert result.success is False


class TestFirecrawlPlugin:
    def test_metadata(self) -> None:
        p = FirecrawlPlugin()
        assert p.name == "firecrawl"
        assert p.has_capability("crawler") is True
        assert p.has_capability("parser") is True
        assert p.has_capability("analyzer") is True
        assert p.has_capability("exporter") is False

    def test_capabilities_declared(self) -> None:
        assert FIRECRAWL_CAPABILITIES.count == 4

    def test_execute_uninitialized(self) -> None:
        p = FirecrawlPlugin()
        ctx = PluginContext(site_name="test", url="https://test.com")
        result = asyncio.run(p.execute(ctx))
        assert result.is_failed is True

    def test_initialize_and_execute(self) -> None:
        p = FirecrawlPlugin()
        asyncio.run(p.initialize())
        ctx = PluginContext(site_name="test", url="https://test.com")
        result = asyncio.run(p.execute(ctx))
        assert result.is_success is True

    def test_execute_via_plugin_sdk(self) -> None:
        registry = PluginRegistry()
        registry.register(FirecrawlPlugin)
        mgr = PluginManager(registry=registry)
        ctx = PluginContext(site_name="test", url="https://test.com")
        result = asyncio.run(mgr.execute("firecrawl", ctx))
        assert result.is_success is True
