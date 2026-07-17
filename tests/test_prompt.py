"""Tests for prompt/ — Prompt Engine Framework"""

import asyncio
import pytest

from prompt.models import (
    PromptCategory, PromptVariable, PromptTemplate,
    PromptRequest, PromptResponse, PromptTemplateVersion,
)
from prompt.renderer import PromptRenderer
from prompt.registry import PromptRegistry, create_default_registry
from prompt.validator import PromptValidator
from prompt.engine import PromptEngine, create_default_prompt_engine


class TestPromptCategory:
    def test_all_categories(self) -> None:
        expected = {"page_understanding", "selector_generation", "selector_repair",
                     "workflow_decision", "error_recovery", "export_assistant"}
        assert {c.value for c in PromptCategory} == expected

    def test_has_value(self) -> None:
        assert PromptCategory.has_value("page_understanding") is True
        assert PromptCategory.has_value("unknown") is False


class TestPromptVariable:
    def test_default(self) -> None:
        v = PromptVariable()
        assert v.name == ""
        assert v.required is True


class TestPromptTemplate:
    def test_default(self) -> None:
        t = PromptTemplate()
        assert t.template_id == ""
        assert t.variable_names == []

    def test_with_variables(self) -> None:
        t = PromptTemplate(
            template_id="page_understand_v1",
            name="页面理解",
            category=PromptCategory.PAGE_UNDERSTANDING,
            system_template="You are a web analyzer.",
            user_template="Analyze {{url}} and find {{fields}}",
            variables=[
                PromptVariable(name="url", description="目标URL"),
                PromptVariable(name="fields", description="字段列表"),
            ],
        )
        assert t.variable_names == ["url", "fields"]
        assert t.required_variables == ["url", "fields"]
        assert t.has_variable("url") is True
        assert t.has_variable("none") is False


class TestPromptRenderer:
    def test_render_simple(self) -> None:
        renderer = PromptRenderer()
        t = PromptTemplate(
            template_id="test",
            name="test",
            user_template="Hello {{name}}!",
            variables=[PromptVariable(name="name")],
        )
        result = renderer.render(t, {"name": "World"})
        assert result.success is True
        assert result.rendered_user == "Hello World!"

    def test_render_missing_variable(self) -> None:
        renderer = PromptRenderer()
        t = PromptTemplate(
            template_id="test",
            name="test",
            user_template="{{a}} and {{b}}",
            variables=[PromptVariable(name="a"), PromptVariable(name="b", required=True)],
        )
        result = renderer.render(t, {"a": "1"})
        assert result.success is False
        assert "b" in result.missing_variables

    def test_render_system_and_user(self) -> None:
        renderer = PromptRenderer()
        t = PromptTemplate(
            template_id="test",
            name="test",
            system_template="Role: {{role}}",
            user_template="Task: {{task}}",
            variables=[PromptVariable(name="role"), PromptVariable(name="task")],
        )
        result = renderer.render(t, {"role": "analyst", "task": "analyze"})
        assert result.rendered_system == "Role: analyst"
        assert result.rendered_user == "Task: analyze"


class TestPromptRegistry:
    def test_empty(self) -> None:
        r = PromptRegistry()
        assert r.count == 0

    def test_register_and_get(self) -> None:
        r = PromptRegistry()
        t = PromptTemplate(template_id="t1", name="Test")
        r.register(t)
        assert r.count == 1
        assert r.has("t1") is True
        assert r.get("t1") is t

    def test_register_duplicate_raises(self) -> None:
        r = PromptRegistry()
        r.register(PromptTemplate(template_id="t1", name="A"))
        with pytest.raises(ValueError):
            r.register(PromptTemplate(template_id="t1", name="B"))

    def test_get_not_found(self) -> None:
        r = PromptRegistry()
        assert r.get("none") is None

    def test_get_or_fail(self) -> None:
        r = PromptRegistry()
        with pytest.raises(KeyError):
            r.get_or_fail("none")

    def test_list_by_category(self) -> None:
        r = PromptRegistry()
        r.register(PromptTemplate(template_id="t1", name="A", category=PromptCategory.PAGE_UNDERSTANDING))
        r.register(PromptTemplate(template_id="t2", name="B", category=PromptCategory.SELECTOR_GENERATION))
        assert len(r.list_by_category(PromptCategory.PAGE_UNDERSTANDING)) == 1

    def test_unregister(self) -> None:
        r = PromptRegistry()
        r.register(PromptTemplate(template_id="t1", name="A"))
        r.unregister("t1")
        assert r.count == 0

    def test_clear(self) -> None:
        r = PromptRegistry()
        r.register(PromptTemplate(template_id="t1", name="A"))
        r.register(PromptTemplate(template_id="t2", name="B"))
        r.clear()
        assert r.count == 0


class TestPromptValidator:
    def test_valid(self) -> None:
        v = PromptValidator()
        t = PromptTemplate(template_id="t1", name="test", user_template="hi")
        report = v.validate(t)
        assert report.is_valid is True

    def test_empty_id(self) -> None:
        v = PromptValidator()
        t = PromptTemplate(name="test", user_template="hi")
        report = v.validate(t)
        assert report.is_valid is False

    def test_empty_name(self) -> None:
        v = PromptValidator()
        t = PromptTemplate(template_id="t1", user_template="hi")
        report = v.validate(t)
        assert report.is_valid is False

    def test_no_template_text(self) -> None:
        v = PromptValidator()
        t = PromptTemplate(template_id="t1", name="test")
        report = v.validate(t)
        assert report.is_valid is False


class TestPromptEngine:
    def test_create_default(self) -> None:
        e = create_default_prompt_engine()
        assert e.registry is not None
        assert e.renderer is not None
        assert e.validator is not None

    def test_register_and_render(self) -> None:
        e = PromptEngine()
        t = PromptTemplate(
            template_id="hello",
            name="Hello",
            user_template="Hello {{name}}!",
            variables=[PromptVariable(name="name")],
        )
        e.register_template(t)
        result = asyncio.run(e.render("hello", {"name": "World"}))
        assert result.success is True
        assert result.rendered_user == "Hello World!"

    def test_render_not_found(self) -> None:
        e = PromptEngine()
        result = asyncio.run(e.render("nonexistent", {}))
        assert result.success is False

    def test_register_template(self) -> None:
        e = PromptEngine()
        t = PromptTemplate(template_id="t1", name="T1", user_template="test")
        e.register_template(t)
        assert e.registry.has("t1") is True
