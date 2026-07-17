"""Tests for plugin/crawl4ai/ — Crawl4AI Plugin Adapter"""

import asyncio
import pytest

from plugin.context import PluginContext
from plugin.result import PluginResult
from plugin.registry import PluginRegistry
from plugin.manager import PluginManager

from plugin.crawl4ai import (
    Crawl4AIPlugin, CRAWL4AI_CAPABILITIES,
    Crawl4AIAdapter, Crawl4AIAdapterConfig,
    Crawl4AIMapper, Crawl4AICapability, Crawl4AIFeatureSet, Compatibility,
)
from plugin.crawl4ai.mapper import Crawl4AIRequest, Crawl4AIResponse


class TestCrawl4AICapability:
    def test_all_capabilities(self) -> None:
        expected = {"async_crawl", "strategy_crawl", "cache_aware",
                     "ssl_compatible", "proxy_support", "custom_headers",
                     "user_agent_rotation", "depth_crawl", "url_filter",
                     "extraction_strategy"}
        assert {c.value for c in Crawl4AICapability} == expected


class TestCompatibility:
    def test_default(self) -> None:
        c = Compatibility.default()
        assert c.workflow_compatible is True
        assert c.resource_pipeline_compatible is False


class TestCrawl4AIFeatureSet:
    def test_default(self) -> None:
        fs = Crawl4AIFeatureSet.default()
        assert fs.has(Crawl4AICapability.ASYNC_CRAWL) is True
        assert fs.has(Crawl4AICapability.CACHE_AWARE) is True
        assert fs.has(Crawl4AICapability.EXTRACTION_STRATEGY) is False


class TestCrawl4AIRequest:
    def test_default(self) -> None:
        r = Crawl4AIRequest()
        assert r.is_valid is False

    def test_valid(self) -> None:
        r = Crawl4AIRequest(url="https://test.com", site_name="test")
        assert r.is_valid is True


class TestCrawl4AIResponse:
    def test_ok(self) -> None:
        r = Crawl4AIResponse(success=True, total_count=5)
        pr = r.to_plugin_result()
        assert pr.is_success is True

    def test_failed(self) -> None:
        r = Crawl4AIResponse(success=False, error="error")
        assert r.to_plugin_result().is_failed is True


class TestCrawl4AIMapper:
    def test_context_to_request(self) -> None:
        m = Crawl4AIMapper()
        ctx = PluginContext(site_name="test", url="https://test.com",
                            config={"max_depth": 3, "cache_mode": "disabled"})
        req = m.context_to_request(ctx)
        assert req.max_depth == 3
        assert req.cache_mode == "disabled"

    def test_validate(self) -> None:
        m = Crawl4AIMapper()
        e1 = asyncio.run(m.validate_request(Crawl4AIRequest(site_name="t")))
        assert len(e1) >= 1
        e2 = asyncio.run(m.validate_request(Crawl4AIRequest(url="https://t.com", site_name="t")))
        assert len(e2) == 0


class TestCrawl4AIAdapter:
    def test_default(self) -> None:
        a = Crawl4AIAdapter()
        assert a.mapper is not None

    def test_execute_valid(self) -> None:
        a = Crawl4AIAdapter()
        ctx = PluginContext(site_name="test", url="https://test.com", config={"max_depth": 2})
        result = asyncio.run(a.execute(ctx))
        assert result.success is True

    def test_execute_invalid(self) -> None:
        a = Crawl4AIAdapter()
        result = asyncio.run(a.execute(PluginContext(site_name="test")))
        assert result.success is False


class TestCrawl4AIPlugin:
    def test_metadata(self) -> None:
        p = Crawl4AIPlugin()
        assert p.name == "crawl4ai"
        assert p.has_capability("crawler") is True
        assert p.has_capability("parser") is True
        assert p.has_capability("exporter") is False

    def test_capabilities_count(self) -> None:
        assert CRAWL4AI_CAPABILITIES.count == 3

    def test_initialize_and_execute(self) -> None:
        p = Crawl4AIPlugin()
        asyncio.run(p.initialize())
        ctx = PluginContext(site_name="test", url="https://test.com")
        result = asyncio.run(p.execute(ctx))
        assert result.is_success is True

    def test_via_plugin_sdk(self) -> None:
        registry = PluginRegistry()
        registry.register(Crawl4AIPlugin)
        mgr = PluginManager(registry=registry)
        ctx = PluginContext(site_name="test", url="https://test.com")
        result = asyncio.run(mgr.execute("crawl4ai", ctx))
        assert result.is_success is True
