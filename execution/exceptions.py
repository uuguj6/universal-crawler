"""
Execution Exceptions — 统一执行异常
"""


class ExecutionError(Exception):
    """执行引擎基础异常"""
    pass


class PlanCreationError(ExecutionError):
    """执行计划创建失败"""
    pass


class PlanExecutionError(ExecutionError):
    """执行计划执行失败"""
    def __init__(self, message: str, *, step: str = "") -> None:
        self.step = step
        super().__init__(f"{message} (step: {step})" if step else message)


class ScheduleError(ExecutionError):
    """调度异常"""
    pass


class RetryExhaustedError(ExecutionError):
    """重试耗尽"""
    def __init__(self, message: str, *, retries: int = 0) -> None:
        self.retries = retries
        super().__init__(f"{message} (重试 {retries} 次后失败)" if retries else message)
