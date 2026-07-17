"""
Selector Strategies — 选择器策略实现（Stub）

当前所有实现为空实现（Stub）。
具体选择器算法将在后续 Milestone 中实现。

策略说明:
    - CssSelectorStrategy:      基于 class/id 匹配的 CSS 选择器
    - XPathSelectorStrategy:    基于 DOM 位置的 XPath 选择器
    - AttributeSelectorStrategy: 基于 HTML 属性匹配的策略
    - TextSelectorStrategy:     基于文本内容匹配的策略
    - HybridSelectorStrategy:   综合多条策略的混合策略
"""

from __future__ import annotations

from typing import Optional

from understanding.models import PageKnowledge, FieldInfo, Confidence
from selector.base import BaseSelectorStrategy
from selector.models import SelectorCandidate, SelectorType, StrategyName


class CssSelectorStrategy(BaseSelectorStrategy):
    """CSS 选择器策略 (Runtime)

    从 PageKnowledge 的 detected_fields 中提取已有选择器，
    或基于 field_name 关键词推断 CSS 选择器。
    """

    name = "css_rule"
    description = "基于 class/id 关键词匹配的 CSS 选择器策略"
    priority = 10

    # Synonym mapping: English name → selector patterns
    # Supports both Chinese (标题) and English (title/quote) field names
    FIELD_SELECTORS: dict[str, list[str]] = {
        "标题": ["h1", ".title", ".heading", ".subject", ".name", "h2"],
        "title": ["h1", ".title", ".heading", ".subject", ".name", "h2"],
        "quote": ["h1", ".title", ".heading", ".subject", ".text", ".quote", "h2", ".content"],
        "价格": [".price", ".sale-price", ".amount", ".current-price", ".cost"],
        "price": [".price", ".sale-price", ".amount", ".current-price", ".cost"],
        "销量": [".sales", ".sold", ".sell-count", ".sale-count"],
        "评分": [".rating", ".star", ".score", ".review-score"],
        "rating": [".rating", ".star", ".score", ".review-score"],
        "描述": [".desc", ".description", ".summary", ".intro", ".content"],
        "description": [".desc", ".description", ".summary", ".intro", ".content"],
        "作者": [".author", ".writer", ".creator", ".nickname"],
        "author": [".author", ".writer", ".creator", ".nickname", ".by"],
        "日期": [".date", ".time", ".create-time", ".pub-date"],
        "date": [".date", ".time", ".create-time", ".pub-date"],
        "店铺名": [".shop", ".shop-name", ".store", ".store-name"],
        "图片": ["img.cover", "img.thumb", ".image img", ".pic"],
        "image": ["img.cover", "img.thumb", ".image img", ".pic"],
        "链接": ["a.link", ".url a", "a[href]"],
        "link": ["a.link", ".url a", "a[href]"],
        "text": [".text", "p", ".content", ".desc"],
    }

    async def generate(
        self,
        field_name: str,
        page_knowledge: PageKnowledge,
    ) -> list[SelectorCandidate]:
        candidates: list[SelectorCandidate] = []

        # 1. Check if field is in detected_fields with a selector
        for field in page_knowledge.detected_fields:
            if field.semantic_name == field_name and field.selector:
                candidates.append(SelectorCandidate(
                    field_name=field_name,
                    selector=field.selector,
                    selector_type=SelectorType.CSS,
                    strategy=StrategyName.CSS_RULE,
                    confidence=field.confidence,
                    priority=self.priority,
                ))
                return candidates

        # 2. Try synonym resolution: check all synonyms of this field_name
        field_lower = field_name.lower()
        candidates = self._resolve_from_synonyms(field_name, field_lower, page_knowledge)
        if candidates:
            return candidates

        # 3. If field is in detected_fields but selector is empty, use the sample_value
        for field in page_knowledge.detected_fields:
            if field.semantic_name == field_name and field.sample_value and not field.selector:
                # Try to find the element containing the sample text
                candidates.append(SelectorCandidate(
                    field_name=field_name,
                    selector=f".{field_name.lower()}",
                    selector_type=SelectorType.CSS,
                    strategy=StrategyName.CSS_RULE,
                    confidence=Confidence(value=0.3),
                    priority=self.priority,
                ))

        return candidates

    def _resolve_from_synonyms(
        self,
        field_name: str,
        field_lower: str,
        page_knowledge: PageKnowledge,
    ) -> list[SelectorCandidate]:
        """尝试从同义词映射和 FieldInfo 中生成候选"""
        candidates: list[SelectorCandidate] = []

        # Direct lookup with field_name (supports Chinese keys)
        selectors = self.FIELD_SELECTORS.get(field_name, [])
        if not selectors:
            # Try case-insensitive matching
            for key, vals in self.FIELD_SELECTORS.items():
                if key.lower() == field_lower:
                    selectors = vals
                    break

        # If still not found, search all synonyms
        if not selectors:
            # Also check detected_fields for matching semantic names
            for fd in page_knowledge.detected_fields:
                if fd.semantic_name.lower() == field_lower and fd.selector:
                    candidates.append(SelectorCandidate(
                        field_name=field_name,
                        selector=fd.selector,
                        selector_type=SelectorType.CSS,
                        strategy=StrategyName.CSS_RULE,
                        confidence=fd.confidence,
                        priority=self.priority,
                    ))
                    return candidates

        # Generate from resolved selectors
        for i, sel in enumerate(selectors):
            confidence = 0.6 - (i * 0.05)
            if confidence < 0.3:
                break
            candidates.append(SelectorCandidate(
                field_name=field_name,
                selector=sel,
                selector_type=SelectorType.CSS,
                strategy=StrategyName.CSS_RULE,
                confidence=Confidence(value=max(confidence, 0.3)),
                priority=self.priority + i,
            ))

        return candidates


class XPathSelectorStrategy(BaseSelectorStrategy):
    """XPath 选择器策略（Stub）

    未来将基于 DOM 结构和文本内容生成 XPath 选择器。
    """

    name = "xpath_rule"
    description = "基于 DOM 位置的 XPath 选择器策略"
    priority = 20  # 第二优先级

    async def generate(
        self,
        field_name: str,
        page_knowledge: PageKnowledge,
    ) -> list[SelectorCandidate]:
        return []


class AttributeSelectorStrategy(BaseSelectorStrategy):
    """属性选择器策略（Stub）

    未来将基于 HTML 属性（data-*、href、src 等）生成选择器。
    """

    name = "attribute_match"
    description = "基于 HTML 属性匹配的选择器策略"
    priority = 30

    async def generate(
        self,
        field_name: str,
        page_knowledge: PageKnowledge,
    ) -> list[SelectorCandidate]:
        return []


class TextSelectorStrategy(BaseSelectorStrategy):
    """文本选择器策略（Stub）

    未来将基于文本内容和正则表达式生成选择器。
    """

    name = "text_match"
    description = "基于文本内容匹配的选择器策略"
    priority = 40

    async def generate(
        self,
        field_name: str,
        page_knowledge: PageKnowledge,
    ) -> list[SelectorCandidate]:
        return []


class HybridSelectorStrategy(BaseSelectorStrategy):
    """混合选择器策略（Stub）

    未来将综合多条策略的结果，选取最佳候选。
    """

    name = "hybrid"
    description = "综合多条策略结果的混合策略"
    priority = 50

    async def generate(
        self,
        field_name: str,
        page_knowledge: PageKnowledge,
    ) -> list[SelectorCandidate]:
        return []


# 默认策略列表（按优先级排列）
DEFAULT_STRATEGIES: list[BaseSelectorStrategy] = [
    CssSelectorStrategy(),
    XPathSelectorStrategy(),
    AttributeSelectorStrategy(),
    TextSelectorStrategy(),
    HybridSelectorStrategy(),
]
