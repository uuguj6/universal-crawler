"""
Command Dispatcher — Command → Workflow 分发器

Dispatcher 接收已校验的 Command，根据 CommandType 路由到对应的 Workflow。

注意：本模块只做路由，不执行任何 Workflow。
Workflow 的实际实现在 workflow/ 目录中（Milestone 3+）。

当前状态：
    - 路由映射已定义
    - 预留了 Workflow 接口
    - 不执行任何 Workflow 逻辑
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional

from command.models import Command, CommandType, CommandStatus


@dataclass
class WorkflowRouting:
    """Workflow 路由信息

    描述一个 Command 应该被派发到哪个 Workflow。
    """
    command_id: str
    """Command 的唯一标识"""
    command_type: CommandType
    """Command 类型"""
    workflow_name: str
    """目标 Workflow 名称（对应 workflow/ 目录下的模块名）"""
    workflow_description: str
    """Workflow 简要描述"""
    is_implemented: bool = False
    """Workflow 是否已实现（Milestone 3+ 后全部为 True）"""


# Workflow 注册表
# key: CommandType
# value: (workflow_name, description)
_WORKFLOW_REGISTRY: dict[CommandType, tuple[str, str]] = {
    CommandType.CREATE_SITE: (
        "create_site",
        "一键建站：分析页面 → 推断选择器 → 填充配置 → Debug → Preview",
    ),
    CommandType.DEBUG: (
        "debug",
        "调试采集：加载已有配置 → 抓取 2 条预览 → 展示数据",
    ),
    CommandType.FULL_RUN: (
        "full_run",
        "全量采集：加载已有配置 → 全量抓取 → 保存文件",
    ),
    CommandType.CHANGE_KEYWORD: (
        "change_keyword",
        "换词重采：更新关键词 → 执行全量采集",
    ),
    CommandType.REANALYZE: (
        "reanalyze",
        "增量更新：重新分析页面 → 更新选择器 → Debug",
    ),
    CommandType.REBUILD: (
        "rebuild",
        "完全重建：备份 → 完整重建 → 对比差异",
    ),
    CommandType.EXPORT: (
        "export",
        "格式转换：读取已有数据 → 转换格式 → 保存文件",
    ),
}


def dispatch(command: Command) -> WorkflowRouting:
    """派发 Command 到对应的 Workflow

    本函数唯一职责：根据 Command.type 返回对应的 Workflow 路由信息。
    不做任何 Workflow 的执行。

    Args:
        command: 已通过校验的 Command

    Returns:
        WorkflowRouting 对象，包含目标 Workflow 信息

    Raises:
        ValueError: Command 未通过校验或类型未知

    Usage:
        cmd = parse("新网站 淘宝 https://taobao.com 字段：标题")
        routing = dispatch(cmd)
        routing.workflow_name     # "create_site"
        routing.workflow_description  # "一键建站..."
    """
    # 检查 Command 是否已校验
    if command.status not in (CommandStatus.VALID, CommandStatus.PARSING):
        if command.status == CommandStatus.FAILED:
            raise ValueError(f"Command 已标记为失败，无法派发: {command.id}")
        if command.status == CommandStatus.COMPLETED:
            raise ValueError(f"Command 已完成，无需重复派发: {command.id}")

    # 查找 Workflow 路由
    entry = _WORKFLOW_REGISTRY.get(command.type)
    if entry is None:
        raise ValueError(f"未知的 Command 类型: {command.type}（未在 Workflow 注册表中找到）")

    workflow_name, workflow_desc = entry

    # 检查 Workflow 是否已实现
    is_implemented = _is_workflow_implemented(workflow_name)

    # 更新 Command 元信息
    command.metadata.workflow_name = workflow_name
    command.status = CommandStatus.DISPATCHED

    return WorkflowRouting(
        command_id=command.id,
        command_type=command.type,
        workflow_name=workflow_name,
        workflow_description=workflow_desc,
        is_implemented=is_implemented,
    )


def _is_workflow_implemented(workflow_name: str) -> bool:
    """检查 Workflow 是否已实现

    当前（Milestone 1）：全部 Workflow 均未实现。
    未来（Milestone 3+）：按 Milestone 逐步实现并更新此函数。

    Args:
        workflow_name: Workflow 名称

    Returns:
        True 表示已实现，False 表示尚未实现
    """
    # Milestone 1：所有 Workflow 均未实现
    # 未来实现后更新此列表
    implemented_workflows: set[str] = set()
    return workflow_name in implemented_workflows


class Dispatcher:
    """Command 分发器

    保留为类的形式，便于 future 扩展（如注入依赖、日志记录）。

    当前的使用方式为函数式（dispatch），
    同时也支持实例化调用：

        dispatcher = Dispatcher()
        routing = dispatcher.dispatch(cmd)
    """

    def dispatch(self, command: Command) -> WorkflowRouting:
        return dispatch(command)
