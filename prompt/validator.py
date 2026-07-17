"""PromptValidator — Prompt 校验器"""

from __future__ import annotations

from dataclasses import dataclass, field

from prompt.models import PromptTemplate, PromptCategory


@dataclass
class PromptValidationReport:
    is_valid: bool
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)

    def __bool__(self) -> bool:
        return self.is_valid


class PromptValidator:
    def validate(self, template: PromptTemplate) -> PromptValidationReport:
        errors = []
        warnings = []

        if not template.template_id:
            errors.append("template_id 不能为空")
        if not template.name:
            errors.append("name 不能为空")
        if not template.system_template and not template.user_template:
            errors.append("至少需要一个模板（system 或 user）")
        if not PromptCategory.has_value(template.category.value):
            errors.append(f"无效的 category: {template.category.value}")

        for v in template.variables:
            if not v.name:
                errors.append("变量名不能为空")

        if "{{" in template.system_template and not template.variables:
            warnings.append("system_template 包含占位符但未定义变量")
        if "{{" in template.user_template and not template.variables:
            warnings.append("user_template 包含占位符但未定义变量")

        return PromptValidationReport(is_valid=len(errors) == 0, errors=errors, warnings=warnings)
