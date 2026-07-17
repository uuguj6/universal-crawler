"""AutoWorkflowStrategy — 工作流策略（Stub）"""

from __future__ import annotations

from auto_workflow.models import AutoWorkflowState
from auto_workflow.context import AutoWorkflowContext


class AutoWorkflowStrategy:
    """工作流策略

    决定工作流下一个应该进入什么状态。
    当前为 Stub。
    """

    def decide_next(
        self,
        current_state: AutoWorkflowState,
        context: "AutoWorkflowContext" = None,
    ) -> AutoWorkflowState:
        mapping = {
            AutoWorkflowState.INIT: AutoWorkflowState.ANALYZING,
            AutoWorkflowState.ANALYZING: AutoWorkflowState.UNDERSTANDING,
            AutoWorkflowState.UNDERSTANDING: AutoWorkflowState.BUILDING_SELECTOR,
            AutoWorkflowState.BUILDING_SELECTOR: AutoWorkflowState.PREVIEWING,
            AutoWorkflowState.PREVIEWING: AutoWorkflowState.WAITING_CONFIRM,
            AutoWorkflowState.WAITING_CONFIRM: AutoWorkflowState.RUNNING,
            AutoWorkflowState.RUNNING: AutoWorkflowState.EXPORTING,
            AutoWorkflowState.EXPORTING: AutoWorkflowState.FINISHED,
        }
        return mapping.get(current_state, AutoWorkflowState.FAILED)

    def should_ask_user(self, state: AutoWorkflowState) -> bool:
        return state == AutoWorkflowState.WAITING_CONFIRM


def create_default_strategy() -> AutoWorkflowStrategy:
    return AutoWorkflowStrategy()
