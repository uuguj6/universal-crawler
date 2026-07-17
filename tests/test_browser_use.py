"""Tests for plugin/browser_use/ — Browser Use Plugin Adapter"""

import asyncio
import pytest

from plugin.context import PluginContext
from plugin.registry import PluginRegistry
from plugin.manager import PluginManager

from plugin.browser_use import (
    BrowserUsePlugin, BROWSER_USE_CAPABILITIES,
    BrowserUseAdapter, BrowserUseAdapterConfig,
    BrowserUseMapper, BrowserUseCapability, BrowserUseFeatureSet, BrowserCompatibility,
)
from plugin.browser_use.mapper import BrowserUseRequest, BrowserUseResponse


class TestBrowserUseCapability:
    def test_all(self) -> None:
        expected = {"browser_automation", "navigation", "interaction",
                     "screenshot", "dom_access", "session_management",
                     "javascript_execution", "network_control",
                     "cookie_management", "form_filling"}
        assert {c.value for c in BrowserUseCapability} == expected


class TestBrowserCompatibility:
    def test_default(self) -> None:
        c = BrowserCompatibility.default()
        assert c.workflow_compatible is True
        assert c.understanding_compatible is True
        assert c.export_compatible is False


class TestBrowserUseFeatureSet:
    def test_default(self) -> None:
        fs = BrowserUseFeatureSet.default()
        assert fs.has(BrowserUseCapability.BROWSER_AUTOMATION) is True
        assert fs.has(BrowserUseCapability.SCREENSHOT) is False


class TestBrowserUseRequest:
    def test_default(self) -> None:
        r = BrowserUseRequest()
        assert r.is_valid is False

    def test_valid_url(self) -> None:
        r = BrowserUseRequest(url="https://t.com", site_name="test")
        assert r.is_valid is True

    def test_valid_actions(self) -> None:
        r = BrowserUseRequest(actions=["navigate"], site_name="test")
        assert r.is_valid is True


class TestBrowserUseResponse:
    def test_ok(self) -> None:
        r = BrowserUseResponse(success=True)
        assert r.to_plugin_result().is_success is True

    def test_failed(self) -> None:
        assert BrowserUseResponse(success=False, error="err").to_plugin_result().is_failed is True


class TestBrowserUseMapper:
    def test_context_to_request(self) -> None:
        m = BrowserUseMapper()
        ctx = PluginContext(site_name="t", url="https://t.com",
                            config={"screenshot": True, "headless": False})
        r = m.context_to_request(ctx)
        assert r.screenshot is True
        assert r.headless is False

    def test_validate(self) -> None:
        m = BrowserUseMapper()
        assert len(asyncio.run(m.validate_request(BrowserUseRequest()))) >= 1
        assert len(asyncio.run(m.validate_request(BrowserUseRequest(url="https://t.com", site_name="t")))) == 0


class TestBrowserUseAdapter:
    def test_default(self) -> None:
        a = BrowserUseAdapter()
        assert a.mapper is not None

    def test_execute_valid(self) -> None:
        a = BrowserUseAdapter()
        ctx = PluginContext(site_name="t", url="https://t.com")
        r = asyncio.run(a.execute(ctx))
        assert r.success is True

    def test_execute_invalid(self) -> None:
        a = BrowserUseAdapter()
        assert asyncio.run(a.execute(PluginContext(site_name="t"))).success is False


class TestBrowserUsePlugin:
    def test_metadata(self) -> None:
        p = BrowserUsePlugin()
        assert p.name == "browser_use"
        assert p.has_capability("crawler") is True
        assert p.has_capability("analyzer") is True
        assert p.has_capability("exporter") is False

    def test_capabilities(self) -> None:
        assert BROWSER_USE_CAPABILITIES.count == 3

    def test_initialize_and_execute(self) -> None:
        p = BrowserUsePlugin()
        asyncio.run(p.initialize())
        ctx = PluginContext(site_name="t", url="https://t.com")
        r = asyncio.run(p.execute(ctx))
        assert r.is_success is True

    def test_via_plugin_sdk(self) -> None:
        registry = PluginRegistry()
        registry.register(BrowserUsePlugin)
        mgr = PluginManager(registry=registry)
        ctx = PluginContext(site_name="t", url="https://t.com")
        r = asyncio.run(mgr.execute("browser_use", ctx))
        assert r.is_success is True
