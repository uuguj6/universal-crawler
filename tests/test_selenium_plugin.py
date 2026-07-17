"""Tests for plugin/selenium/ — Selenium Plugin Adapter"""

import asyncio
import pytest

from plugin.context import PluginContext
from plugin.registry import PluginRegistry
from plugin.manager import PluginManager

from plugin.selenium import (
    SeleniumPlugin, SELENIUM_CAPABILITIES,
    SeleniumAdapter, SeleniumAdapterConfig,
    SeleniumMapper, SeleniumCapability, SeleniumFeatureSet, SeleniumCompatibility,
)
from plugin.selenium.mapper import SeleniumRequest, SeleniumResponse


class TestSeleniumCapability:
    def test_all(self) -> None:
        expected = {"browser_automation", "dom_access", "element_interaction",
                     "navigation", "screenshot", "session_management",
                     "javascript_execution", "frame_switching", "wait_mechanisms",
                     "cookie_management", "alert_handling", "mobile_emulation"}
        assert {c.value for c in SeleniumCapability} == expected


class TestSeleniumCompatibility:
    def test_default(self) -> None:
        c = SeleniumCompatibility.default()
        assert c.workflow_compatible is True
        assert c.understanding_compatible is True
        assert c.export_compatible is False


class TestSeleniumFeatureSet:
    def test_default(self) -> None:
        fs = SeleniumFeatureSet.default()
        assert fs.has(SeleniumCapability.BROWSER_AUTOMATION) is True
        assert fs.has(SeleniumCapability.SCREENSHOT) is False
        assert "chrome" in fs.supported_browsers


class TestSeleniumRequest:
    def test_default(self) -> None:
        assert SeleniumRequest().is_valid is False
        assert SeleniumRequest(url="https://t.com", site_name="t").is_valid is True


class TestSeleniumResponse:
    def test_ok(self) -> None:
        assert SeleniumResponse(success=True).to_plugin_result().is_success is True

    def test_failed(self) -> None:
        assert SeleniumResponse(success=False, error="err").to_plugin_result().is_failed is True


class TestSeleniumMapper:
    def test_context_to_request(self) -> None:
        m = SeleniumMapper()
        ctx = PluginContext(site_name="t", url="https://t.com",
                            config={"browser_name": "firefox", "headless": False})
        r = m.context_to_request(ctx)
        assert r.browser_name == "firefox"
        assert r.headless is False

    def test_validate(self) -> None:
        m = SeleniumMapper()
        assert len(asyncio.run(m.validate_request(SeleniumRequest()))) >= 1
        assert len(asyncio.run(m.validate_request(SeleniumRequest(url="https://t.com", site_name="t")))) == 0


class TestSeleniumAdapter:
    def test_default(self) -> None:
        a = SeleniumAdapter()
        assert a.mapper is not None

    def test_execute_valid(self) -> None:
        a = SeleniumAdapter()
        ctx = PluginContext(site_name="t", url="https://t.com")
        assert asyncio.run(a.execute(ctx)).success is True

    def test_execute_invalid(self) -> None:
        a = SeleniumAdapter()
        assert asyncio.run(a.execute(PluginContext(site_name="t"))).success is False


class TestSeleniumPlugin:
    def test_metadata(self) -> None:
        p = SeleniumPlugin()
        assert p.name == "selenium"
        assert p.has_capability("crawler") is True
        assert p.has_capability("exporter") is False

    def test_capabilities(self) -> None:
        assert SELENIUM_CAPABILITIES.count == 4

    def test_initialize_and_execute(self) -> None:
        p = SeleniumPlugin()
        asyncio.run(p.initialize())
        ctx = PluginContext(site_name="t", url="https://t.com")
        assert asyncio.run(p.execute(ctx)).is_success is True

    def test_via_plugin_sdk(self) -> None:
        registry = PluginRegistry()
        registry.register(SeleniumPlugin)
        mgr = PluginManager(registry=registry)
        ctx = PluginContext(site_name="t", url="https://t.com")
        assert asyncio.run(mgr.execute("selenium", ctx)).is_success is True
