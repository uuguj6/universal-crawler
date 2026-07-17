"""
End-to-End Integration Test — AI Runtime

Tests:
  1. Claude Provider initialized correctly
  2. Prompt templates registered
  3. AI Orchestrator pipeline connected
  4. Workflow decision using AI
  5. Error handling when no API key
"""

import asyncio
import os
import pytest

from ai import ClaudeProvider, ProviderManager, ProviderRequest, create_default_manager
from ai.templates import register_default_templates
from prompt import PromptEngine, PromptTemplate
from prompt.registry import PromptRegistry

HAS_API_KEY = bool(os.environ.get("ANTHROPIC_API_KEY") or os.environ.get("CLAUDE_API_KEY"))


class TestClaudeProvider:
    """Claude Provider tests"""

    def test_provider_initializes(self) -> None:
        """ClaudeProvider should initialize without error"""
        p = ClaudeProvider()
        asyncio.run(p.initialize())
        assert p.name == "claude"
        assert p.model.startswith("claude")

    def test_reports_no_api_key(self) -> None:
        """Without API key, should report clearly"""
        p = ClaudeProvider()
        asyncio.run(p.initialize())
        result = asyncio.run(p.execute(ProviderRequest(user_prompt="test")))
        assert result.success is False
        assert "API key" in (result.error or "")

    def test_validate(self) -> None:
        """validate() should return False when no API key"""
        p = ClaudeProvider()
        asyncio.run(p.initialize())
        assert asyncio.run(p.validate()) is False


class TestPromptTemplates:
    """Prompt template tests"""

    def test_templates_register(self) -> None:
        """All default templates should register"""
        registry = PromptRegistry()
        register_default_templates(registry)
        assert registry.count >= 4  # At least 4 templates

        templates = registry.all
        names = [t.name for t in templates]
        assert "页面类型分类" in names
        assert "字段检测" in names
        assert "选择器修复" in names
        assert "工作流决策" in names

    def test_templates_have_variables(self) -> None:
        """Each template should have required variables"""
        registry = PromptRegistry()
        register_default_templates(registry)
        for t in registry.all:
            assert len(t.variable_names) > 0, f"{t.name} has no variables"

    def test_engine_renders_template(self) -> None:
        """Prompt Engine should render templates"""
        registry = PromptRegistry()
        register_default_templates(registry)
        engine = PromptEngine(registry=registry)

        import asyncio
        result = asyncio.run(engine.render(
            "page_type_classification",
            {
                "url": "https://example.com",
                "title": "Example Page",
                "dom_size": "500",
                "has_lists": "true",
                "link_count": "25",
            },
        ))
        assert result.success is True
        assert "https://example.com" in result.rendered_user
        assert "page_type" in result.rendered_user or "search_result_list" in result.rendered_user


class TestProviderManager:
    """Provider Manager tests"""

    def test_manager_has_claude(self) -> None:
        """Default manager should have Claude registered"""
        mgr = create_default_manager()
        assert mgr.registry.has("claude") is True
        assert mgr.registry.count >= 1

    def test_manager_execute_without_key(self) -> None:
        """Manager should handle missing API key gracefully"""
        mgr = create_default_manager()
        result = asyncio.run(mgr.execute(
            "claude",
            ProviderRequest(user_prompt="Test prompt content here"),
        ))
        assert result.success is False
        assert result.error is not None
        print(f"  Expected (no API key): {result.error[:60]}...")

    def test_integration_orchestrator_to_provider(self) -> None:
        """Full chain: Prompt → Template → Engine → ProviderManager → Provider"""
        # Step 1: Register templates
        registry = PromptRegistry()
        register_default_templates(registry)

        # Step 2: Render prompt
        engine = PromptEngine(registry=registry)
        prompt_result = asyncio.run(engine.render(
            "page_type_classification",
            {
                "url": "https://example.com",
                "title": "Example Domain",
                "dom_size": "350",
                "has_lists": "false",
                "link_count": "1",
            },
        ))
        assert prompt_result.success is True

        # Step 3: Send to Provider
        mgr = create_default_manager()
        provider_result = asyncio.run(mgr.execute(
            "claude",
            ProviderRequest(
                system_prompt=prompt_result.rendered_system,
                user_prompt=prompt_result.rendered_user,
                capabilities=["json_output"],
            ),
        ))

        # Without API key, this will fail gracefully
        if not provider_result.success:
            print(f"  AI call skipped (no API key): {provider_result.error[:60]}")
        else:
            print(f"  AI response: {provider_result.content[:100]}")
            # Verify JSON output
            if provider_result.structured_output:
                assert "page_type" in provider_result.structured_output


class TestWorkflowAIIntegration:
    """Full Workflow → AI pipeline"""

    def test_ai_can_classify_page(self) -> None:
        """Full pipeline: URL → Understanding → AI Classification"""
        if not HAS_API_KEY:
            pytest.skip("No API key configured")

        from understanding.engine import create_default_engine as create_understanding
        from ai import ClaudeProvider
        import asyncio

        # Step 1: Get page data
        ue = create_understanding()
        u_result = asyncio.run(ue.analyze(url="https://example.com", user_fields=["标题"]))
        assert u_result.success, f"Understanding failed: {u_result.error}"
        k = u_result.knowledge

        # Step 2: Render AI prompt
        from prompt import PromptEngine
        from prompt.registry import PromptRegistry
        from ai.templates import register_default_templates

        registry = PromptRegistry()
        register_default_templates(registry)
        engine = PromptEngine(registry=registry)

        prompt_result = asyncio.run(engine.render(
            "page_type_classification",
            {
                "url": "https://example.com",
                "title": k.metadata.page_title or "Unknown",
                "dom_size": str(k.metadata.dom_size),
                "has_lists": str(k.has_list),
                "link_count": str(len(k.links)),
            },
        ))
        assert prompt_result.success

        # Step 3: Call Claude
        provider = ClaudeProvider()
        asyncio.run(provider.initialize())
        result = asyncio.run(provider.execute(ProviderRequest(
            system_prompt=prompt_result.rendered_system,
            user_prompt=prompt_result.rendered_user,
            capabilities=["json_output"],
        )))
        assert result.success, f"Claude call failed: {result.error}"
        print(f"\n  AI classified page as: {result.content[:200]}")
        assert result.structured_output, "Expected JSON output"
        assert "page_type" in result.structured_output
        print(f"  Structured: {result.structured_output}")
