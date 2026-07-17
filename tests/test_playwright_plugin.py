"""Tests for plugin/playwright/ — Playwright Plugin Adapter"""

import asyncio
import pytest

from plugin.context import PluginContext
from plugin.registry import PluginRegistry
from plugin.manager import PluginManager

from plugin.playwright import (
    PlaywrightPlugin, PLAYWRIGHT_CAPABILITIES,
    PlaywrightAdapter, PlaywrightAdapterConfig,
    PlaywrightMapper, PlaywrightCapability, PlaywrightFeatureSet,
)
from plugin.playwright.mapper import PlaywrightRequest, PlaywrightResponse


class TestPlaywrightCapability:
    def test_all(self) -> None:
        expected = {"browser_launch", "page_navigation", "dom_extraction",
                     "screenshot", "pdf_generation", "network_interception",
                     "cookie_management", "evaluate_script", "form_interaction",
                     "wait_strategy", "multi_page", "trace_viewer"}
        assert {c.value for c in PlaywrightCapability} == expected


class TestPlaywrightFeatureSet:
    def test_default(self) -> None:
        fs = PlaywrightFeatureSet.default()
        assert fs.has(PlaywrightCapability.BROWSER_LAUNCH) is True
        assert fs.has(PlaywrightCapability.PDF_GENERATION) is False
        assert "chromium" in fs.supported_browsers


class TestPlaywrightRequest:
    def test_default(self) -> None:
        r = PlaywrightRequest()
        assert r.is_valid is False

    def test_valid(self) -> None:
        r = PlaywrightRequest(url="https://t.com", site_name="t")
        assert r.is_valid is True


class TestPlaywrightResponse:
    def test_ok(self) -> None:
        assert PlaywrightResponse(success=True).to_plugin_result().is_success is True

    def test_failed(self) -> None:
        assert PlaywrightResponse(success=False, error="err").to_plugin_result().is_failed is True


class TestPlaywrightMapper:
    def test_context_to_request(self) -> None:
        m = PlaywrightMapper()
        ctx = PluginContext(site_name="t", url="https://t.com",
                            config={"browser_type": "firefox", "screenshot": True})
        r = m.context_to_request(ctx)
        assert r.browser_type == "firefox"
        assert r.screenshot is True

    def test_validate(self) -> None:
        m = PlaywrightMapper()
        assert len(asyncio.run(m.validate_request(PlaywrightRequest()))) >= 1
        assert len(asyncio.run(m.validate_request(PlaywrightRequest(url="https://t.com", site_name="t")))) == 0


class TestPlaywrightAdapter:
    def test_default(self) -> None:
        a = PlaywrightAdapter()
        assert a.mapper is not None

    def test_execute_valid(self) -> None:
        a = PlaywrightAdapter()
        ctx = PluginContext(site_name="t", url="https://t.com")
        assert asyncio.run(a.execute(ctx)).success is True

    def test_execute_invalid(self) -> None:
        a = PlaywrightAdapter()
        assert asyncio.run(a.execute(PluginContext(site_name="t"))).success is False


class TestPlaywrightPlugin:
    def test_metadata(self) -> None:
        p = PlaywrightPlugin()
        assert p.name == "playwright"
        assert p.has_capability("crawler") is True
        assert p.has_capability("exporter") is False

    def test_capabilities(self) -> None:
        assert PLAYWRIGHT_CAPABILITIES.count == 5

    def test_initialize_and_execute(self) -> None:
        p = PlaywrightPlugin()
        asyncio.run(p.initialize())
        ctx = PluginContext(site_name="t", url="https://t.com")
        assert asyncio.run(p.execute(ctx)).is_success is True

    def test_via_plugin_sdk(self) -> None:
        registry = PluginRegistry()
        registry.register(PlaywrightPlugin)
        mgr = PluginManager(registry=registry)
        ctx = PluginContext(site_name="t", url="https://t.com")
        assert asyncio.run(mgr.execute("playwright", ctx)).is_success is True
