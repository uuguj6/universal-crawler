"""
Tests for understanding/ — Understanding Engine 集成测试
"""

import asyncio

import pytest

from understanding.models import (
    PageType,
    PageKnowledge,
    UnderstandingResult,
    Confidence,
    ConfidenceLevel,
    FieldInfo,
    PaginationInfo,
    PaginationType,
)
from understanding.base import BaseUnderstanding
from understanding.classifier import StubPageClassifier, RuleBasedPageClassifier
from understanding.detectors import (
    StubFieldDetector,
    StubPaginationDetector,
    StubResourceDetector,
)
from understanding.engine import UnderstandingEngine, create_default_engine


class TestStubPageClassifier:
    def test_name(self) -> None:
        c = StubPageClassifier()
        assert c.name == "runtime_page_classifier"

    def test_classify_returns_unknown(self) -> None:
        c = StubPageClassifier()
        page_type, confidence = asyncio.run(c.classify("https://test.com"))
        assert page_type == PageType.UNKNOWN
        assert confidence.value == 0.0


class TestRuleBasedPageClassifier:
    def test_name(self) -> None:
        c = RuleBasedPageClassifier()
        assert c.name == "rule_based_page_classifier"

    def test_classify_returns_unknown(self) -> None:
        c = RuleBasedPageClassifier()
        page_type, confidence = asyncio.run(c.classify("https://test.com"))
        assert page_type == PageType.UNKNOWN


class TestStubFieldDetector:
    def test_name(self) -> None:
        d = StubFieldDetector()
        assert d.name == "runtime_field_detector"

    def test_detect_returns_empty(self) -> None:
        d = StubFieldDetector()
        fields = asyncio.run(d.detect_fields("https://test.com", ["标题", "价格"]))
        assert fields == []


class TestStubPaginationDetector:
    def test_name(self) -> None:
        d = StubPaginationDetector()
        assert d.name == "runtime_pagination_detector"

    def test_detect_returns_none(self) -> None:
        d = StubPaginationDetector()
        info = asyncio.run(d.detect_pagination("https://test.com"))
        assert info.type == PaginationType.NONE


class TestStubResourceDetector:
    def test_name(self) -> None:
        d = StubResourceDetector()
        assert d.name == "stub_resource_detector"

    def test_detect_returns_empty(self) -> None:
        d = StubResourceDetector()
        resources = asyncio.run(d.detect_resources("https://test.com"))
        assert resources == []


class TestUnderstandingEngine:
    def test_create_default(self) -> None:
        engine = create_default_engine()
        assert engine.name == "understanding_engine"
        assert engine.classifier is not None
        assert engine.field_detector is not None
        assert engine.pagination_detector is not None
        assert engine.resource_detector is not None

    def test_analyze_invalid_url(self) -> None:
        engine = UnderstandingEngine()
        result = asyncio.run(engine.analyze("not-a-url"))
        assert result.success is False
        assert "无效" in (result.error or "")

    def test_analyze_empty_url(self) -> None:
        engine = UnderstandingEngine()
        result = asyncio.run(engine.analyze(""))
        assert result.success is False

    def test_analyze_stub_returns_result(self) -> None:
        """Stub 分析返回 UnderstandingResult"""
        engine = UnderstandingEngine()
        result = asyncio.run(engine.analyze("https://test.com", ["标题"]))
        assert result is not None
        assert result.success is True
        assert result.knowledge is not None
        assert result.knowledge.page_type == PageType.UNKNOWN

    def test_analyze_with_user_fields(self) -> None:
        engine = UnderstandingEngine()
        result = asyncio.run(engine.analyze("https://test.com", ["标题", "价格"]))
        assert result.success is True

    def test_analyze_with_custom_detectors(self) -> None:
        """使用自定义检测器"""
        class CustomClassifier(StubPageClassifier):
            name = "custom_classifier"

        engine = UnderstandingEngine(
            classifier=CustomClassifier(),
        )
        assert engine.classifier.name == "custom_classifier"

    def test_validate_url(self) -> None:
        engine = UnderstandingEngine()
        assert asyncio.run(engine.validate_url("https://test.com")) is True
        assert asyncio.run(engine.validate_url("http://test.com")) is True
        assert asyncio.run(engine.validate_url("")) is False
        assert asyncio.run(engine.validate_url("ftp://test.com")) is False
        assert asyncio.run(engine.validate_url("not-a-url")) is False

    def test_properties(self) -> None:
        engine = UnderstandingEngine()
        assert engine.classifier is not None
        assert engine.field_detector is not None
        assert engine.pagination_detector is not None
        assert engine.resource_detector is not None


class TestBaseUnderstanding:
    def test_cannot_instantiate_directly(self) -> None:
        with pytest.raises(TypeError):
            BaseUnderstanding()  # type: ignore

    def test_validate_url_works(self) -> None:
        class TestUnderstanding(BaseUnderstanding):
            name = "test"
            description = "test"
            async def analyze(self, url, user_fields=None):
                return UnderstandingResult.failed("stub")

        u = TestUnderstanding()
        assert asyncio.run(u.validate_url("https://test.com")) is True
        assert asyncio.run(u.validate_url("")) is False


class TestCreateDefaultEngine:
    def test_default_engine_is_understanding_engine(self) -> None:
        engine = create_default_engine()
        assert isinstance(engine, UnderstandingEngine)
        assert engine.classifier is not None
        assert engine.field_detector.name is not None
        assert engine.pagination_detector.name is not None
        assert engine.resource_detector.name is not None
