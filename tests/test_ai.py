"""Tests for ai/ — AI Provider Framework"""

import asyncio
import pytest

from ai.models import (
    AIProviderCapability, CapabilitySet,
    ProviderRequest, ProviderResponse, ProviderUsage,
    ProviderStatus,
)
from ai.base import BaseProvider
from ai.registry import ProviderRegistry, create_default_registry
from ai.manager import ProviderManager, create_default_manager
from ai.validator import ProviderValidator


class TestAIProviderCapability:
    def test_all_capabilities(self) -> None:
        expected = {"vision", "text", "function_calling", "json_output",
                     "long_context", "streaming"}
        assert {c.value for c in AIProviderCapability} == expected

    def test_has_value(self) -> None:
        assert AIProviderCapability.has_value("vision") is True
        assert AIProviderCapability.has_value("unknown") is False


class TestCapabilitySet:
    def test_default(self) -> None:
        cs = CapabilitySet()
        assert cs.count == 0

    def test_add_and_check(self) -> None:
        cs = CapabilitySet()
        cs.add(AIProviderCapability.VISION)
        assert cs.has(AIProviderCapability.VISION) is True
        assert cs.has(AIProviderCapability.TEXT) is False


class TestProviderRequest:
    def test_default(self) -> None:
        r = ProviderRequest()
        assert r.is_valid is False

    def test_valid(self) -> None:
        r = ProviderRequest(user_prompt="Hello")
        assert r.is_valid is True


class TestProviderResponse:
    def test_ok(self) -> None:
        r = ProviderResponse.ok("response text")
        assert r.success is True
        assert bool(r) is True
        assert r.content == "response text"

    def test_failed(self) -> None:
        r = ProviderResponse.failed("error")
        assert r.success is False


class TestBaseProvider:
    def test_cannot_instantiate_directly(self) -> None:
        with pytest.raises(TypeError):
            BaseProvider()  # type: ignore

    def test_concrete_provider(self) -> None:
        class TestProvider(BaseProvider):
            name = "test_provider"
            model = "test-model"
            async def execute(self, request):
                return ProviderResponse.ok("ok")

        p = TestProvider()
        assert p.name == "test_provider"
        assert p.status == ProviderStatus.UNAVAILABLE
        asyncio.run(p.initialize())
        assert p.status == ProviderStatus.READY
        assert p.is_ready is True
        assert p.has_capability("vision") is False

    def test_lifecycle(self) -> None:
        class LP(BaseProvider):
            name = "lifecycle"
            async def execute(self, request):
                return ProviderResponse.ok("ok")

        p = LP()
        asyncio.run(p.initialize())
        assert p.is_ready is True
        assert asyncio.run(p.health_check()) is True
        assert asyncio.run(p.validate()) is True
        asyncio.run(p.shutdown())
        assert p.is_ready is False


class TestProviderRegistry:
    def test_empty(self) -> None:
        r = ProviderRegistry()
        assert r.count == 0

    def test_register(self) -> None:
        class TP(BaseProvider):
            name = "test"
            async def execute(self, request):
                return ProviderResponse.ok("ok")
        r = ProviderRegistry()
        r.register(TP)
        assert r.count == 1
        assert r.has("test") is True

    def test_register_duplicate_raises(self) -> None:
        class TP(BaseProvider):
            name = "dup"
            async def execute(self, request):
                return ProviderResponse.ok("ok")
        r = ProviderRegistry()
        r.register(TP)
        with pytest.raises(ValueError):
            r.register(TP)

    def test_get_not_found(self) -> None:
        r = ProviderRegistry()
        assert r.get("none") is None


class TestProviderManager:
    def test_create_default(self) -> None:
        m = create_default_manager()
        assert m.registry.count == 0

    def test_execute_unregistered(self) -> None:
        m = create_default_manager()
        r = asyncio.run(m.execute("none", ProviderRequest(user_prompt="hi")))
        assert r.success is False

    def test_execute_registered(self) -> None:
        class EchoProvider(BaseProvider):
            name = "echo"
            async def execute(self, request):
                return ProviderResponse.ok(f"echo: {request.user_prompt}")

        registry = ProviderRegistry()
        registry.register(EchoProvider)
        m = ProviderManager(registry=registry)
        r = asyncio.run(m.execute("echo", ProviderRequest(user_prompt="hello")))
        assert r.success is True
        assert r.content == "echo: hello"

    def test_shutdown_all(self) -> None:
        class SP(BaseProvider):
            name = "sp"
            async def execute(self, request):
                return ProviderResponse.ok("ok")
        registry = ProviderRegistry()
        registry.register(SP)
        m = ProviderManager(registry=registry)
        asyncio.run(m.get_provider("sp"))
        assert len(m._instances) == 1
        asyncio.run(m.shutdown_all())
        assert len(m._instances) == 0


class TestProviderValidator:
    def test_valid(self) -> None:
        v = ProviderValidator()
        r = ProviderRequest(user_prompt="hi", max_tokens=100, temperature=0.5)
        report = v.validate(r)
        assert report.is_valid is True

    def test_empty_prompt(self) -> None:
        v = ProviderValidator()
        report = v.validate(ProviderRequest())
        assert report.is_valid is False

    def test_invalid_max_tokens(self) -> None:
        v = ProviderValidator()
        r = ProviderRequest(user_prompt="hi", max_tokens=0)
        report = v.validate(r)
        assert report.is_valid is False

    def test_invalid_temperature(self) -> None:
        v = ProviderValidator()
        r = ProviderRequest(user_prompt="hi", temperature=3.0)
        report = v.validate(r)
        assert report.is_valid is False
