"""
FullRunValidator — 全量采集请求校验器
"""

from __future__ import annotations

from dataclasses import dataclass, field

from fullrun.models import FullRunRequest


@dataclass
class FullRunValidationReport:
    is_valid: bool
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)

    def __bool__(self) -> bool:
        return self.is_valid


class FullRunValidator:
    """全量采集请求校验器

    校验规则:
        1. 站点名不能为空
        2. max_pages 必须 > 0
        3. max_items 不能为负数
    """

    def validate(self, request: FullRunRequest) -> FullRunValidationReport:
        errors: list[str] = []
        warnings: list[str] = []

        if not request.site_name:
            errors.append("站点名不能为空")

        if request.max_pages <= 0:
            errors.append("max_pages 必须大于 0")

        if request.max_items < 0:
            errors.append("max_items 不能为负数")

        if not request.keyword:
            warnings.append("未设置搜索关键词")

        return FullRunValidationReport(
            is_valid=len(errors) == 0,
            errors=errors,
            warnings=warnings,
        )
