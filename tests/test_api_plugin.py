"""Tests for plugin/api/ — API Plugin Foundation"""

import asyncio
import pytest

from plugin.api.models import (
    APICapability, APICapabilitySet,
    APIRequest, APIResponse, APIResult,
    APIAuth, APIProtocol,
)
from plugin.api.base import BaseAPIPlugin
from plugin.api.registry import APIRegistry, create_default_registry
from plugin.api.adapter import APIAdapter
from plugin.context import PluginContext


class TestAPIProtocol:
    def test_all(self) -> None:
        expected = {"rest", "graphql", "websocket", "grpc"}
        assert {p.value for p in APIProtocol} == expected


class TestAPICapability:
    def test_all(self) -> None:
        expected = {"rest", "graphql", "websocket", "oauth2", "api_key",
                     "pagination", "rate_limit", "batch_request", "retry", "caching"}
        assert {c.value for c in APICapability} == expected

    def test_has_value(self) -> None:
        assert APICapability.has_value("rest") is True
        assert APICapability.has_value("unknown") is False


class TestAPICapabilitySet:
    def test_add_and_check(self) -> None:
        cs = APICapabilitySet()
        cs.add(APICapability.REST)
        assert cs.has(APICapability.REST) is True
        assert cs.count == 1


class TestAPIRequest:
    def test_default(self) -> None:
        r = APIRequest()
        assert r.is_valid is False
        assert r.method == "GET"

    def test_valid(self) -> None:
        r = APIRequest(url="https://api.test.com/v1", method="POST")
        assert r.is_valid is True


class TestAPIResponse:
    def test_success(self) -> None:
        r = APIResponse(status_code=200, body={"key": "val"})
        assert r.is_success is True
        assert r.is_error is False

    def test_error(self) -> None:
        r = APIResponse(status_code=404, error="Not found")
        assert r.is_success is False
        assert r.is_error is True


class TestAPIResult:
    def test_ok(self) -> None:
        r = APIResult.ok(data=[1, 2, 3], records=3)
        assert r.success is True
        assert bool(r) is True
        assert r.records_count == 3

    def test_failed(self) -> None:
        r = APIResult.failed("error", status_code=500)
        assert r.success is False
        assert r.status_code == 500


class TestBaseAPIPlugin:
    def test_concrete_plugin(self) -> None:
        class TestAPI(BaseAPIPlugin):
            name = "test_api"
            base_url = "https://api.test.com"

            async def execute(self, request):
                return APIResult.ok(data={"echo": request.url})

        p = TestAPI()
        assert p.name == "test_api"
        assert p.has_capability("rest") is False
        asyncio.run(p.initialize())
        result = asyncio.run(p.execute(APIRequest(url="https://api.test.com/ping")))
        assert result.success is True
        assert result.data["echo"] == "https://api.test.com/ping"

    def test_parse_response(self) -> None:
        class TestAPI(BaseAPIPlugin):
            name = "parser_test"
            async def execute(self, request):
                return APIResult.ok()

        p = TestAPI()
        ok_resp = APIResponse(status_code=200, body="ok")
        assert asyncio.run(p.parse_response(ok_resp)).success is True

        err_resp = APIResponse(status_code=500, error="server error")
        assert asyncio.run(p.parse_response(err_resp)).success is False


class TestAPIRegistry:
    def test_register(self) -> None:
        class TestPlugin(BaseAPIPlugin):
            name = "test_plugin"
            async def execute(self, request):
                return APIResult.ok()

        r = APIRegistry()
        r.register(TestPlugin)
        assert r.count == 1
        assert r.has("test_plugin") is True

    def test_list_by_capability(self) -> None:
        class P1(BaseAPIPlugin):
            name = "p1"
            capabilities = APICapabilitySet({APICapability.REST})
            async def execute(self, request):
                return APIResult.ok()
        class P2(BaseAPIPlugin):
            name = "p2"
            capabilities = APICapabilitySet({APICapability.GRAPHQL})
            async def execute(self, request):
                return APIResult.ok()

        r = APIRegistry()
        r.register(P1)
        r.register(P2)
        assert len(r.list_by_capability(APICapability.REST)) == 1
        assert len(r.list_by_capability(APICapability.GRAPHQL)) == 1


class TestAPIAdapter:
    def test_adapter_wraps_api_plugin(self) -> None:
        class TestAPI(BaseAPIPlugin):
            name = "weather_api"
            async def execute(self, request):
                return APIResult.ok(data={"temp": 25})

        api_plugin = TestAPI()
        adapter = APIAdapter(api_plugin)
        assert "api_weather_api" in adapter.metadata.name
        asyncio.run(adapter.initialize())
        ctx = PluginContext(site_name="test", url="https://api.weather.com",
                            config={"method": "GET"})
        result = asyncio.run(adapter.execute(ctx))
        assert result.is_success is True

    def test_adapter_failed_result(self) -> None:
        class FailingAPI(BaseAPIPlugin):
            name = "fail_api"
            async def execute(self, request):
                return APIResult.failed("timeout", status_code=504)

        adapter = APIAdapter(FailingAPI())
        asyncio.run(adapter.initialize())
        ctx = PluginContext(site_name="test", url="https://api.test.com")
        result = asyncio.run(adapter.execute(ctx))
        assert result.is_failed is True
