"""ResourceValidator — MCP Resource 校验器"""

from __future__ import annotations

from dataclasses import dataclass, field

from mcp.resources.models import ResourceMetadata, ResourceRequest, ResourceCapability


@dataclass
class ResourceValidationReport:
    is_valid: bool
    errors: list[str] = field(default_factory=list)

    def __bool__(self) -> bool:
        return self.is_valid


class ResourceValidator:
    def validate_metadata(self, metadata: ResourceMetadata) -> ResourceValidationReport:
        errors = []
        if not metadata.name:
            errors.append("name 不能为空")
        if not metadata.uri_pattern:
            errors.append("uri_pattern 不能为空")
        if not ResourceCapability.has_value(metadata.capability.value):
            errors.append(f"不支持的能力: {metadata.capability.value}")
        return ResourceValidationReport(is_valid=len(errors) == 0, errors=errors)

    def validate_request(self, request: ResourceRequest) -> ResourceValidationReport:
        errors = []
        if not request.uri:
            errors.append("uri 不能为空")
        return ResourceValidationReport(is_valid=len(errors) == 0, errors=errors)
