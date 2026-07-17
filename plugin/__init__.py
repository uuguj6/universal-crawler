"""
plugin — Plugin SDK Foundation

Plugin 是 Universal Crawler 的扩展机制。
所有第三方能力通过 Plugin 接入，不得修改 Core。

Plugin Runtime 选择器: Workflow -> RuntimeSelector -> Plugin Engine -> Site Config -> Result
Credential Manager: 统一凭证管理入口
"""

from plugin.base import BasePlugin
from plugin.metadata import (
    PluginMetadata,
    PluginCapability,
    PluginCapabilitySet,
)
from plugin.registry import PluginRegistry, create_default_registry
from plugin.manager import PluginManager, create_default_manager
from plugin.context import PluginContext
from plugin.result import PluginResult, PluginStatus

__all__ = [
    "BasePlugin",
    "PluginMetadata",
    "PluginCapability",
    "PluginCapabilitySet",
    "PluginRegistry",
    "create_default_registry",
    "PluginManager",
    "create_default_manager",
    "PluginContext",
    "PluginResult",
    "PluginStatus",
]
