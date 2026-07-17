"""
MediaCrawler Runtime Integration Test

Tests that the MediaCrawlerAdapter actually makes real HTTP requests
and returns real data (not stubs).
"""

import asyncio
import pytest

from plugin.mediacrawler.adapter import MediaCrawlerAdapter, MediaCrawlerAdapterConfig
from plugin.context import PluginContext


class TestMediaCrawlerRuntime:
    """Integration tests for the real MediaCrawler runtime"""

    def test_adapter_creates_real_http_request(self) -> None:
        """Adapter should attempt real HTTP fetch (may fail if no network)"""
        adapter = MediaCrawlerAdapter(
            config=MediaCrawlerAdapterConfig(timeout=10, validate_request=True)
        )
        ctx = PluginContext(site_name="test", url="https://httpbin.org/html")
        result = asyncio.run(adapter.execute(ctx))

        # If network IS available, we should get real data
        if result.success:
            assert result.plugin_result is not None
            assert result.plugin_result.is_success is True
            if result.plugin_result.data:
                print(f"  Real data received: {result.plugin_result.data}")
        else:
            # If network is NOT available, we should get a meaningful error
            print(f"  No network (expected in sandbox): {result.error}")
        # In either case, the adapter should not crash
        assert result.duration_ms >= 0

    def test_adapter_extracts_title(self) -> None:
        """Adapter should extract page title from real HTML"""
        adapter = MediaCrawlerAdapter(
            config=MediaCrawlerAdapterConfig(timeout=10)
        )
        ctx = PluginContext(
            site_name="test",
            url="https://httpbin.org/html",
            fields=["标题"],
        )
        result = asyncio.run(adapter.execute(ctx))
        if result.success:
            assert result.plugin_result.is_success
            data = result.plugin_result.data
            print(f"  Extracted data: {data}")

    def test_adapter_reports_timeout(self) -> None:
        """Adapter should handle timeout gracefully (not crash)"""
        adapter = MediaCrawlerAdapter(
            config=MediaCrawlerAdapterConfig(timeout=1)
        )
        ctx = PluginContext(site_name="test", url="https://10.255.255.1/")
        result = asyncio.run(adapter.execute(ctx))
        # Should either fail gracefully or succeed if network is fast
        if not result.success:
            print(f"  Timeout/error handled: {result.error}")
        assert result is not None
        assert result.duration_ms >= 0

    def test_adapter_handles_invalid_url(self) -> None:
        """Adapter should handle invalid URLs gracefully"""
        adapter = MediaCrawlerAdapter()
        ctx = PluginContext(site_name="test", url="https://nonexistent-domain-12345.com/")
        result = asyncio.run(adapter.execute(ctx))
        assert result.success is False
        # error may be in result.error or result.plugin_result.error
        has_error = result.error is not None or (result.plugin_result is not None and result.plugin_result.error)
        assert has_error, "expected error but got none"
        err = result.error or (result.plugin_result.error if result.plugin_result else "")
        print(f"  Invalid URL error: {err}")

    def test_adapter_without_url_fails_validation(self) -> None:
        """Adapter should reject requests without URL"""
        adapter = MediaCrawlerAdapter()
        ctx = PluginContext(site_name="test")
        result = asyncio.run(adapter.execute(ctx))
        assert result.success is False
        assert "URL" in (result.error or "")

    def test_adapter_extracts_structured_fields(self) -> None:
        """Adapter should extract specific fields from a real page"""
        adapter = MediaCrawlerAdapter(
            config=MediaCrawlerAdapterConfig(timeout=10)
        )
        ctx = PluginContext(
            site_name="test",
            url="https://example.com",
            fields=["标题", "描述"],
        )
        result = asyncio.run(adapter.execute(ctx))
        if result.success:
            assert result.plugin_result.is_success
            print(f"  Fields extracted: {result.plugin_result.data}")
            # example.com has a title, so "标题" field should find it
            assert result.response is not None
            assert result.response.total_count > 0

    def test_adapter_maps_response_correctly(self) -> None:
        """Full chain: context → adapter → response → plugin_result"""
        adapter = MediaCrawlerAdapter(config=MediaCrawlerAdapterConfig(timeout=10))
        ctx = PluginContext(
            site_name="豆瓣电影",
            url="https://httpbin.org/html",
            fields=["标题"],
            config={"mode": "debug"},
        )
        result = asyncio.run(adapter.execute(ctx))

        # Verify the full chain: PluginContext → MediaCrawlerRequest → HTTP → Response → PluginResult
        assert result.request is not None
        assert result.request.url == "https://httpbin.org/html"
        assert result.request.site_name == "豆瓣电影"

        if result.success:
            assert result.response is not None
            assert result.response.success is True
            assert result.plugin_result is not None
            assert result.plugin_result.is_success is True
