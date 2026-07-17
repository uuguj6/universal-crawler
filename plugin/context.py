"""
PluginContext — Plugin 运行上下文

Plugin 在执行过程中通过 Context 获取系统资源。
Context 隔离 Plugin 与 Core 的直接接触。
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Optional


@dataclass
class PluginContext:
    """Plugin 运行上下文

    所有 Plugin 通过 Context 与系统交互。
    Context 提供 Plugin 所需的全部信息和资源访问入口。

    Usage:
        context = PluginContext(
            site_name="淘宝",
            url="https://taobao.com",
            config={"key": "value"},
        )
    """
    site_name: str = ""
    """目标站点名称"""
    url: str = ""
    """目标 URL"""
    site_path: str = ""
    """sites/ 下的路径"""
    fields: list[str] = field(default_factory=list)
    """目标字段列表"""
    config: dict[str, Any] = field(default_factory=dict)
    """插件配置"""
    settings: dict[str, Any] = field(default_factory=dict)
    """运行时设置"""
    extra: dict[str, Any] = field(default_factory=dict)
    """扩展字段"""

    @property
    def is_ready(self) -> bool:
        """Context 是否可用"""
        return bool(self.site_name or self.url)
