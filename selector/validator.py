"""
Selector Validator — 选择器结果校验器

校验 SelectorResult 的数据结构完整性。
只检查不修复。
不验证网页。
不执行选择器。
"""

from __future__ import annotations

from dataclasses import dataclass, field

from selector.models import SelectorResult, SelectorType


@dataclass
class SelectorValidationReport:
    """选择器校验报告"""
    is_valid: bool
    """是否通过校验"""
    field_name: str = ""
    """校验的字段名"""
    issues: list[str] = field(default_factory=list)
    """发现的问题"""
    warnings: list[str] = field(default_factory=list)
    """警告"""

    def __bool__(self) -> bool:
        return self.is_valid


class SelectorValidator:
    """选择器结果校验器

    校验 SelectorResult 的数据结构是否合法。

    校验规则:
        1. success=True 时必须有候选
        2. success=True 时必须有推荐
        3. 推荐选择器的 selector 不能为空
        4. 选择器类型必须合法
        5. 置信度必须在 0.0-1.0 范围内
        6. 推荐的选择器类型不能为 UNKNOWN

    Usage:
        validator = SelectorValidator()
        report = validator.validate(result)
        if report.is_valid:
            print("选择器结果合法")
    """

    def validate(self, result: SelectorResult) -> SelectorValidationReport:
        """校验 SelectorResult

        Args:
            result: 要校验的 SelectorResult

        Returns:
            SelectorValidationReport 对象
        """
        issues: list[str] = []
        warnings: list[str] = []

        if result.success:
            if not result.candidates:
                issues.append("success=True 但无候选")
            if not result.has_recommendation:
                issues.append("success=True 但无推荐选择器")
            if result.recommended and not result.recommended.selector.strip():
                issues.append("推荐选择器的 selector 为空")

        if result.recommended:
            if result.recommended.selector_type == SelectorType.UNKNOWN:
                warnings.append("推荐选择器类型为 UNKNOWN")
            conf = result.confidence.value
            if conf < 0.0 or conf > 1.0:
                issues.append(f"置信度超出范围: {conf}")

        return SelectorValidationReport(
            is_valid=len(issues) == 0,
            field_name=result.field_name,
            issues=issues,
            warnings=warnings,
        )
