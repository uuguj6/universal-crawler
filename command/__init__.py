"""
command — 统一 Command 层

这是整个 Universal Crawler 的命令层模块。
所有用户输入（自然语言、CLI、API、MCP）最终都转换为 Command。

Command 层是 Interface Layer 与 Workflow Layer 之间的唯一桥梁。
从此，整个系统只认识 Command，不认识任何其他输入格式。

使用流程:
    from command import Command, CommandType, parse, validate, dispatch

    # 解析自然语言 → Command
    cmd = parse("新网站 淘宝 https://taobao.com 字段：标题、价格 输出：Excel")

    # 校验 Command 合法性
    result = validate(cmd)
    if not result.is_valid:
        print(result.errors)
        return

    # 派发 Command → Workflow
    workflow_name = dispatch(cmd)
"""

from command.models import (
    Command,
    CommandType,
    CommandStatus,
    CommandParams,
    CommandMetadata,
    CommandSource,
)
from command.schema import (
    URL,
    Field,
    Resource,
    ResourceType,
    Output,
    OutputFormat,
    Keyword,
    Params,
    Status,
    Metadata,
    validate_url,
    validate_output_format,
    validate_fields,
)
from command.parser import (
    parse,
    parse_from_cli,
    Parser,
    ParseError,
    DSL_PATTERNS,
)
from command.validator import (
    validate,
    ValidationResult,
    ValidationError,
)
from command.dispatcher import (
    dispatch,
    Dispatcher,
    WorkflowRouting,
)

__all__ = [
    # 核心类型
    "Command",
    "CommandType",
    "CommandStatus",
    "CommandParams",
    "CommandMetadata",
    "CommandSource",

    # Schema 类型
    "URL",
    "Field",
    "Resource",
    "ResourceType",
    "Output",
    "OutputFormat",
    "Keyword",
    "Params",
    "Status",
    "Metadata",

    # Schema 校验函数
    "validate_url",
    "validate_output_format",
    "validate_fields",

    # Parser
    "parse",
    "parse_from_cli",
    "Parser",
    "ParseError",
    "DSL_PATTERNS",

    # Validator
    "validate",
    "ValidationResult",
    "ValidationError",

    # Dispatcher
    "dispatch",
    "Dispatcher",
    "WorkflowRouting",
]
