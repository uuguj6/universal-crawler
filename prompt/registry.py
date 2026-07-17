"""PromptRegistry — Prompt 模板注册中心"""

from __future__ import annotations

from typing import Optional

from prompt.models import PromptTemplate, PromptCategory


class PromptRegistry:
    def __init__(self) -> None:
        self._templates: dict[str, PromptTemplate] = {}

    def register(self, template: PromptTemplate) -> None:
        if not template.template_id:
            raise ValueError("Template 必须有 template_id")
        if template.template_id in self._templates:
            raise ValueError(f"Template 已注册: {template.template_id}")
        self._templates[template.template_id] = template

    def get(self, template_id: str) -> Optional[PromptTemplate]:
        return self._templates.get(template_id)

    def get_or_fail(self, template_id: str) -> PromptTemplate:
        if template_id not in self._templates:
            raise KeyError(f"Template 未注册: {template_id}")
        return self._templates[template_id]

    def has(self, template_id: str) -> bool:
        return template_id in self._templates

    def unregister(self, template_id: str) -> None:
        self._templates.pop(template_id, None)

    def list_by_category(self, category: PromptCategory) -> list[PromptTemplate]:
        return [t for t in self._templates.values() if t.category == category]

    def clear(self) -> None:
        self._templates.clear()

    @property
    def count(self) -> int:
        return len(self._templates)

    @property
    def all(self) -> list[PromptTemplate]:
        return list(self._templates.values())


def create_default_registry() -> PromptRegistry:
    return PromptRegistry()
