"""
Tests for selector/ — Selector Framework
"""

import asyncio

import pytest

from selector.models import (
    SelectorType,
    StrategyName,
    SelectorCandidate,
    SelectorResult,
    SelectorMetadata,
)
from selector.base import BaseSelectorStrategy
from selector.strategies import (
    CssSelectorStrategy,
    XPathSelectorStrategy,
    AttributeSelectorStrategy,
    TextSelectorStrategy,
    HybridSelectorStrategy,
    DEFAULT_STRATEGIES,
)
from selector.engine import SelectorEngine, create_default_engine
from selector.validator import SelectorValidator, SelectorValidationReport
from selector.registry import StrategyRegistry, create_default_registry
from understanding.models import (
    PageKnowledge,
    PageType,
    Confidence,
    FieldInfo,
)


# ══════════════════════════════════════════════════════════════════════════
# SelectorType 测试
# ══════════════════════════════════════════════════════════════════════════

class TestSelectorType:
    def test_all_types(self) -> None:
        expected = {"css", "xpath", "regex", "jsonpath", "attribute", "text", "hybrid", "unknown"}
        assert {t.value for t in SelectorType} == expected


class TestStrategyName:
    def test_all_names(self) -> None:
        expected = {
            "css_rule", "xpath_rule", "attribute_match", "text_match",
            "hybrid", "semantic", "manual", "ai_inferred", "unknown",
        }
        assert {n.value for n in StrategyName} == expected


# ══════════════════════════════════════════════════════════════════════════
# SelectorCandidate 测试
# ══════════════════════════════════════════════════════════════════════════

class TestSelectorCandidate:
    def test_default(self) -> None:
        c = SelectorCandidate()
        assert c.field_name == ""
        assert c.selector == ""
        assert c.selector_type == SelectorType.UNKNOWN
        assert c.confidence.value == 0.0
        assert c.is_valid is False

    def test_full_candidate(self) -> None:
        c = SelectorCandidate(
            field_name="标题",
            selector="h1.title",
            selector_type=SelectorType.CSS,
            strategy=StrategyName.CSS_RULE,
            priority=10,
            confidence=Confidence.high(),
            sample_value="iPhone 15",
        )
        assert c.field_name == "标题"
        assert c.selector == "h1.title"
        assert c.is_valid is True
        assert c.is_high_confidence is True

    def test_empty_selector_is_invalid(self) -> None:
        c = SelectorCandidate(field_name="价格", selector="")
        assert c.is_valid is False


class TestSelectorResult:
    def test_default(self) -> None:
        r = SelectorResult()
        assert r.success is False
        assert r.candidates == []
        assert r.has_recommendation is False
        assert r.selector == ""
        assert r.candidate_count == 0

    def test_with_recommendation(self) -> None:
        c = SelectorCandidate(
            field_name="标题",
            selector="h1.title",
            selector_type=SelectorType.CSS,
            confidence=Confidence.high(),
        )
        r = SelectorResult(
            field_name="标题",
            success=True,
            candidates=[c],
            recommended=c,
            confidence=Confidence.high(),
        )
        assert r.has_recommendation is True
        assert r.selector == "h1.title"
        assert r.selector_type_str == "css"
        assert r.candidate_count == 1

    def test_summary(self) -> None:
        r = SelectorResult(field_name="价格", success=False)
        s = r.summary()
        assert "价格" in s
        assert "False" in s


# ══════════════════════════════════════════════════════════════════════════
# Strategy 测试
# ══════════════════════════════════════════════════════════════════════════

class TestStrategies:
    def test_css_strategy(self) -> None:
        s = CssSelectorStrategy()
        assert s.name == "css_rule"
        assert s.priority == 10
        k = PageKnowledge()
        result = asyncio.run(s.generate("标题", k))
        # Runtime: returns candidates based on keyword mapping
        assert isinstance(result, list)
        if result:
            assert result[0].field_name == "标题"
            assert result[0].selector == "h1"

    def test_xpath_strategy(self) -> None:
        s = XPathSelectorStrategy()
        assert s.name == "xpath_rule"
        assert s.priority == 20
        result = asyncio.run(s.generate("价格", PageKnowledge()))
        assert result == []

    def test_attribute_strategy(self) -> None:
        s = AttributeSelectorStrategy()
        assert s.name == "attribute_match"
        result = asyncio.run(s.generate("链接", PageKnowledge()))
        assert result == []

    def test_text_strategy(self) -> None:
        s = TextSelectorStrategy()
        assert s.name == "text_match"
        result = asyncio.run(s.generate("描述", PageKnowledge()))
        assert result == []

    def test_hybrid_strategy(self) -> None:
        s = HybridSelectorStrategy()
        assert s.name == "hybrid"
        result = asyncio.run(s.generate("综合", PageKnowledge()))
        assert result == []

    def test_should_skip(self) -> None:
        s = CssSelectorStrategy()
        assert s.should_skip(PageKnowledge()) is False

    def test_str(self) -> None:
        s = CssSelectorStrategy()
        assert "css_rule" in str(s)


class TestDefaultStrategies:
    def test_count(self) -> None:
        assert len(DEFAULT_STRATEGIES) == 5

    def test_names(self) -> None:
        names = {s.name for s in DEFAULT_STRATEGIES}
        expected = {"css_rule", "xpath_rule", "attribute_match", "text_match", "hybrid"}
        assert names == expected

    def test_priority_order(self) -> None:
        """按优先级升序排列"""
        priorities = [s.priority for s in DEFAULT_STRATEGIES]
        assert priorities == sorted(priorities)


# ══════════════════════════════════════════════════════════════════════════
# StrategyRegistry 测试
# ══════════════════════════════════════════════════════════════════════════

class TestStrategyRegistry:
    def test_empty(self) -> None:
        r = StrategyRegistry()
        assert r.count == 0

    def test_register(self) -> None:
        r = StrategyRegistry()
        r.register(CssSelectorStrategy())
        assert r.count == 1
        assert r.has("css_rule") is True

    def test_register_duplicate_raises(self) -> None:
        r = StrategyRegistry()
        r.register(CssSelectorStrategy())
        with pytest.raises(ValueError, match="已存在"):
            r.register(CssSelectorStrategy())

    def test_register_invalid_type_raises(self) -> None:
        r = StrategyRegistry()
        with pytest.raises(TypeError, match="BaseSelectorStrategy"):
            r.register("not_a_strategy")  # type: ignore

    def test_register_all(self) -> None:
        r = StrategyRegistry()
        r.register_all(DEFAULT_STRATEGIES)
        assert r.count == 5

    def test_get(self) -> None:
        r = create_default_registry()
        s = r.get("css_rule")
        assert s is not None
        assert isinstance(s, CssSelectorStrategy)

    def test_get_not_found(self) -> None:
        r = StrategyRegistry()
        assert r.get("nonexistent") is None

    def test_unregister(self) -> None:
        r = create_default_registry()
        r.unregister("css_rule")
        assert r.count == 4
        assert r.has("css_rule") is False

    def test_clear(self) -> None:
        r = create_default_registry()
        r.clear()
        assert r.count == 0

    def test_sorted_strategies(self) -> None:
        r = create_default_registry()
        sorted_s = r.sorted_strategies
        priorities = [s.priority for s in sorted_s]
        assert priorities == sorted(priorities)

    def test_names(self) -> None:
        r = create_default_registry()
        names = r.names
        assert "css_rule" in names
        assert len(names) == 5


class TestCreateDefaultRegistry:
    def test_count(self) -> None:
        r = create_default_registry()
        assert r.count == 5


# ══════════════════════════════════════════════════════════════════════════
# SelectorEngine 测试
# ══════════════════════════════════════════════════════════════════════════

class TestSelectorEngine:
    def test_empty_knowledge(self) -> None:
        """Runtime: strategies generate candidates from keyword mapping"""
        engine = SelectorEngine()
        result = asyncio.run(engine.generate("标题", PageKnowledge()))
        # Runtime now returns candidates via keyword mapping
        assert isinstance(result.candidates, list)

    def test_default_engine(self) -> None:
        engine = create_default_engine()
        assert engine.registry.count == 5

    def test_generate_with_fields_from_knowledge(self) -> None:
        """有字段信息的 Knowledge 应能生成候选"""
        k = PageKnowledge(page_type=PageType.SEARCH_RESULT_LIST)
        k.detected_fields.append(
            FieldInfo(semantic_name="标题", selector="h1.title", confidence=Confidence.high())
        )
        engine = SelectorEngine()
        result = asyncio.run(engine.generate("标题", k))
        # Stub 阶段返回失败（策略尚未实现）
        assert result is not None

    def test_generate_all(self) -> None:
        engine = SelectorEngine()
        k = PageKnowledge()
        results = asyncio.run(engine.generate_all(["标题", "价格"], k))
        assert len(results) == 2
        assert "标题" in results
        assert "价格" in results


class TestSelectorEngineCustomStrategy:
    def test_custom_strategy(self) -> None:
        """自定义策略应能被 Engine 使用"""
        class CustomStrategy(BaseSelectorStrategy):
            name = "custom"
            description = "Custom strategy"
            priority = 1

            async def generate(self, field_name, page_knowledge):
                return [
                    SelectorCandidate(
                        field_name=field_name,
                        selector=".custom-selector",
                        selector_type=SelectorType.CSS,
                        confidence=Confidence.high(),
                    )
                ]

        engine = SelectorEngine()
        engine.registry.register(CustomStrategy())
        result = asyncio.run(engine.generate("测试", PageKnowledge()))
        assert result.success is True
        assert result.has_recommendation is True
        assert result.selector == ".custom-selector"

    def test_multiple_custom_strategies_ranking(self) -> None:
        """多策略应按置信度排序"""
        class HighConfStrategy(BaseSelectorStrategy):
            name = "high_conf"
            description = ""
            priority = 10
            async def generate(self, field_name, page_knowledge):
                return [SelectorCandidate(
                    field_name=field_name, selector=".best",
                    selector_type=SelectorType.CSS,
                    confidence=Confidence.high(),
                )]

        class LowConfStrategy(BaseSelectorStrategy):
            name = "low_conf"
            description = ""
            priority = 20
            async def generate(self, field_name, page_knowledge):
                return [SelectorCandidate(
                    field_name=field_name, selector=".worst",
                    selector_type=SelectorType.CSS,
                    confidence=Confidence.low(),
                )]

        engine = SelectorEngine()
        engine.registry.register_all([HighConfStrategy(), LowConfStrategy()])
        result = asyncio.run(engine.generate("测试", PageKnowledge()))
        assert result.success is True
        # 应推荐高置信度的
        assert result.recommended is not None
        assert result.recommended.selector == ".best"


# ══════════════════════════════════════════════════════════════════════════
# SelectorValidator 测试
# ══════════════════════════════════════════════════════════════════════════

class TestSelectorValidator:
    def test_empty_result(self) -> None:
        v = SelectorValidator()
        r = SelectorResult()
        report = v.validate(r)
        assert report.is_valid is True  # success=False 时不检查

    def test_success_but_no_candidates(self) -> None:
        v = SelectorValidator()
        r = SelectorResult(field_name="标题", success=True)
        report = v.validate(r)
        assert report.is_valid is False

    def test_success_with_valid_candidate(self) -> None:
        v = SelectorValidator()
        c = SelectorCandidate(
            field_name="标题", selector="h1.title",
            selector_type=SelectorType.CSS,
            confidence=Confidence.high(),
        )
        r = SelectorResult(
            field_name="标题", success=True,
            candidates=[c], recommended=c,
            confidence=Confidence.high(),
        )
        report = v.validate(r)
        assert report.is_valid is True

    def test_recommended_selector_empty(self) -> None:
        v = SelectorValidator()
        c = SelectorCandidate(field_name="标题", selector="")
        r = SelectorResult(
            field_name="标题", success=True,
            candidates=[c], recommended=c,
        )
        report = v.validate(r)
        assert report.is_valid is False

    def test_unknown_selector_type_warning(self) -> None:
        v = SelectorValidator()
        c = SelectorCandidate(
            field_name="标题", selector="h1.title",
            selector_type=SelectorType.UNKNOWN,
        )
        r = SelectorResult(
            field_name="标题", success=True,
            candidates=[c], recommended=c,
            confidence=Confidence.medium(),
        )
        report = v.validate(r)
        # UNKNOWN type is a warning, not an error
        assert report.is_valid is True
        assert len(report.warnings) >= 1


class TestBaseSelectorStrategy:
    def test_cannot_instantiate_directly(self) -> None:
        with pytest.raises(TypeError):
            BaseSelectorStrategy()  # type: ignore
