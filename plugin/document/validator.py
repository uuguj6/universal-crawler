"""DocumentValidator — 文档处理请求校验器"""

from __future__ import annotations

from dataclasses import dataclass, field

from plugin.document.models import DocumentRequest, DocumentType


@dataclass
class DocumentValidationReport:
    is_valid: bool
    errors: list[str] = field(default_factory=list)

    def __bool__(self) -> bool:
        return self.is_valid


class DocumentValidator:
    def validate(self, request: DocumentRequest) -> DocumentValidationReport:
        errors = []
        if not request.file_path:
            errors.append("file_path 不能为空")
        if request.file_type and not DocumentType.has_value(request.file_type.value):
            errors.append(f"不支持的文件类型: {request.file_type.value}")
        return DocumentValidationReport(is_valid=len(errors) == 0, errors=errors)

    def validate_supported(self, request: DocumentRequest, plugin_name: str) -> DocumentValidationReport:
        errors = []
        if not request.is_valid:
            errors.append("file_path 不能为空")
        return DocumentValidationReport(is_valid=len(errors) == 0, errors=errors)
