"""
Base Selector Strategy — 选择器策略抽象基类

所有选择器生成策略必须继承此类。
策略负责从 PageKnowledge 生成 SelectorCandidate。

当前实现为接口定义（Stub）。
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Optional

from understanding.models import PageKnowledge
from selector.models import SelectorCandidate


class BaseSelectorStrategy(ABC):
    """选择器策略抽象基类

    每种选择器策略（CSS / XPath / Attribute / Text / Hybrid）继承此类。
    策略只负责生成候选，不做排序和推荐。

    Usage:
        class MyCssStrategy(BaseSelectorStrategy):
            name = "my_css"
            description = "My CSS strategy"
            priority = 10

            async def generate(self, field_name, page_knowledge):
                if page_knowledge.has_list:
                    return [SelectorCandidate(...)]
                return []
    """

    name: str = ""
    """策略名称（唯一标识）"""
    description: str = ""
    """策略描述"""
    priority: int = 100
    """策略优先级（数值越小越优先，影响 Engine 的执行顺序）"""

    @abstractmethod
    async def generate(
        self,
        field_name: str,
        page_knowledge: PageKnowledge,
    ) -> list[SelectorCandidate]:
        """根据 PageKnowledge 生成选择器候选

        Args:
            field_name: 要生成选择器的字段名称
            page_knowledge: Understanding Engine 输出的页面知识

        Returns:
            SelectorCandidate 列表（可能为空）
        """
        ...

    def should_skip(self, page_knowledge: PageKnowledge) -> bool:
        """判断是否应跳过此策略

        子类可重写以在特定条件下跳过执行。
        """
        return False

    def __str__(self) -> str:
        return f"{self.__class__.__name__}(name={self.name}, priority={self.priority})"
