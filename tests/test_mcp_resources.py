"""Tests for mcp/resources/ — MCP Resource Framework"""

import asyncio
import pytest

from mcp.resources.models import (
    ResourceCapability, ResourceMetadata,
    ResourceRequest, ResourceResponse, ResourceResult,
)
from mcp.resources.base import BaseResource
from mcp.resources.registry import ResourceRegistry, create_default_registry
from mcp.resources.manager import ResourceManager
from mcp.resources.validator import ResourceValidator


class TestResourceCapability:
    def test_all(self) -> None:
        expected = {"project", "site_config", "session", "workflow",
                     "plugin", "preview", "export", "task"}
        assert {c.value for c in ResourceCapability} == expected


class TestResourceMetadata:
    def test_default(self) -> None:
        m = ResourceMetadata()
        assert m.is_valid is False

    def test_valid(self) -> None:
        m = ResourceMetadata(name="sites", uri_pattern="site://{name}")
        assert m.is_valid is True


class TestResourceRequest:
    def test_default(self) -> None:
        r = ResourceRequest()
        assert r.is_valid is False

    def test_valid(self) -> None:
        r = ResourceRequest(uri="site://taobao")
        assert r.is_valid is True


class TestResourceResult:
    def test_ok(self) -> None:
        r = ResourceResult.ok(resource_name="sites", data={"name": "taobao"})
        assert r.success is True
        assert bool(r) is True

    def test_failed(self) -> None:
        r = ResourceResult.failed("not found", resource_name="sites")
        assert r.success is False


class TestBaseResource:
    def test_concrete(self) -> None:
        class SiteResource(BaseResource):
            metadata = ResourceMetadata(name="sites", uri_pattern="site://{name}",
                                         capability=ResourceCapability.PROJECT)
            async def read(self, request):
                return ResourceResult.ok(resource_name=self.name, data={"uri": request.uri})

        r = SiteResource()
        assert r.name == "sites"
        assert r.capability == ResourceCapability.PROJECT
        assert r.uri_pattern == "site://{name}"

        req = ResourceRequest(uri="site://taobao")
        result = asyncio.run(r.read(req))
        assert result.data["uri"] == "site://taobao"


class TestResourceRegistry:
    def test_register(self) -> None:
        class R(BaseResource):
            metadata = ResourceMetadata(name="test", uri_pattern="test://{id}")
            async def read(self, request):
                return ResourceResult.ok()

        reg = ResourceRegistry()
        reg.register(R)
        assert reg.count == 1
        assert reg.has("test") is True

    def test_list_by_capability(self) -> None:
        class PR(BaseResource):
            metadata = ResourceMetadata(name="p", uri_pattern="proj://{id}",
                                          capability=ResourceCapability.PROJECT)
            async def read(self, request):
                return ResourceResult.ok()
        class SR(BaseResource):
            metadata = ResourceMetadata(name="s", uri_pattern="session://{id}",
                                          capability=ResourceCapability.SESSION)
            async def read(self, request):
                return ResourceResult.ok()

        reg = ResourceRegistry()
        reg.register(PR)
        reg.register(SR)
        assert len(reg.list_by_capability(ResourceCapability.PROJECT)) == 1


class TestResourceManager:
    def test_execute(self) -> None:
        class SiteConfig(BaseResource):
            metadata = ResourceMetadata(name="config", uri_pattern="config://{site}")
            async def read(self, request):
                return ResourceResult.ok(resource_name=self.name, data={"config": "ok"})

        reg = ResourceRegistry()
        reg.register(SiteConfig)
        m = ResourceManager(registry=reg)
        result = asyncio.run(m.read("config"))
        assert result.success is True


class TestResourceValidator:
    def test_valid_metadata(self) -> None:
        v = ResourceValidator()
        m = ResourceMetadata(name="test", uri_pattern="test://{id}",
                              capability=ResourceCapability.PROJECT)
        assert v.validate_metadata(m).is_valid is True

    def test_empty_uri(self) -> None:
        v = ResourceValidator()
        assert v.validate_request(ResourceRequest()).is_valid is False
