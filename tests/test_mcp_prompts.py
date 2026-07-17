"""Tests for mcp/prompts/ — MCP Prompt Framework"""

import asyncio
import pytest

from mcp.prompts.models import (
    PromptCapability, PromptMetadata, PromptVariable,
    PromptRequest, PromptResponse, PromptResult,
)
from mcp.prompts.base import BasePrompt
from mcp.prompts.registry import PromptRegistry, create_default_registry
from mcp.prompts.manager import PromptManager
from mcp.prompts.validator import PromptValidator


class TestPromptCapability:
    def test_all(self) -> None:
        expected = {"workflow", "selector", "page_understanding",
                     "decision", "recovery", "export", "plugin"}
        assert {c.value for c in PromptCapability} == expected


class TestPromptVariable:
    def test_default(self) -> None:
        v = PromptVariable()
        assert v.name == ""
        assert v.required is True


class TestPromptMetadata:
    def test_default(self) -> None:
        m = PromptMetadata()
        assert m.is_valid is False

    def test_valid(self) -> None:
        m = PromptMetadata(name="analyze", capability=PromptCapability.PAGE_UNDERSTANDING)
        assert m.is_valid is True


class TestPromptRequest:
    def test_default(self) -> None:
        r = PromptRequest()
        assert r.is_valid is False

    def test_valid(self) -> None:
        r = PromptRequest(prompt_name="analyze")
        assert r.is_valid is True


class TestPromptResult:
    def test_ok(self) -> None:
        r = PromptResult.ok(prompt_name="analyze", rendered="Analyze {{url}}")
        assert r.success is True
        assert r.rendered == "Analyze {{url}}"

    def test_failed(self) -> None:
        r = PromptResult.failed("not found", prompt_name="analyze")
        assert r.success is False


class TestBasePrompt:
    def test_concrete(self) -> None:
        class AnalyzePrompt(BasePrompt):
            metadata = PromptMetadata(
                name="analyze", capability=PromptCapability.PAGE_UNDERSTANDING,
                variables=[PromptVariable(name="url")],
            )
            async def render(self, request):
                return PromptResult.ok(
                    prompt_name=self.name,
                    rendered=f"Analyze: {request.arguments.get('url')}",
                )

        p = AnalyzePrompt()
        assert p.name == "analyze"
        assert p.capability == PromptCapability.PAGE_UNDERSTANDING

        result = asyncio.run(p.render(PromptRequest(
            prompt_name="analyze", arguments={"url": "https://test.com"},
        )))
        assert result.rendered == "Analyze: https://test.com"


class TestPromptRegistry:
    def test_register(self) -> None:
        class P(BasePrompt):
            metadata = PromptMetadata(name="test_prompt")
            async def render(self, request):
                return PromptResult.ok()

        r = PromptRegistry()
        r.register(P)
        assert r.count == 1
        assert r.has("test_prompt") is True

    def test_list_by_capability(self) -> None:
        class WP(BasePrompt):
            metadata = PromptMetadata(name="wf", capability=PromptCapability.WORKFLOW)
            async def render(self, request):
                return PromptResult.ok()
        class SP(BasePrompt):
            metadata = PromptMetadata(name="sel", capability=PromptCapability.SELECTOR)
            async def render(self, request):
                return PromptResult.ok()

        r = PromptRegistry()
        r.register(WP)
        r.register(SP)
        assert len(r.list_by_capability(PromptCapability.WORKFLOW)) == 1


class TestPromptManager:
    def test_execute(self) -> None:
        class EchoPrompt(BasePrompt):
            metadata = PromptMetadata(name="echo")
            async def render(self, request):
                return PromptResult.ok(prompt_name=self.name,
                                        rendered=f"Echo: {request.arguments.get('msg')}")

        r = PromptRegistry()
        r.register(EchoPrompt)
        m = PromptManager(registry=r)
        result = asyncio.run(m.render("echo", {"msg": "hello"}))
        assert result.success is True
        assert result.rendered == "Echo: hello"


class TestPromptValidator:
    def test_valid_metadata(self) -> None:
        v = PromptValidator()
        m = PromptMetadata(name="test", capability=PromptCapability.DECISION)
        assert v.validate_metadata(m).is_valid is True

    def test_empty_name(self) -> None:
        v = PromptValidator()
        assert v.validate_metadata(PromptMetadata()).is_valid is False
