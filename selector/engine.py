"""
Selector Engine — 选择器引擎

负责协调各策略生成选择器候选，排序推荐。
Workflow 通过 SelectorEngine 获取选择器，不得直接操作选择器。

数据流:
    Workflow
        ↓
    SelectorEngine.generate(field_name, page_knowledge)
        ↓
    StrategyRegistry → sorted strategies
        ↓
    Each strategy.generate(field_name, knowledge) → candidates
        ↓
    Merge, sort, deduplicate, pick recommendation
        ↓
    SelectorResult → Workflow
"""

from __future__ import annotations

from datetime import datetime
from typing import Optional

from understanding.models import PageKnowledge, Confidence
from selector.base import BaseSelectorStrategy
from selector.models import SelectorCandidate, SelectorResult, SelectorType, StrategyName
from selector.registry import StrategyRegistry, create_default_registry


class SelectorEngine:
    """选择器引擎

    协调多个选择器策略，为指定字段生成最佳选择器。
    Workflow 通过此接口获取选择器。

    Usage:
        engine = SelectorEngine()
        result = await engine.generate("标题", page_knowledge)
        if result.has_recommendation:
            print(f"推荐选择器: {result.selector}")
            print(f"置信度: {result.confidence.value}")
    """

    def __init__(
        self,
        registry: Optional[StrategyRegistry] = None,
    ) -> None:
        self._registry = registry or create_default_registry()

    @property
    def registry(self) -> StrategyRegistry:
        return self._registry

    # ── 核心方法 ──────────────────────────────────────────────────────

    async def generate(
        self,
        field_name: str,
        page_knowledge: PageKnowledge,
    ) -> SelectorResult:
        """为指定字段生成选择器

        流程:
            1. 依次执行所有注册的策略
            2. 收集所有候选
            3. 按置信度排序
            4. 选择推荐
            5. 返回 SelectorResult

        Args:
            field_name: 字段名称（如"标题"、"价格"）
            page_knowledge: Understanding Engine 输出的页面知识

        Returns:
            SelectorResult 对象
        """
        start = datetime.now()
        all_candidates: list[SelectorCandidate] = []

        for strategy in self._registry.sorted_strategies:
            if strategy.should_skip(page_knowledge):
                continue
            try:
                candidates = await strategy.generate(field_name, page_knowledge)
                all_candidates.extend(candidates)
            except Exception:
                continue

        if not all_candidates:
            duration = (datetime.now() - start).total_seconds() * 1000
            return SelectorResult(
                field_name=field_name,
                success=False,
                duration_ms=duration,
                warnings=["未生成任何选择器候选"],
            )

        # 按置信度降序排列
        all_candidates.sort(key=lambda c: c.confidence.value, reverse=True)

        # 去重（相同选择器只保留置信度最高的）
        seen: set[str] = set()
        unique_candidates: list[SelectorCandidate] = []
        for c in all_candidates:
            key = f"{c.selector}:{c.selector_type.value}"
            if key not in seen:
                seen.add(key)
                unique_candidates.append(c)

        # 推荐置信度最高的
        recommended = unique_candidates[0] if unique_candidates else None
        best_confidence = recommended.confidence if recommended else Confidence.none()

        duration = (datetime.now() - start).total_seconds() * 1000
        return SelectorResult(
            field_name=field_name,
            success=True,
            candidates=unique_candidates,
            recommended=recommended,
            confidence=best_confidence,
            duration_ms=duration,
        )

    async def generate_all(
        self,
        field_names: list[str],
        page_knowledge: PageKnowledge,
    ) -> dict[str, SelectorResult]:
        """为多个字段生成选择器

        Args:
            field_names: 字段名称列表
            page_knowledge: 页面知识

        Returns:
            字段名 → SelectorResult 的映射
        """
        results: dict[str, SelectorResult] = {}
        for field_name in field_names:
            result = await self.generate(field_name, page_knowledge)
            results[field_name] = result
        return results


def create_default_engine() -> SelectorEngine:
    """创建默认的选择器引擎

    使用默认的策略注册中心（含全部 5 种策略）。

    Returns:
        SelectorEngine 实例
    """
    return SelectorEngine(registry=create_default_registry())
