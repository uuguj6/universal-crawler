"""
understanding.adapters — 理解层适配器

包含：
    - AnalyzerAdapter: 调用 V1 Analyzer 并转换为 PageKnowledge
    - KnowledgeBuilder: DOM → PageKnowledge 转换器
    - KnowledgeValidator: PageKnowledge 完整性校验器
"""

from understanding.adapters.analyzer_adapter import (
    AnalyzerAdapter,
    AnalyzerAdapterResult,
)
from understanding.adapters.knowledge_builder import (
    KnowledgeBuilder,
    DomNode,
)
from understanding.adapters.knowledge_validator import (
    KnowledgeValidator,
    ValidationReport,
    ValidationIssue,
)

__all__ = [
    "AnalyzerAdapter",
    "AnalyzerAdapterResult",
    "KnowledgeBuilder",
    "DomNode",
    "KnowledgeValidator",
    "ValidationReport",
    "ValidationIssue",
]
