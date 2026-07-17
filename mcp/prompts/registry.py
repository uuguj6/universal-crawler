"""PromptRegistry — MCP Prompt 注册中心"""

from __future__ import annotations

from typing import Optional, Type

from mcp.prompts.base import BasePrompt
from mcp.prompts.models import PromptCapability


class PromptRegistry:
    def __init__(self) -> None:
        self._prompts: dict[str, Type[BasePrompt]] = {}

    def register(self, prompt_class: Type[BasePrompt]) -> None:
        name = prompt_class.metadata.name
        if not name:
            raise ValueError("Prompt 必须有名称")
        if name in self._prompts:
            raise ValueError(f"Prompt 已注册: {name}")
        if not (isinstance(prompt_class, type) and issubclass(prompt_class, BasePrompt)):
            raise TypeError("必须是 BasePrompt 子类")
        self._prompts[name] = prompt_class

    def get(self, name: str) -> Optional[Type[BasePrompt]]:
        return self._prompts.get(name)

    def get_or_fail(self, name: str) -> Type[BasePrompt]:
        if name not in self._prompts:
            raise KeyError(f"Prompt 未注册: {name}")
        return self._prompts[name]

    def has(self, name: str) -> bool:
        return name in self._prompts

    def list_by_capability(self, cap: PromptCapability) -> list[Type[BasePrompt]]:
        return [c for c in self._prompts.values() if c.metadata.capability == cap]

    def clear(self) -> None:
        self._prompts.clear()

    @property
    def count(self) -> int:
        return len(self._prompts)

    @property
    def names(self) -> list[str]:
        return list(self._prompts.keys())


def create_default_registry() -> PromptRegistry:
    return PromptRegistry()
