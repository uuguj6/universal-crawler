"""RecoveryStrategy — 恢复策略接口与实现（Stub）

策略链（按优先级）:
  1. RetryStepStrategy     — 重试当前步骤（检查 retry_count < max_retries）
  2. ReanalyzeStrategy     — 重新分析页面（检查 error 包含 selector/field + retry_count < max_retries）
  3. RebuildSelectorStrategy — 重建选择器（检查 error 包含 selector + retry_count < max_retries）
  4. AskUserStrategy       — 询问用户（检查 retry_count >= max_retries）
  5. StopWorkflowStrategy  — 停止工作流（兜底）
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Optional

from recovery.models import RecoveryAction, RecoveryRequest, RecoveryResult, RecoveryStatus


class RecoveryStrategy(ABC):
    """恢复策略接口"""
    name: str = ""
    description: str = ""

    @abstractmethod
    def can_handle(self, request: RecoveryRequest) -> bool:
        ...

    @abstractmethod
    async def recover(self, request: RecoveryRequest) -> RecoveryResult:
        ...

    async def evaluate(self, request: RecoveryRequest) -> RecoveryResult:
        return await self.recover(request)


class RetryStepStrategy(RecoveryStrategy):
    name = "retry_step"
    description = "重试当前步骤"

    def can_handle(self, request: RecoveryRequest) -> bool:
        return request.retry_count < request.policy.max_retries

    async def recover(self, request: RecoveryRequest) -> RecoveryResult:
        return RecoveryResult.retry(
            message=f"重试步骤 (第 {request.retry_count + 1}/{request.policy.max_retries} 次)",
            retry_count=request.retry_count + 1,
        )


class ReanalyzeStrategy(RecoveryStrategy):
    name = "reanalyze"
    description = "重新分析页面"

    def can_handle(self, request: RecoveryRequest) -> bool:
        if request.retry_count >= request.policy.max_retries:
            return False
        return "selector" in request.error.lower() or "field" in request.error.lower()

    async def recover(self, request: RecoveryRequest) -> RecoveryResult:
        return RecoveryResult.retry(message="重新分析页面")


class RebuildSelectorStrategy(RecoveryStrategy):
    name = "rebuild_selector"
    description = "重建选择器"

    def can_handle(self, request: RecoveryRequest) -> bool:
        if request.retry_count >= request.policy.max_retries:
            return False
        return "selector" in request.error.lower()

    async def recover(self, request: RecoveryRequest) -> RecoveryResult:
        return RecoveryResult.retry(message="重建选择器")


class AskUserStrategy(RecoveryStrategy):
    name = "ask_user"
    description = "询问用户"

    def can_handle(self, request: RecoveryRequest) -> bool:
        return request.retry_count >= request.policy.max_retries

    async def recover(self, request: RecoveryRequest) -> RecoveryResult:
        return RecoveryResult.ask_user("重试已达上限，需要用户指示")


class StopWorkflowStrategy(RecoveryStrategy):
    name = "stop"
    description = "停止工作流"

    def can_handle(self, request: RecoveryRequest) -> bool:
        return True

    async def recover(self, request: RecoveryRequest) -> RecoveryResult:
        return RecoveryResult.stop(error=request.error)


# 默认策略列表（按优先级排列）
DEFAULT_STRATEGIES: list[RecoveryStrategy] = [
    RetryStepStrategy(),
    ReanalyzeStrategy(),
    RebuildSelectorStrategy(),
    AskUserStrategy(),
    StopWorkflowStrategy(),
]
