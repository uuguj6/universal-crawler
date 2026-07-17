"""
Plugin Metadata — Plugin 元信息与能力模型

定义 Plugin 的身份信息、能力声明和依赖关系。
Registry 和 Manager 基于这些信息管理 Plugin。
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Optional


class PluginCapability(str, Enum):
    """Plugin 能力枚举

    声明 Plugin 能够做什么。
    Registry 通过 Capability 进行能力查询。
    """
    CRAWLER = "crawler"
    """网页采集"""
    PARSER = "parser"
    """数据解析"""
    DOWNLOADER = "downloader"
    """资源下载"""
    EXPORTER = "exporter"
    """数据导出"""
    ANALYZER = "analyzer"
    """页面分析"""
    RESOURCE = "resource"
    """资源提供"""
    SELECTOR = "selector"
    """选择器生成"""
    TRANSFORMER = "transformer"
    """数据转换"""
    SCHEDULER = "scheduler"
    """任务调度"""
    NOTIFIER = "notifier"
    """通知推送"""


@dataclass
class PluginCapabilitySet:
    """Plugin 能力集合

    声明 Plugin 提供的一组能力。
    支持运行时能力检测。

    Usage:
        caps = PluginCapabilitySet(
            capabilities={PluginCapability.CRAWLER, PluginCapability.PARSER}
        )
        if caps.has(PluginCapability.CRAWLER):
            print("此 Plugin 可以采集")
    """
    capabilities: set[PluginCapability] = field(default_factory=set)

    def has(self, capability: PluginCapability) -> bool:
        """检查是否包含指定能力"""
        return capability in self.capabilities

    def add(self, capability: PluginCapability) -> None:
        """添加能力"""
        self.capabilities.add(capability)

    def remove(self, capability: PluginCapability) -> None:
        """移除能力"""
        self.capabilities.discard(capability)

    @property
    def names(self) -> list[str]:
        return sorted([c.value for c in self.capabilities])

    @property
    def count(self) -> int:
        return len(self.capabilities)

    def __iter__(self):
        return iter(self.capabilities)


@dataclass
class PluginMetadata:
    """Plugin 元信息

    每个 Plugin 必须提供此元信息。
    用于注册、查询和版本管理。

    Usage:
        meta = PluginMetadata(
            name="taobao_crawler",
            version="1.0.0",
            author="community",
            description="淘宝商品采集插件",
        )
    """
    name: str = ""
    """Plugin 名称（唯一标识）"""
    version: str = "1.0.0"
    """Plugin 版本号（语义化版本）"""
    author: str = "unknown"
    """作者"""
    description: str = ""
    """描述"""
    compatible_min: str = "2.0.0"
    """最低兼容产品版本"""
    capabilities: PluginCapabilitySet = field(default_factory=PluginCapabilitySet)
    """能力声明"""
    dependencies: list[str] = field(default_factory=list)
    """依赖的其他 Plugin 名称列表"""
    homepage: str = ""
    """项目主页"""
    license: str = ""
    """开源协议"""

    def to_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "version": self.version,
            "author": self.author,
            "description": self.description,
            "compatible_min": self.compatible_min,
            "capabilities": self.capabilities.names,
            "dependencies": list(self.dependencies),
        }
