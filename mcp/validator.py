"""MCPValidator — MCP 请求校验器"""

from __future__ import annotations

from dataclasses import dataclass, field

from mcp.models import MCPRequest


@dataclass
class MCPValidationReport:
    is_valid: bool
    errors: list[str] = field(default_factory=list)

    def __bool__(self) -> bool:
        return self.is_valid


class MCPValidator:
    def validate_request(self, request: MCPRequest) -> MCPValidationReport:
        errors = []
        if not request.tool:
            errors.append("tool 不能为空")
        return MCPValidationReport(is_valid=len(errors) == 0, errors=errors)

    def validate_arguments(self, tool_name: str, arguments: dict) -> MCPValidationReport:
        return MCPValidationReport(is_valid=True)
