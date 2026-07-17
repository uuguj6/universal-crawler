"""MediaValidator — 媒体处理请求校验器"""

from __future__ import annotations

from dataclasses import dataclass, field

from plugin.media.models import MediaRequest, MediaType


@dataclass
class MediaValidationReport:
    is_valid: bool
    errors: list[str] = field(default_factory=list)

    def __bool__(self) -> bool:
        return self.is_valid


class MediaValidator:
    def validate(self, request: MediaRequest) -> MediaValidationReport:
        errors = []
        if not request.file_path and not request.url:
            errors.append("file_path 或 url 必须至少提供一个")
        if request.media_type and not MediaType.has_value(request.media_type.value):
            errors.append(f"不支持的媒体类型: {request.media_type.value}")
        return MediaValidationReport(is_valid=len(errors) == 0, errors=errors)
