"""
Selector Models — 选择器数据模型

定义 Selector Framework 的完整数据模型。
Workflow 只通过 SelectorResult 获取选择器信息。
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Optional

from understanding.models import Confidence


class SelectorType(str, Enum):
    """选择器类型

    对应 Product Vision 中的选择器优先级：
    CSS > XPath > Regex > JSONPath
    """
    CSS = "css"
    """CSS 选择器（最高优先级）"""
    XPATH = "xpath"
    """XPath 选择器"""
    REGEX = "regex"
    """正则表达式"""
    JSONPATH = "jsonpath"
    """JSONPath 表达式"""
    ATTRIBUTE = "attribute"
    """HTML 属性提取"""
    TEXT = "text"
    """文本匹配"""
    HYBRID = "hybrid"
    """混合策略"""
    UNKNOWN = "unknown"
    """未知类型"""


class StrategyName(str, Enum):
    """策略名称枚举

    标识 SelectorCandidate 是由哪种策略生成的。
    """
    CSS_RULE = "css_rule"
    """基于规则匹配 class/id 的 CSS 策略"""
    XPATH_RULE = "xpath_rule"
    """基于 DOM 位置的 XPath 策略"""
    ATTRIBUTE_MATCH = "attribute_match"
    """基于 HTML 属性匹配的策略"""
    TEXT_MATCH = "text_match"
    """基于文本内容匹配的策略"""
    HYBRID = "hybrid"
    """综合多条策略结果的混合策略"""
    SEMANTIC = "semantic"
    """基于语义理解的策略"""
    MANUAL = "manual"
    """用户手动指定的选择器"""
    AI_INFERRED = "ai_inferred"
    """AI 推断的选择器"""
    UNKNOWN = "unknown"
    """未知来源"""


@dataclass
class SelectorMetadata:
    """选择器元信息

    记录选择器的来源和生成过程信息。
    """
    strategy: str = ""
    """生成此选择器的策略名称"""
    matched_text: str = ""
    """匹配到的示例文本"""
    matched_attributes: dict[str, str] = field(default_factory=dict)
    """匹配到的 HTML 属性"""
    dom_path: str = ""
    """DOM 路径（如 html > body > div.content > h1.title）"""
    tag_name: str = ""
    """标签名"""
    class_names: list[str] = field(default_factory=list)
    """类名列表"""
    element_id: str = ""
    """元素 ID"""
    attributes: dict[str, str] = field(default_factory=dict)
    """元素属性"""
    generated_at: datetime = field(default_factory=datetime.now)
    """生成时间"""


@dataclass
class SelectorCandidate:
    """选择器候选

    由一条选择器策略生成的候选结果。
    包含选择器表达式、类型、置信度等完整信息。

    Usage:
        candidate = SelectorCandidate(
            field_name="标题",
            selector="h1.title",
            selector_type=SelectorType.CSS,
            strategy=StrategyName.CSS_RULE,
            confidence=Confidence.high(),
        )
    """
    field_name: str = ""
    """关联的字段名称（如"标题"、"价格"）"""
    selector: str = ""
    """选择器表达式（如 "h1.title"、"//div[@class='price']"）"""
    selector_type: SelectorType = SelectorType.UNKNOWN
    """选择器类型"""
    strategy: StrategyName = StrategyName.UNKNOWN
    """生成此候选的策略名称"""
    priority: int = 0
    """优先级（越小越优先，默认 0）"""
    confidence: Confidence = field(default_factory=Confidence.none)
    """置信度"""
    metadata: SelectorMetadata = field(default_factory=SelectorMetadata)
    """生成元信息"""
    sample_value: str = ""
    """示例值（用于验证参考）"""

    @property
    def is_valid(self) -> bool:
        """是否有有效的选择器表达式"""
        return bool(self.selector.strip())

    @property
    def is_high_confidence(self) -> bool:
        return self.confidence.is_high


@dataclass
class SelectorResult:
    """选择器结果

    SelectorEngine 对一个字段的完整输出。
    包含所有候选、推荐结果和校验信息。

    Usage:
        result = SelectorResult(
            field_name="标题",
            candidates=[...],
            recommended=candidates[0],
            confidence=Confidence.high(),
        )
        if result.has_recommendation:
            print(result.recommended.selector)
    """
    field_name: str = ""
    """关联的字段名称"""
    success: bool = False
    """是否成功生成至少一个有效候选"""
    candidates: list[SelectorCandidate] = field(default_factory=list)
    """所有候选（按优先级排序）"""
    recommended: Optional[SelectorCandidate] = None
    """推荐的选择器（置信度最高的候选）"""
    confidence: Confidence = field(default_factory=Confidence.none)
    """最终置信度"""
    warnings: list[str] = field(default_factory=list)
    """警告信息"""
    duration_ms: float = 0.0
    """生成耗时（毫秒）"""

    @property
    def has_recommendation(self) -> bool:
        """是否有推荐选择器"""
        return self.recommended is not None and bool(self.recommended.selector)

    @property
    def candidate_count(self) -> int:
        return len(self.candidates)

    @property
    def selector(self) -> str:
        """快捷获取推荐选择器表达式"""
        if self.recommended:
            return self.recommended.selector
        return ""

    @property
    def selector_type_str(self) -> str:
        """快捷获取推荐选择器类型"""
        if self.recommended:
            return self.recommended.selector_type.value
        return ""

    def summary(self) -> str:
        """返回人类可读摘要"""
        parts = [f"Field: {self.field_name}"]
        if self.has_recommendation:
            parts.append(f"Selector: {self.selector}")
            parts.append(f"Type: {self.selector_type_str}")
        parts.append(f"Confidence: {self.confidence.value:.2f}")
        parts.append(f"Candidates: {self.candidate_count}")
        parts.append(f"Success: {self.success}")
        return " | ".join(parts)
