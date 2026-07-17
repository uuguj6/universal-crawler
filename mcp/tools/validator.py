"""ToolValidator — MCP Tool 校验器"""

from __future__ import annotations

from dataclasses import dataclass, field

from mcp.tools.models import ToolMetadata, ToolRequest, ToolCapability


@dataclass
class ToolValidationReport:
    is_valid: bool
    errors: list[str] = field(default_factory=list)

    def __bool__(self) -> bool:
        return self.is_valid


class ToolValidator:
    def validate_metadata(self, metadata: ToolMetadata) -> ToolValidationReport:
        errors = []
        if not metadata.name:
            errors.append("name 不能为空")
        if not ToolCapability.has_value(metadata.capability.value):
            errors.append(f"不支持的能力: {metadata.capability.value}")
        return ToolValidationReport(is_valid=len(errors) == 0, errors=errors)

    def validate_request(self, request: ToolRequest) -> ToolValidationReport:
        errors = []
        if not request.tool_name:
            errors.append("tool_name 不能为空")
        return ToolValidationReport(is_valid=len(errors) == 0, errors=errors)
