"""
Analyzer Adapter — V1 Analyzer 桥接层

负责调用现有的 V1 Analyzer (scripts/analyzer.py)，
将其输出的 DOM 树转换为 V2 的 PageKnowledge。

设计原则:
    - 不修改 Analyzer 的任何代码
    - 不改变 Analyzer 的输出格式
    - 所有转换逻辑在 Adapter 中完成
    - Adapter 同时调用 Builder 和 Validator

数据流:
    Workflow
        ↓
    AnalyzerAdapter.analyze(url, user_fields)
        ↓
    scripts/analyzer.analyze(url) → DOM tree (list[dict])
        ↓
    KnowledgeBuilder.build(dom_tree) → PageKnowledge
        ↓
    KnowledgeValidator.validate(knowledge) → ValidationReport
        ↓
    UnderstandingResult → Workflow
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Optional

from understanding.models import (
    PageKnowledge,
    UnderstandingResult,
    UnderstandingMetadata,
    PageType,
    Confidence,
)
from understanding.adapters.knowledge_builder import KnowledgeBuilder
from understanding.adapters.knowledge_validator import (
    KnowledgeValidator,
    ValidationReport,
)


@dataclass
class AnalyzerAdapterResult:
    """Analyzer Adapter 的执行结果

    包含转换后的 PageKnowledge 和校验报告。
    """
    success: bool = False
    """是否成功"""
    knowledge: Optional[PageKnowledge] = None
    """转换后的 PageKnowledge"""
    validation: Optional[ValidationReport] = None
    """知识校验报告"""
    raw_dom: Optional[list[dict[str, Any]]] = None
    """原始 DOM 树（调试用）"""
    error: Optional[str] = None
    """错误信息"""
    duration_ms: float = 0.0
    """总耗时（毫秒）"""

    def __bool__(self) -> bool:
        return self.success


class AnalyzerAdapter:
    """Analyzer Adapter

    调用 V1 Analyzer 并将 DOM 输出转换为 PageKnowledge。

    Usage:
        adapter = AnalyzerAdapter()
        result = await adapter.analyze(
            url="https://taobao.com",
            user_fields=["标题", "价格"],
        )
        if result:
            knowledge = result.knowledge
            print(knowledge.page_type)
            print(knowledge.detected_fields)

    Integration with UnderstandingEngine:
        engine = UnderstandingEngine()
        # engine 内部可以调用 adapter 获取真实数据
    """

    def __init__(
        self,
        builder: Optional[KnowledgeBuilder] = None,
        validator: Optional[KnowledgeValidator] = None,
    ) -> None:
        self._builder = builder or KnowledgeBuilder()
        self._validator = validator or KnowledgeValidator()

    # ── 属性 ──────────────────────────────────────────────────────────

    @property
    def builder(self) -> KnowledgeBuilder:
        return self._builder

    @property
    def validator(self) -> KnowledgeValidator:
        return self._validator

    # ── 核心方法 ──────────────────────────────────────────────────────

    async def analyze(
        self,
        url: str,
        user_fields: Optional[list[str]] = None,
        timeout: int = 30,
    ) -> AnalyzerAdapterResult:
        """执行完整的分析流程: Analyzer → Builder → Validator

        Args:
            url: 目标页面 URL
            user_fields: 用户期望的字段列表（可选）
            timeout: 页面加载超时秒数

        Returns:
            AnalyzerAdapterResult 对象
        """
        start = datetime.now()

        # 1. 调用 Analyzer 获取 DOM 树
        try:
            dom_tree = await self._call_analyzer(url, timeout)
        except Exception as e:
            return AnalyzerAdapterResult(
                success=False,
                error=f"Analyzer 调用失败: {e}",
            )

        if not dom_tree:
            return AnalyzerAdapterResult(
                success=False,
                error="Analyzer 返回空 DOM 树",
                raw_dom=dom_tree,
            )

        # 2. Builder: DOM → PageKnowledge
        try:
            knowledge = self._builder.build(
                dom_tree=dom_tree,
                url=url,
                user_fields=user_fields or [],
            )
        except Exception as e:
            return AnalyzerAdapterResult(
                success=False,
                error=f"Knowledge 构建失败: {e}",
                raw_dom=dom_tree,
            )

        # 3. Validator: 校验 Knowledge
        try:
            report = self._validator.validate(
                knowledge=knowledge,
                user_fields=user_fields,
            )
        except Exception as e:
            report = ValidationReport(is_valid=False)

        delta = (datetime.now() - start).total_seconds() * 1000

        return AnalyzerAdapterResult(
            success=report.is_valid if report else True,
            knowledge=knowledge,
            validation=report,
            raw_dom=dom_tree,
            duration_ms=delta,
        )

    # ── 私有方法 ─────────────────────────────────────────────────────

    async def _call_analyzer(
        self,
        url: str,
        timeout: int = 30,
    ) -> list[dict[str, Any]]:
        """调用 V1 Analyzer 获取 DOM 树

        尝试导入并调用 scripts/analyzer.analyze()。
        如果 Analyzer 不可用（如缺少 Playwright），尝试使用模拟 DOM。

        Args:
            url: 目标 URL
            timeout: 超时秒数

        Returns:
            DOM 树（list of dicts）
        """
        try:
            from scripts.analyzer import analyze as analyzer_analyze
            return await analyzer_analyze(url, timeout)
        except ImportError as e:
            raise RuntimeError(f"Analyzer 不可用（需要安装 Playwright）: {e}")
        except Exception as e:
            raise RuntimeError(f"Analyzer 执行失败: {e}")
