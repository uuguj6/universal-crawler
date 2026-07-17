"""
ExportValidator — 导出请求校验器

检查导出请求的合法性，不创建文件。
"""

from __future__ import annotations

from dataclasses import dataclass, field

from export.models import ExportFormat, ExportRequest


@dataclass
class ExportValidationReport:
    """校验报告"""
    is_valid: bool
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)

    def __bool__(self) -> bool:
        return self.is_valid


class ExportValidator:
    """导出请求校验器

    校验规则:
        1. 导出格式必须支持
        2. 数据不能为空
        3. 站点名不能为空
        4. 数据格式一致（所有记录有相同的 key）

    Usage:
        validator = ExportValidator()
        report = validator.validate(request)
        if not report:
            for err in report.errors:
                print(err)
    """

    def validate(self, request: ExportRequest) -> ExportValidationReport:
        """校验导出请求

        Args:
            request: 要校验的导出请求

        Returns:
            ExportValidationReport
        """
        errors: list[str] = []
        warnings: list[str] = []

        # 1. 格式检查
        if not ExportFormat.has_value(request.format.value):
            errors.append(f"不支持的导出格式: {request.format.value}")

        # 2. 数据检查
        if request.is_empty:
            warnings.append("没有要导出的数据")

        # 3. 站点名
        if not request.site_name:
            warnings.append("站点名为空，输出文件可能无法自动归类")

        # 4. 数据一致性
        if request.record_count > 1:
            first_keys = set(request.data[0].keys())
            for i, row in enumerate(request.data[1:], 2):
                if set(row.keys()) != first_keys:
                    warnings.append(f"第 {i} 条数据的字段与第 1 条不一致")
                    break

        return ExportValidationReport(
            is_valid=len(errors) == 0,
            errors=errors,
            warnings=warnings,
        )
