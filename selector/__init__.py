"""
selector — Selector Framework

负责将 PageKnowledge 转换为具体的 Selector 候选。
Workflow 只能通过 SelectorEngine 获取选择器，不得直接操作。

当前实现为框架（Stub），具体选择器算法将在后续 Milestone 中实现。
"""

from selector.models import (
    SelectorType,
    StrategyName,
    SelectorCandidate,
    SelectorResult,
    SelectorMetadata,
)
from selector.base import (
    BaseSelectorStrategy,
)
from selector.strategies import (
    CssSelectorStrategy,
    XPathSelectorStrategy,
    AttributeSelectorStrategy,
    TextSelectorStrategy,
    HybridSelectorStrategy,
    DEFAULT_STRATEGIES,
)
from selector.engine import (
    SelectorEngine,
    create_default_engine,
)
from selector.validator import (
    SelectorValidator,
    SelectorValidationReport,
)
from selector.registry import (
    StrategyRegistry,
    create_default_registry,
)

__all__ = [
    "SelectorType",
    "StrategyName",
    "SelectorCandidate",
    "SelectorResult",
    "SelectorMetadata",
    "BaseSelectorStrategy",
    "CssSelectorStrategy",
    "XPathSelectorStrategy",
    "AttributeSelectorStrategy",
    "TextSelectorStrategy",
    "HybridSelectorStrategy",
    "DEFAULT_STRATEGIES",
    "SelectorEngine",
    "create_default_engine",
    "SelectorValidator",
    "SelectorValidationReport",
    "StrategyRegistry",
    "create_default_registry",
]
