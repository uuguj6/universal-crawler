"""
Knowledge Validator — PageKnowledge 完整性校验器

校验 PageKnowledge 是否完整、一致、可用。
校验器只检查不修复。
发现缺失时仅报告。
"""

from __future__ import annotations

from dataclasses import dataclass, field

from understanding.models import (
    PageKnowledge,
    PageType,
    ConfidenceLevel,
)


@dataclass
class ValidationIssue:
    """校验问题"""
    field: str
    """出问题的字段"""
    severity: str
    """严重程度: error / warning / info"""
    message: str
    """问题描述"""


@dataclass
class ValidationReport:
    """校验报告"""
    is_valid: bool
    """是否通过校验"""
    issues: list[ValidationIssue] = field(default_factory=list)
    """发现的问题"""
    field_count: int = 0
    """检测到的字段数"""
    high_confidence_count: int = 0
    """高置信度字段数"""
    page_type: str = ""
    """页面类型"""
    page_type_confidence: str = ""

    @property
    def error_count(self) -> int:
        return sum(1 for i in self.issues if i.severity == "error")

    @property
    def warning_count(self) -> int:
        return sum(1 for i in self.issues if i.severity == "warning")

    def __bool__(self) -> bool:
        return self.is_valid


class KnowledgeValidator:
    """PageKnowledge 完整性校验器

    校验规则:
        1. 页面类型不能为 UNKNOWN（至少应被识别）
        2. 如果用户请求了字段，至少应检测到部分字段
        3. 高置信度字段至少占一半
        4. 列表页必须有 item_selector
        5. Metadata 必须有 URL

    Usage:
        validator = KnowledgeValidator()
        report = validator.validate(knowledge, user_fields=["标题", "价格"])
        if report.is_valid:
            print("Knowledge 完整")
        else:
            for issue in report.issues:
                print(f"[{issue.severity}] {issue.message}")
    """

    def validate(
        self,
        knowledge: PageKnowledge,
        user_fields: Optional[list[str]] = None,
    ) -> ValidationReport:
        """校验 PageKnowledge 完整性

        Args:
            knowledge: 要校验的 PageKnowledge
            user_fields: 用户期望的字段列表（可选）

        Returns:
            ValidationReport 对象
        """
        issues: list[ValidationIssue] = []

        # 1. 页面类型
        if knowledge.page_type == PageType.UNKNOWN:
            issues.append(ValidationIssue(
                field="page_type",
                severity="warning",
                message="页面类型未识别，可能影响后续策略选择",
            ))
        elif knowledge.page_type_confidence.is_low:
            issues.append(ValidationIssue(
                field="page_type_confidence",
                severity="info",
                message=f"页面类型置信度较低: {knowledge.page_type_confidence.value:.2f}",
            ))

        # 2. 字段检测
        if user_fields and knowledge.detected_fields:
            detected_names = {f.semantic_name for f in knowledge.detected_fields}
            missing = [f for f in user_fields if f not in detected_names]
            if missing:
                issues.append(ValidationIssue(
                    field="detected_fields",
                    severity="warning",
                    message=f"字段未全部检测到，缺失: {', '.join(missing)}",
                ))

        if not knowledge.detected_fields:
            issues.append(ValidationIssue(
                field="detected_fields",
                severity="warning",
                message="未检测到任何字段",
            ))

        # 3. 高置信度字段
        high_conf = [f for f in knowledge.detected_fields if f.confidence.is_high]
        if knowledge.detected_fields and len(high_conf) < len(knowledge.detected_fields) / 2:
            issues.append(ValidationIssue(
                field="confidence",
                severity="info",
                message="高置信度字段不足一半，建议复核选择器",
            ))

        # 4. 列表页检查
        if knowledge.is_list_page and not knowledge.item_selector:
            issues.append(ValidationIssue(
                field="item_selector",
                severity="warning",
                message="列表页未检测到列表项选择器",
            ))

        # 5. Metadata
        if not knowledge.metadata.url:
            issues.append(ValidationIssue(
                field="metadata.url",
                severity="error",
                message="缺少页面 URL",
            ))

        if not knowledge.metadata.dom_size:
            issues.append(ValidationIssue(
                field="metadata.dom_size",
                severity="info",
                message="DOM 大小为 0，页面可能未加载",
            ))

        return ValidationReport(
            is_valid=len([i for i in issues if i.severity == "error"]) == 0,
            issues=issues,
            field_count=len(knowledge.detected_fields),
            high_confidence_count=len(high_conf),
            page_type=knowledge.page_type.value,
            page_type_confidence=knowledge.page_type_confidence.level.value,
        )
