"""AutoWorkflowEngine — 自动工作流引擎"""

from __future__ import annotations

from typing import Optional

from auto_workflow.manager import AutoWorkflowManager
from auto_workflow.strategy import AutoWorkflowStrategy, create_default_strategy
from auto_workflow.result import AutoWorkflowResult
from auto_workflow.context import AutoWorkflowContext


class AutoWorkflowEngine:
    def __init__(self, strategy: Optional[AutoWorkflowStrategy] = None) -> None:
        self._manager = AutoWorkflowManager(strategy=strategy)

    @property
    def manager(self) -> AutoWorkflowManager:
        return self._manager

    @property
    def context(self) -> Optional[AutoWorkflowContext]:
        return self._manager.context

    def create_workflow(
        self,
        site_name: str = "",
        entry_url: str = "",
        user_fields: Optional[list[str]] = None,
        keyword: str = "",
        output_format: str = "csv",
    ) -> AutoWorkflowContext:
        return self._manager.create_workflow(
            site_name=site_name, entry_url=entry_url,
            user_fields=user_fields, keyword=keyword,
            output_format=output_format,
        )

    async def run(self) -> AutoWorkflowResult:
        return await self._manager.run_to_completion()

    def transition(self, target_state: str) -> AutoWorkflowResult:
        from auto_workflow.models import AutoWorkflowState
        try:
            state = AutoWorkflowState(target_state)
        except ValueError:
            return AutoWorkflowResult.failed(f"无效状态: {target_state}")
        return self._manager.transition(state)


def create_default_engine() -> AutoWorkflowEngine:
    return AutoWorkflowEngine()
