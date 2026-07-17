"""
Command 数据模型

定义了整个 Universal Crawler 统一的 Command 模型。
所有用户输入（自然语言、CLI、API、MCP）最终都转换为 Command。

Command 是 Interface Layer → Command Layer → Workflow Layer 之间的
唯一通信载体。
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Optional


class CommandType(str, Enum):
    """Command 类型枚举

    对应 Product Vision 中的 7 条 DSL 指令。
    永远不增加、不删除、不重命名。
    这是整个系统唯一承认的 7 种意图。

    扩展规则:
        - 只在架构评审批准后增加
        - 最多 10 种（Product Vision 宪法第 8 条）
        - 永远向后兼容
    """

    CREATE_SITE = "CREATE_SITE"
    """创建全新的采集任务。对应 DSL: "新网站..." """

    DEBUG = "DEBUG"
    """调试采集（2 条预览）。对应 DSL: "预览..." """

    FULL_RUN = "FULL_RUN"
    """全量采集。对应 DSL: "全量..." """

    CHANGE_KEYWORD = "CHANGE_KEYWORD"
    """替换搜索关键词。对应 DSL: "...换关键词：..." """

    REANALYZE = "REANALYZE"
    """重新分析页面并更新选择器。对应 DSL: "重新分析..." """

    REBUILD = "REBUILD"
    """完全重建站点适配。对应 DSL: "重新生成..." """

    EXPORT = "EXPORT"
    """导出已有数据为指定格式。对应 DSL: "...导出..." """

    # ── 扩展预留 ──────────────────────────────────────────────────────
    # 未来扩展在此处追加，格式如下：
    # SCHEDULE = "SCHEDULE"       # V4: 定时任务
    # MERGE = "MERGE"             # V4: 多源合并

    @classmethod
    def has_value(cls, value: str) -> bool:
        return value in cls._value2member_map_


class CommandStatus(str, Enum):
    """Command 生命周期状态

    对应 Architecture Blueprint 第 4.4 节的 Command 生命周期。
    """
    PARSING = "PARSING"
    """正在解析自然语言 → Command"""
    VALID = "VALID"
    """已通过合法性校验"""
    DISPATCHED = "DISPATCHED"
    """已派发给 Workflow Engine"""
    RUNNING = "RUNNING"
    """Workflow 正在执行"""
    COMPLETED = "COMPLETED"
    """执行完成（成功或失败）"""
    FAILED = "FAILED"
    """校验或执行失败"""


class CommandSource(str, Enum):
    """Command 来源类型

    标识 Command 从什么渠道进入系统。
    """
    NL = "nl"
    """自然语言（Claude 对话）"""
    CLI = "cli"
    """命令行"""
    API = "api"
    """REST API"""
    MCP = "mcp"
    """MCP 协议"""
    TEST = "test"
    """测试"""


@dataclass
class CommandParams:
    """Command 参数

    根据 CommandType 不同，必填参数不同（由 Validator 检查）。
    所有字段都有默认值 None，Parser 只填识别的部分，
    由 Validator 判断哪些是必须的。
    """

    site_name: Optional[str] = None
    """站点中文名。用于输出目录命名和用户识别。"""

    url: Optional[str] = None
    """入口 URL。采集起始页面地址。"""

    fields: list[str] = field(default_factory=list)
    """用户期望采集的字段名列表（中文）。"""

    keyword: Optional[str] = None
    """搜索关键词。用于 CHANGE_KEYWORD 和搜索类站点。"""

    output_format: Optional[str] = None
    """输出格式。可选: csv / json / excel。"""

    site_path: Optional[str] = None
    """站点在 sites/ 下的路径（已有站点时使用）。"""

    resource: Optional[str] = None
    """资源标识符（未来扩展用）。"""

    # ── 扩展预留 ──────────────────────────────────────────────────────
    # extra: dict = field(default_factory=dict)
    # 未来扩展参数放在这里，不修改现有字段


@dataclass
class CommandMetadata:
    """Command 元信息

    包含 Command 的溯源和处理信息。
    """

    source: CommandSource = CommandSource.NL
    """Command 来源"""

    origin: str = ""
    """原始用户输入（自然语言原文或 CLI 参数原文）"""

    version: str = "2.0"
    """Command Schema 版本号。用于向后兼容。"""

    workflow_name: Optional[str] = None
    """目标 Workflow 名称（由 Dispatcher 填充）"""


@dataclass
class Command:
    """统一的 Command 模型

    这是整个系统中唯一被承认的输入格式。
    所有接口层的输入（自然语言、CLI、API、MCP）最终都转换为本类型。

    使用方式:

        # 方式一：通过 Parser 从自然语言解析
        from command import parse
        cmd = parse("新网站 淘宝 https://taobao.com 字段：标题、价格")

        # 方式二：直接构造（CLI / API / MCP 使用）
        from command import Command, CommandType, CommandParams
        cmd = Command(
            type=CommandType.CREATE_SITE,
            params=CommandParams(url="https://taobao.com", fields=["标题", "价格"]),
        )

        # 方式三：从 CLI 参数解析
        from command import parse_from_cli
        cmd = parse_from_cli(site="douban", mode="full")
    """

    id: str = field(default_factory=lambda: f"cmd_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{uuid.uuid4().hex[:6]}")
    """全局唯一标识。格式: cmd_YYYYMMDD_HHMMSS_xxxxxx"""

    type: CommandType = CommandType.CREATE_SITE
    """Command 类型"""

    origin: str = ""
    """原始用户输入原文"""

    params: CommandParams = field(default_factory=CommandParams)
    """Command 参数"""

    metadata: CommandMetadata = field(default_factory=CommandMetadata)
    """Command 元信息"""

    status: CommandStatus = CommandStatus.PARSING
    """Command 当前生命周期状态"""

    timestamp: datetime = field(default_factory=datetime.now)
    """Command 创建时间"""

    def is_valid(self) -> bool:
        """快捷判断 Command 是否通过校验"""
        return self.status in (CommandStatus.VALID, CommandStatus.DISPATCHED)

    def mark_valid(self) -> None:
        """标记为已通过校验"""
        self.status = CommandStatus.VALID

    def mark_dispatched(self) -> None:
        """标记为已派发"""
        self.status = CommandStatus.DISPATCHED

    def mark_completed(self) -> None:
        """标记为已完成"""
        self.status = CommandStatus.COMPLETED

    def mark_failed(self) -> None:
        """标记为失败"""
        self.status = CommandStatus.FAILED

    def summary(self) -> str:
        """返回 Command 的人类可读摘要"""
        parts = [f"[{self.type.value}]"]
        if self.params.site_name:
            parts.append(self.params.site_name)
        if self.params.url:
            parts.append(self.params.url)
        if self.params.fields:
            fields_str = "、".join(self.params.fields[:5])
            if len(self.params.fields) > 5:
                fields_str += f"...共{len(self.params.fields)}个字段"
            parts.append(f"字段:{fields_str}")
        if self.params.keyword:
            parts.append(f"关键词:{self.params.keyword}")
        if self.params.output_format:
            parts.append(f"输出:{self.params.output_format}")
        return " | ".join(parts)
