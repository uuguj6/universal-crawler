"""Tests for plugin/marketplace/ — Plugin Marketplace Framework"""

import asyncio
import pytest

from plugin.marketplace.models import (
    PluginManifest, DependencySpec, DependencySet,
    DiscoveryResult, DiscoverySource,
)
from plugin.marketplace.discovery import PluginDiscovery
from plugin.marketplace.validator import MarketplaceValidator
from plugin.marketplace.manager import MarketplaceManager, create_default_manager


class TestDiscoverySource:
    def test_all(self) -> None:
        expected = {"local", "github", "private_repo", "enterprise", "zip", "mcp"}
        assert {s.value for s in DiscoverySource} == expected


class TestDependencySpec:
    def test_default(self) -> None:
        d = DependencySpec()
        assert d.name == ""
        assert d.optional is False


class TestDependencySet:
    def test_add(self) -> None:
        ds = DependencySet()
        ds.add(DependencySpec(name="base_crawler"))
        ds.add(DependencySpec(name="image_parser", optional=True))
        assert ds.count == 2
        assert len(ds.required) == 1
        assert len(ds.optional) == 1


class TestPluginManifest:
    def test_default(self) -> None:
        m = PluginManifest()
        assert m.name == ""
        assert m.version == "1.0.0"

    def test_full(self) -> None:
        m = PluginManifest(
            name="taobao_crawler",
            version="2.0.0",
            author="community",
            description="淘宝商品采集",
            entry_point="plugins.taobao:TaobaoPlugin",
            capabilities=["crawler", "parser"],
        )
        assert m.to_dict()["name"] == "taobao_crawler"
        assert "crawler" in m.capabilities

    def test_from_dict(self) -> None:
        data = {
            "name": "test_plugin",
            "version": "1.5.0",
            "author": "me",
            "dependencies": [{"name": "core_lib", "version": "1.0"}],
        }
        m = PluginManifest.from_dict(data)
        assert m.name == "test_plugin"
        assert m.dependencies.count == 1

    def test_to_dict(self) -> None:
        m = PluginManifest(name="p", version="1.0", author="a")
        d = m.to_dict()
        assert d["name"] == "p"
        assert d["version"] == "1.0"


class TestDiscoveryResult:
    def test_ok(self) -> None:
        r = DiscoveryResult.ok(manifests=[PluginManifest(name="p1")])
        assert r.success is True
        assert bool(r) is True
        assert len(r.manifests) == 1

    def test_failed(self) -> None:
        r = DiscoveryResult.failed("no plugins found")
        assert r.success is False


class TestPluginDiscovery:
    def test_discover_local(self) -> None:
        d = PluginDiscovery()
        r = asyncio.run(d.discover_local())
        assert r.success is True

    def test_search_empty(self) -> None:
        d = PluginDiscovery()
        r = asyncio.run(d.search("taobao"))
        assert r.success is True

    def test_get_by_name(self) -> None:
        d = PluginDiscovery()
        r = asyncio.run(d.get_by_name("nonexistent"))
        assert r is None


class TestMarketplaceValidator:
    def test_valid_manifest(self) -> None:
        v = MarketplaceValidator()
        m = PluginManifest(name="test", version="1.0", entry_point="x:y", author="me")
        assert v.validate_manifest(m).is_valid is True

    def test_missing_name(self) -> None:
        v = MarketplaceValidator()
        m = PluginManifest(version="1.0")
        assert v.validate_manifest(m).is_valid is False

    def test_compatibility(self) -> None:
        v = MarketplaceValidator()
        m = PluginManifest(name="t", version="1.0", compatible_min="3.0.0")
        report = v.validate_compatibility(m, system_version="2.0.0")
        assert report.is_valid is False


class TestMarketplaceManager:
    def test_create_default(self) -> None:
        m = create_default_manager()
        assert m.discovery is not None
        assert m.validator is not None

    def test_discover(self) -> None:
        m = MarketplaceManager()
        r = asyncio.run(m.discover())
        assert r.success is True

    def test_search(self) -> None:
        m = MarketplaceManager()
        r = asyncio.run(m.search("test"))
        assert r.success is True

    def test_install_stub(self) -> None:
        m = MarketplaceManager()
        r = asyncio.run(m.install("test"))
        assert r.success is False
        assert "尚未实现" in r.errors[0]

    def test_validate_manifest(self) -> None:
        m = MarketplaceManager()
        manifest = PluginManifest(name="test", version="1.0", entry_point="x:y", author="me")
        assert asyncio.run(m.validate(manifest)) is True
