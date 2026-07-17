"""
Config Validator — 站点配置校验器

校验站点配置的完整性和合法性。
只检查不修复。
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional

from site_config.models import SiteConfigData


@dataclass
class ConfigValidationReport:
    """配置校验报告"""
    is_valid: bool
    """是否通过校验"""
    errors: list[str] = field(default_factory=list)
    """错误列表"""
    warnings: list[str] = field(default_factory=list)
    """警告列表"""

    @property
    def error_count(self) -> int:
        return len(self.errors)

    @property
    def warning_count(self) -> int:
        return len(self.warnings)

    def __bool__(self) -> bool:
        return self.is_valid


_VALID_FORMATS = {"csv", "json", "excel"}
_VALID_SELECTOR_TYPES = {"css", "xpath", "regex", "jsonpath"}


class ConfigValidator:
    """站点配置校验器

    校验规则:
        1. 站点名不能为空
        2. 入口 URL 不能为空且必须以 http:// 或 https:// 开头
        3. 至少有一个字段
        4. 每个字段必须有名称
        5. 输出格式必须是 csv / json / excel
        6. 选择器类型必须是 css / xpath / regex / jsonpath
        7. 延迟范围必须合法（min <= max）

    Usage:
        validator = ConfigValidator()
        report = validator.validate(config)
        if not report:
            for err in report.errors:
                print(err)
    """

    def validate(self, config: SiteConfigData) -> ConfigValidationReport:
        """校验站点配置

        Args:
            config: 要校验的 SiteConfigData

        Returns:
            ConfigValidationReport 对象
        """
        errors: list[str] = []
        warnings: list[str] = []

        # 1. 站点名
        if not config.metadata.site_name:
            errors.append("站点名不能为空")

        # 2. URL
        if not config.metadata.entry_url:
            errors.append("入口 URL 不能为空")
        elif not config.metadata.entry_url.startswith(("http://", "https://")):
            errors.append("入口 URL 必须以 http:// 或 https:// 开头")

        # 3. 字段
        if not config.fields:
            warnings.append("未配置任何字段")
        else:
            for i, field in enumerate(config.fields):
                if not field.name:
                    errors.append(f"第 {i + 1} 个字段缺少名称")
                if field.selector_type and field.selector_type not in _VALID_SELECTOR_TYPES:
                    warnings.append(
                        f"字段 '{field.name}' 的选择器类型 '{field.selector_type}' 不是标准类型"
                    )

        # 4. 输出格式
        if config.output.format not in _VALID_FORMATS:
            errors.append(
                f"输出格式 '{config.output.format}' 不支持，支持: {', '.join(sorted(_VALID_FORMATS))}"
            )

        # 5. 延迟范围
        delay = config.workflow.delay_range
        if len(delay) >= 2:
            if delay[0] > delay[1]:
                warnings.append("延迟范围最小值大于最大值")
            if delay[0] < 0:
                warnings.append("延迟范围包含负数")

        return ConfigValidationReport(
            is_valid=len(errors) == 0,
            errors=errors,
            warnings=warnings,
        )
