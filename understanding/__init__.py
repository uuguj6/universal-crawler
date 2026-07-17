"""
understanding — Page Understanding Engine

负责分析页面结构、推断字段选择器、检测翻页方式。
Workflow 只能通过 PageKnowledge 获取页面信息，不得直接读取 DOM。

当前实现为框架（Stub），具体识别逻辑将在后续 Milestone 中实现。
"""

from understanding.models import (
    PageType,
    ListType,
    Technology,
    DataType,
    PaginationType,
    ResourceFormat,
    LinkTarget,
    ConfidenceLevel,
    Confidence,
    FieldInfo,
    PaginationInfo,
    ResourceInfo,
    LinkInfo,
    UnderstandingMetadata,
    PageKnowledge,
    UnderstandingResult,
)
from understanding.base import (
    BaseUnderstanding,
    PageClassifier,
    FieldDetector,
    PaginationDetector,
    ResourceDetector,
)
from understanding.classifier import (
    StubPageClassifier,
    RuleBasedPageClassifier,
    DEFAULT_CLASSIFIER,
)
from understanding.detectors import (
    StubFieldDetector,
    StubPaginationDetector,
    StubResourceDetector,
    DEFAULT_FIELD_DETECTOR,
    DEFAULT_PAGINATION_DETECTOR,
    DEFAULT_RESOURCE_DETECTOR,
)
from understanding.engine import (
    UnderstandingEngine,
    create_default_engine,
)

__all__ = [
    # Enums
    "PageType",
    "ListType",
    "Technology",
    "DataType",
    "PaginationType",
    "ResourceFormat",
    "LinkTarget",
    "ConfidenceLevel",
    # Core types
    "Confidence",
    "FieldInfo",
    "PaginationInfo",
    "ResourceInfo",
    "LinkInfo",
    "UnderstandingMetadata",
    "PageKnowledge",
    "UnderstandingResult",
    # Interfaces
    "BaseUnderstanding",
    "PageClassifier",
    "FieldDetector",
    "PaginationDetector",
    "ResourceDetector",
    # Stubs
    "StubPageClassifier",
    "RuleBasedPageClassifier",
    "StubFieldDetector",
    "StubPaginationDetector",
    "StubResourceDetector",
    # Defaults
    "DEFAULT_CLASSIFIER",
    "DEFAULT_FIELD_DETECTOR",
    "DEFAULT_PAGINATION_DETECTOR",
    "DEFAULT_RESOURCE_DETECTOR",
    # Engine
    "UnderstandingEngine",
    "create_default_engine",
]
