"""SeleniumCapability — Selenium 能力与兼容性模型"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum


class SeleniumCapability(str, Enum):
    BROWSER_AUTOMATION = "browser_automation"
    DOM_ACCESS = "dom_access"
    ELEMENT_INTERACTION = "element_interaction"
    NAVIGATION = "navigation"
    SCREENSHOT = "screenshot"
    SESSION_MANAGEMENT = "session_management"
    JAVASCRIPT_EXECUTION = "javascript_execution"
    FRAME_SWITCHING = "frame_switching"
    WAIT_MECHANISMS = "wait_mechanisms"
    COOKIE_MANAGEMENT = "cookie_management"
    ALERT_HANDLING = "alert_handling"
    MOBILE_EMULATION = "mobile_emulation"


@dataclass
class SeleniumCompatibility:
    workflow_compatible: bool = True
    execution_compatible: bool = True
    resource_pipeline_compatible: bool = True
    export_compatible: bool = False
    understanding_compatible: bool = True
    notes: str = ""

    @classmethod
    def default(cls) -> SeleniumCompatibility:
        return cls(
            workflow_compatible=True,
            execution_compatible=True,
            resource_pipeline_compatible=True,
            export_compatible=False,
            understanding_compatible=True,
            notes="Selenium 可协助页面分析和 DOM 提取，但不处理数据导出",
        )


@dataclass
class SeleniumFeatureSet:
    capabilities: set[SeleniumCapability] = field(default_factory=set)
    timeout_seconds: int = 30
    version: str = "4.30.0"
    compatibility: SeleniumCompatibility = field(default_factory=SeleniumCompatibility.default)
    supported_browsers: list[str] = field(default_factory=lambda: ["chrome", "firefox", "edge", "safari"])

    @classmethod
    def default(cls) -> SeleniumFeatureSet:
        return cls(
            capabilities={
                SeleniumCapability.BROWSER_AUTOMATION,
                SeleniumCapability.DOM_ACCESS,
                SeleniumCapability.ELEMENT_INTERACTION,
                SeleniumCapability.NAVIGATION,
                SeleniumCapability.JAVASCRIPT_EXECUTION,
                SeleniumCapability.FRAME_SWITCHING,
                SeleniumCapability.WAIT_MECHANISMS,
                SeleniumCapability.COOKIE_MANAGEMENT,
            },
        )

    def has(self, cap: SeleniumCapability) -> bool:
        return cap in self.capabilities
