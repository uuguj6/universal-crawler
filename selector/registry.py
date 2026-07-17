"""
Strategy Registry — 选择器策略注册中心

管理与 SelectorEngine 配合使用的策略注册。
注册中心与 Engine 分离，支持运行时动态增删策略。
"""

from __future__ import annotations

from typing import Optional

from selector.base import BaseSelectorStrategy
from selector.strategies import DEFAULT_STRATEGIES


class StrategyRegistry:
    """策略注册中心

    管理所有可用的选择器策略。
    Engine 通过 Registry 获取要执行的策略列表。

    Usage:
        registry = StrategyRegistry()
        registry.register(css_strategy)
        registry.register(xpath_strategy)

        for strategy in registry.sorted_strategies:
            candidates = await strategy.generate(field_name, knowledge)
    """

    def __init__(self) -> None:
        self._strategies: dict[str, BaseSelectorStrategy] = {}

    def register(self, strategy: BaseSelectorStrategy) -> None:
        """注册一条策略

        Args:
            strategy: BaseSelectorStrategy 实例

        Raises:
            TypeError: strategy 不是 BaseSelectorStrategy 实例
            ValueError: 名称重复
        """
        if not isinstance(strategy, BaseSelectorStrategy):
            raise TypeError(f"必须是 BaseSelectorStrategy 实例，收到 {type(strategy).__name__}")
        if not strategy.name:
            raise ValueError("策略必须有名称")
        if strategy.name in self._strategies:
            raise ValueError(f"策略名称已存在: {strategy.name}")
        self._strategies[strategy.name] = strategy

    def register_all(self, strategies: list[BaseSelectorStrategy]) -> None:
        """批量注册"""
        for s in strategies:
            self.register(s)

    def get(self, name: str) -> Optional[BaseSelectorStrategy]:
        """按名称获取策略"""
        return self._strategies.get(name)

    def has(self, name: str) -> bool:
        """检查策略是否存在"""
        return name in self._strategies

    def unregister(self, name: str) -> None:
        """注销策略"""
        self._strategies.pop(name, None)

    def clear(self) -> None:
        """清空所有策略"""
        self._strategies.clear()

    @property
    def sorted_strategies(self) -> list[BaseSelectorStrategy]:
        """按优先级排序的策略列表（升序）"""
        return sorted(self._strategies.values(), key=lambda s: s.priority)

    @property
    def count(self) -> int:
        return len(self._strategies)

    @property
    def names(self) -> list[str]:
        return list(self._strategies.keys())


def create_default_registry() -> StrategyRegistry:
    """创建默认的策略注册中心

    注册全部 5 种策略（Css / XPath / Attribute / Text / Hybrid）。

    Returns:
        StrategyRegistry 实例
    """
    registry = StrategyRegistry()
    for strategy in DEFAULT_STRATEGIES:
        registry.register(strategy)
    return registry
