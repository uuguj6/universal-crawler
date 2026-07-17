"""BrowserUseCapability — Browser Use 能力与兼容性模型"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum


class BrowserUseCapability(str, Enum):
    """Browser Use 支持的具体能力"""
    BROWSER_AUTOMATION = "browser_automation"
    NAVIGATION = "navigation"
    INTERACTION = "interaction"
    SCREENSHOT = "screenshot"
    DOM_ACCESS = "dom_access"
    SESSION_MANAGEMENT = "session_management"
    JAVASCRIPT_EXECUTION = "javascript_execution"
    NETWORK_CONTROL = "network_control"
    COOKIE_MANAGEMENT = "cookie_management"
    FORM_FILLING = "form_filling"


@dataclass
class BrowserCompatibility:
    """Browser Use 与系统各组件的兼容性声明"""
    workflow_compatible: bool = True
    execution_compatible: bool = True
    resource_pipeline_compatible: bool = True
    export_compatible: bool = False
    understanding_compatible: bool = True
    notes: str = ""

    @classmethod
    def default(cls) -> BrowserCompatibility:
        return cls(
            workflow_compatible=True,
            execution_compatible=True,
            resource_pipeline_compatible=True,
            export_compatible=False,
            understanding_compatible=True,
            notes="Browser Use 可协助 Understanding Engine 进行 DOM 分析，但自身不处理导出",
        )


@dataclass
class BrowserUseFeatureSet:
    """Browser Use 功能特性声明"""
    capabilities: set[BrowserUseCapability] = field(default_factory=set)
    max_sessions: int = 5
    timeout_seconds: int = 30
    version: str = "0.5.0"
    compatibility: BrowserCompatibility = field(default_factory=BrowserCompatibility.default)
    supported_browsers: list[str] = field(default_factory=lambda: ["chromium"])

    @classmethod
    def default(cls) -> BrowserUseFeatureSet:
        return cls(
            capabilities={
                BrowserUseCapability.BROWSER_AUTOMATION,
                BrowserUseCapability.NAVIGATION,
                BrowserUseCapability.INTERACTION,
                BrowserUseCapability.DOM_ACCESS,
                BrowserUseCapability.JAVASCRIPT_EXECUTION,
                BrowserUseCapability.COOKIE_MANAGEMENT,
            },
        )

    def has(self, cap: BrowserUseCapability) -> bool:
        return cap in self.capabilities
