"""plugin.runtime — Plugin Runtime & Lifecycle Framework

包含两类组件:
  1. Plugin 实例运行时生命周期管理（RuntimeManager）
  2. Plugin Engine 选择器（RuntimeSelector）— 新增
"""

from plugin.runtime.models import (
    RuntimeState, RuntimeStatus,
    RuntimeContext, RuntimeSession,
    RuntimeResult, RuntimeMetrics,
)
from plugin.runtime.manager import RuntimeManager, create_default_manager
from plugin.runtime.validator import RuntimeValidator
from plugin.runtime.selector import (
    RuntimeSelector,
    RuntimeSelection,
    RuntimeEngineType,
    Capability,
)
from plugin.runtime.config import RuntimeConfig

__all__ = [
    "RuntimeState", "RuntimeStatus",
    "RuntimeContext", "RuntimeSession",
    "RuntimeResult", "RuntimeMetrics",
    "RuntimeManager", "create_default_manager",
    "RuntimeValidator",
    "RuntimeSelector",
    "RuntimeSelection",
    "RuntimeEngineType",
    "Capability",
    "RuntimeConfig",
]
