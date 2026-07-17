"""RecoveryRegistry — 恢复策略注册中心"""

from __future__ import annotations

from typing import Optional

from recovery.strategy import RecoveryStrategy


class RecoveryRegistry:
    def __init__(self) -> None:
        self._strategies: dict[str, RecoveryStrategy] = {}

    def register(self, strategy: RecoveryStrategy) -> None:
        if not strategy.name:
            raise ValueError("Strategy 必须有名称")
        self._strategies[strategy.name] = strategy

    def get(self, name: str) -> Optional[RecoveryStrategy]:
        return self._strategies.get(name)

    def has(self, name: str) -> bool:
        return name in self._strategies

    def unregister(self, name: str) -> None:
        self._strategies.pop(name, None)

    def clear(self) -> None:
        self._strategies.clear()

    @property
    def count(self) -> int:
        return len(self._strategies)

    @property
    def names(self) -> list[str]:
        return list(self._strategies.keys())

    def register_defaults(self) -> None:
        from recovery.strategy import DEFAULT_STRATEGIES
        for s in DEFAULT_STRATEGIES:
            self.register(s)
