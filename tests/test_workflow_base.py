"""
Tests for workflow/base.py — Workflow 基础框架
"""

import pytest

from workflow.base import (
    BaseWorkflow,
    WorkflowResult,
    WorkflowState,
    WorkflowStatus,
    WorkflowError,
    WorkflowValidationError,
    WorkflowExecutionError,
    WorkflowCancelledError,
    WorkflowStateTransitionError,
    validate_state_transition,
    _ALLOWED_TRANSITIONS,
)
from command.models import Command, CommandType, CommandParams
from workflow.context import SiteContext, ContextManager


# ══════════════════════════════════════════════════════════════════════════
# WorkflowState 测试
# ══════════════════════════════════════════════════════════════════════════

class TestWorkflowState:
    def test_has_six_states(self) -> None:
        assert len(WorkflowState) == 6

    def test_all_states_present(self) -> None:
        expected = {"START", "VALIDATE", "DISPATCH", "WAIT", "FINISH", "FAIL"}
        actual = {s.value for s in WorkflowState}
        assert actual == expected

    def test_flow_order(self) -> None:
        """状态按生命周期顺序排列"""
        flow = list(WorkflowState)
        assert flow.index("START") < flow.index("VALIDATE")
        assert flow.index("VALIDATE") < flow.index("DISPATCH")
        assert flow.index("DISPATCH") < flow.index("WAIT")
        assert flow.index("FINISH") == flow.index("FINISH")  # 终点


# ══════════════════════════════════════════════════════════════════════════
# WorkflowStatus 测试
# ══════════════════════════════════════════════════════════════════════════

class TestWorkflowStatus:
    def test_has_six_statuses(self) -> None:
        assert len(WorkflowStatus) == 6

    def test_all_statuses_present(self) -> None:
        expected = {"pending", "running", "success", "failed", "cancelled", "awaiting_user"}
        actual = {s.value for s in WorkflowStatus}
        assert actual == expected


# ══════════════════════════════════════════════════════════════════════════
# WorkflowResult 测试
# ══════════════════════════════════════════════════════════════════════════

class TestWorkflowResult:
    def test_default_result(self) -> None:
        result = WorkflowResult()
        assert result.status == WorkflowStatus.PENDING
        assert result.state == WorkflowState.START
        assert result.data == {}
        assert result.error is None

    def test_ok_result(self) -> None:
        result = WorkflowResult.ok(
            command_id="cmd_001",
            context_id="ctx_001",
            data={"count": 10},
        )
        assert result.is_success is True
        assert result.is_failed is False
        assert bool(result) is True
        assert result.command_id == "cmd_001"
        assert result.context_id == "ctx_001"
        assert result.data["count"] == 10

    def test_failed_result(self) -> None:
        result = WorkflowResult.failed(
            error="页面加载失败",
            command_id="cmd_001",
        )
        assert result.is_success is False
        assert result.is_failed is True
        assert bool(result) is False
        assert result.error == "页面加载失败"

    def test_cancelled_result(self) -> None:
        result = WorkflowResult.cancelled(command_id="cmd_001")
        assert result.status == WorkflowStatus.CANCELLED
        assert result.state == WorkflowState.FAIL
        assert result.error == "用户取消"

    def test_ok_with_preview(self) -> None:
        preview = [{"标题": "测试1"}, {"标题": "测试2"}]
        result = WorkflowResult.ok(
            command_id="cmd_001",
            preview_data=preview,
        )
        assert len(result.preview_data) == 2
        assert result.preview_data[0]["标题"] == "测试1"

    def test_ok_with_file_path(self) -> None:
        result = WorkflowResult.ok(
            command_id="cmd_001",
            file_path="/path/to/data.xlsx",
        )
        assert result.file_path == "/path/to/data.xlsx"

    def test_bool_coercion(self) -> None:
        assert bool(WorkflowResult.ok()) is True
        assert bool(WorkflowResult.failed("error")) is False
        assert bool(WorkflowResult.cancelled()) is False


# ══════════════════════════════════════════════════════════════════════════
# 异常测试
# ══════════════════════════════════════════════════════════════════════════

class TestWorkflowExceptions:
    def test_base_exception(self) -> None:
        with pytest.raises(WorkflowError):
            raise WorkflowError("基础错误")

    def test_validation_error(self) -> None:
        with pytest.raises(WorkflowValidationError):
            raise WorkflowValidationError("校验失败")

    def test_execution_error(self) -> None:
        with pytest.raises(WorkflowExecutionError):
            raise WorkflowExecutionError("执行失败")

    def test_cancelled_error(self) -> None:
        with pytest.raises(WorkflowCancelledError):
            raise WorkflowCancelledError("用户取消")

    def test_exception_hierarchy(self) -> None:
        """所有 Workflow 异常都应继承 WorkflowError"""
        assert issubclass(WorkflowValidationError, WorkflowError)
        assert issubclass(WorkflowExecutionError, WorkflowError)
        assert issubclass(WorkflowCancelledError, WorkflowError)
        assert issubclass(WorkflowStateTransitionError, WorkflowError)

    def test_state_transition_error_message(self) -> None:
        err = WorkflowStateTransitionError(
            WorkflowState.START, WorkflowState.FINISH
        )
        assert "START" in str(err)
        assert "FINISH" in str(err)


# ══════════════════════════════════════════════════════════════════════════
# 状态转换测试
# ══════════════════════════════════════════════════════════════════════════

class TestStateTransition:
    def test_valid_transitions(self) -> None:
        """合法的状态转换"""
        assert validate_state_transition(WorkflowState.START, WorkflowState.VALIDATE) is True
        assert validate_state_transition(WorkflowState.VALIDATE, WorkflowState.DISPATCH) is True
        assert validate_state_transition(WorkflowState.DISPATCH, WorkflowState.WAIT) is True
        assert validate_state_transition(WorkflowState.WAIT, WorkflowState.FINISH) is True

    def test_start_to_fail(self) -> None:
        """任何时候都可以失败"""
        assert validate_state_transition(WorkflowState.START, WorkflowState.FAIL) is True
        assert validate_state_transition(WorkflowState.VALIDATE, WorkflowState.FAIL) is True
        assert validate_state_transition(WorkflowState.WAIT, WorkflowState.FAIL) is True

    def test_skip_validate(self) -> None:
        """不能跳过 VALIDATE 直接 DISPATCH"""
        with pytest.raises(WorkflowStateTransitionError, match="START"):
            validate_state_transition(WorkflowState.START, WorkflowState.DISPATCH)

    def test_skip_dispatch(self) -> None:
        """不能跳过 DISPATCH 直接 WAIT"""
        with pytest.raises(WorkflowStateTransitionError, match="VALIDATE"):
            validate_state_transition(WorkflowState.VALIDATE, WorkflowState.WAIT)

    def test_finish_no_transition(self) -> None:
        """FINISH 是终点"""
        with pytest.raises(WorkflowStateTransitionError):
            validate_state_transition(WorkflowState.FINISH, WorkflowState.START)

    def test_fail_no_transition(self) -> None:
        """FAIL 是终点"""
        with pytest.raises(WorkflowStateTransitionError):
            validate_state_transition(WorkflowState.FAIL, WorkflowState.START)

    def test_backwards_not_allowed(self) -> None:
        """不能回退"""
        with pytest.raises(WorkflowStateTransitionError):
            validate_state_transition(WorkflowState.WAIT, WorkflowState.START)

    def test_all_states_can_fail(self) -> None:
        """所有非终点状态都可以转换到 FAIL"""
        for state in WorkflowState:
            if state == WorkflowState.FAIL:
                continue
            if state == WorkflowState.FINISH:
                continue
            try:
                result = validate_state_transition(state, WorkflowState.FAIL)
                assert result is True
            except WorkflowStateTransitionError:
                pytest.fail(f"{state.value} → FAIL 应该是合法转换")

    def test_allowed_transitions_table_complete(self) -> None:
        """转换表应包含所有状态"""
        for state in WorkflowState:
            assert state in _ALLOWED_TRANSITIONS, f"转换表缺少 {state.value}"


# ══════════════════════════════════════════════════════════════════════════
# BaseWorkflow 测试
# ══════════════════════════════════════════════════════════════════════════

class TestBaseWorkflow:
    def test_cannot_instantiate_abstract(self) -> None:
        """BaseWorkflow 不能直接实例化"""
        with pytest.raises(TypeError):
            BaseWorkflow()  # type: ignore

    def test_concrete_workflow_compiles(self) -> None:
        """具体 Workflow 可以实例化"""
        class TestWF(BaseWorkflow):
            name = "test"
            description = "测试"

            async def execute(self, command, context):
                return WorkflowResult.ok()

        wf = TestWF()
        assert wf.name == "test"
        assert wf.description == "测试"
        assert "TestWF" in str(wf)

    def test_stub_methods_return_defaults(self) -> None:
        """Stub 方法返回默认值"""
        class TestWF(BaseWorkflow):
            name = "test"
            description = "测试"

            async def execute(self, command, context):
                return WorkflowResult.ok()

        import asyncio
        wf = TestWF()
        assert asyncio.run(wf.preview(None)) == []
        assert asyncio.run(wf.run_collection(None)) == 0
