"""AutoWorkflowManager — 自动工作流管理器"""

from __future__ import annotations

from datetime import datetime
from typing import Optional

from auto_workflow.models import (
    AutoWorkflowState, AutoWorkflowStatus,
    AutoWorkflowStep, AutoWorkflowHistory,
)
from auto_workflow.context import AutoWorkflowContext
from auto_workflow.result import AutoWorkflowResult
from auto_workflow.strategy import AutoWorkflowStrategy, create_default_strategy


class AutoWorkflowManager:
    def __init__(self, strategy: Optional[AutoWorkflowStrategy] = None) -> None:
        self._strategy = strategy or create_default_strategy()
        self._context: Optional[AutoWorkflowContext] = None

    @property
    def context(self) -> Optional[AutoWorkflowContext]:
        return self._context

    def create_workflow(
        self,
        site_name: str = "",
        entry_url: str = "",
        user_fields: Optional[list[str]] = None,
        keyword: str = "",
        output_format: str = "csv",
    ) -> AutoWorkflowContext:
        import uuid
        now = datetime.now()
        self._context = AutoWorkflowContext(
            workflow_id=f"wf_{uuid.uuid4().hex[:8]}",
            site_name=site_name,
            entry_url=entry_url,
            user_fields=user_fields or [],
            keyword=keyword,
            output_format=output_format,
            current_state=AutoWorkflowState.INIT,
            status=AutoWorkflowStatus.RUNNING,
            history=AutoWorkflowHistory(created_at=now),
        )
        return self._context

    def transition(self, target_state: AutoWorkflowState) -> AutoWorkflowResult:
        if not self._context:
            return AutoWorkflowResult.failed("没有活跃工作流")
        if not self._context.current_state.can_transition_to(target_state):
            return AutoWorkflowResult.failed(
                f"非法状态转换: {self._context.current_state.value} → {target_state.value}"
            )
        step = AutoWorkflowStep(state=target_state, started_at=datetime.now())
        self._context.history.add_step(step)
        self._context.current_state = target_state
        return AutoWorkflowResult.ok(summary=f"进入状态: {target_state.value}")

    async def run_to_completion(self) -> AutoWorkflowResult:
        if not self._context:
            return AutoWorkflowResult.failed("没有活跃工作流")
        while not self._context.is_terminal:
            if self._context.is_waiting_user:
                # 自动确认（Stub: 模拟用户确认）
                self._context.current_state = AutoWorkflowState.RUNNING
            next_state = self._strategy.decide_next(
                self._context.current_state, self._context
            )
            if not self._context.current_state.can_transition_to(next_state):
                self._fail("无法继续推进工作流")
                return AutoWorkflowResult.failed("工作流卡住")
            self._context.current_state = next_state
            step = AutoWorkflowStep(state=next_state, status=AutoWorkflowStatus.SUCCESS,
                                     started_at=datetime.now(),
                                     completed_at=datetime.now())
            self._context.history.add_step(step)
        self._context.status = AutoWorkflowStatus.SUCCESS
        now = datetime.now()
        self._context.history.completed_at = now
        self._context.history.total_duration_ms = (
            (now - (self._context.history.created_at or now)).total_seconds() * 1000
        )
        return AutoWorkflowResult.ok(summary="工作流完成", data={
            "workflow_id": self._context.workflow_id,
            "site_name": self._context.site_name,
        })

    def _record_step(self, status: AutoWorkflowStatus) -> None:
        if self._context and self._context.history.steps:
            self._context.history.steps[-1].status = status
            self._context.history.steps[-1].completed_at = datetime.now()

    def _fail(self, error: str) -> None:
        if self._context:
            self._context.status = AutoWorkflowStatus.FAILED
            self._context.current_state = AutoWorkflowState.FAILED
            self._context.errors.append(error)
            self._record_step(AutoWorkflowStatus.FAILED)
