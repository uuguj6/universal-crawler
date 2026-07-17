"""
Pipeline Exceptions — 统一异常层次

所有通过 Pipeline 执行的流程必须经过此异常体系。
Pipeline 保证所有异常被捕获并以统一格式返回，不会抛出未处理异常。
"""

from __future__ import annotations


class PipelineError(Exception):
    """Pipeline 基础异常

    所有 Pipeline 异常的基类。
    """
    def __init__(self, message: str, *, source: str = "") -> None:
        self.source = source
        super().__init__(message)


class ParseError(PipelineError):
    """DSL 解析失败

    输入的自然语言无法被识别为有效的 DSL 指令。
    """
    def __init__(self, message: str, *, origin: str = "") -> None:
        self.origin = origin
        super().__init__(message, source="parse")


class ValidationError(PipelineError):
    """Command 校验失败

    解析后的 Command 缺少必要参数或参数格式不合法。
    """
    def __init__(self, message: str, *, field: str = "") -> None:
        self.field = field
        super().__init__(message, source="validation")


class DispatchError(PipelineError):
    """Workflow 派发失败

    CommandType 在 Registry 中未找到对应的 Workflow。
    """
    def __init__(self, message: str, *, command_type: str = "") -> None:
        self.command_type = command_type
        super().__init__(message, source="dispatch")


class ExecutionError(PipelineError):
    """Workflow 执行失败

    Workflow 在执行过程中发生了错误。
    """
    def __init__(self, message: str, *, workflow: str = "") -> None:
        self.workflow = workflow
        super().__init__(message, source="execution")


class UnderstandingError(PipelineError):
    """页面理解失败

    Understanding Engine 在分析页面时发生了错误。
    """
    def __init__(self, message: str, *, url: str = "") -> None:
        self.url = url
        super().__init__(message, source="understanding")
