"""PromptValidator — MCP Prompt 校验器"""

from __future__ import annotations

from dataclasses import dataclass, field

from mcp.prompts.models import PromptMetadata, PromptRequest, PromptCapability


@dataclass
class PromptValidationReport:
    is_valid: bool
    errors: list[str] = field(default_factory=list)

    def __bool__(self) -> bool:
        return self.is_valid


class PromptValidator:
    def validate_metadata(self, metadata: PromptMetadata) -> PromptValidationReport:
        errors = []
        if not metadata.name:
            errors.append("name 不能为空")
        if not PromptCapability.has_value(metadata.capability.value):
            errors.append(f"不支持的能力: {metadata.capability.value}")
        for v in metadata.variables:
            if not v.name:
                errors.append("变量名不能为空")
        return PromptValidationReport(is_valid=len(errors) == 0, errors=errors)

    def validate_request(self, request: PromptRequest) -> PromptValidationReport:
        errors = []
        if not request.prompt_name:
            errors.append("prompt_name 不能为空")
        return PromptValidationReport(is_valid=len(errors) == 0, errors=errors)
