"""Prompt Models — Prompt 数据模型"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Optional


class PromptCategory(str, Enum):
    PAGE_UNDERSTANDING = "page_understanding"
    SELECTOR_GENERATION = "selector_generation"
    SELECTOR_REPAIR = "selector_repair"
    WORKFLOW_DECISION = "workflow_decision"
    ERROR_RECOVERY = "error_recovery"
    EXPORT_ASSISTANT = "export_assistant"

    @classmethod
    def has_value(cls, v: str) -> bool:
        return v in cls._value2member_map_


@dataclass
class PromptVariable:
    """Prompt 变量定义"""
    name: str = ""
    description: str = ""
    required: bool = True
    default: str = ""


@dataclass
class PromptTemplateVersion:
    """Prompt 模板版本"""
    version: str = "1.0.0"
    created_at: Optional[datetime] = None
    changelog: str = ""
    compatible_min: str = "2.0.0"


@dataclass
class PromptTemplate:
    """Prompt 模板"""
    template_id: str = ""
    name: str = ""
    category: PromptCategory = PromptCategory.PAGE_UNDERSTANDING
    system_template: str = ""
    user_template: str = ""
    output_template: str = ""
    variables: list[PromptVariable] = field(default_factory=list)
    version: PromptTemplateVersion = field(default_factory=PromptTemplateVersion)
    tags: list[str] = field(default_factory=list)
    description: str = ""
    metadata: dict[str, Any] = field(default_factory=dict)

    @property
    def variable_names(self) -> list[str]:
        return [v.name for v in self.variables]

    @property
    def required_variables(self) -> list[str]:
        return [v.name for v in self.variables if v.required]

    def has_variable(self, name: str) -> bool:
        return any(v.name == name for v in self.variables)


@dataclass
class PromptRequest:
    """Prompt 执行请求"""
    template_id: str = ""
    variables: dict[str, str] = field(default_factory=dict)
    category: Optional[PromptCategory] = None
    config: dict[str, Any] = field(default_factory=dict)


@dataclass
class PromptResponse:
    """Prompt 执行结果"""
    success: bool = False
    rendered_system: str = ""
    rendered_user: str = ""
    template_id: str = ""
    template_name: str = ""
    missing_variables: list[str] = field(default_factory=list)
    error: str = ""

    @classmethod
    def ok(cls, system: str = "", user: str = "", template_id: str = "") -> PromptResponse:
        return cls(success=True, rendered_system=system, rendered_user=user, template_id=template_id)

    @classmethod
    def failed(cls, error: str) -> PromptResponse:
        return cls(success=False, error=error)

    def __bool__(self) -> bool:
        return self.success
