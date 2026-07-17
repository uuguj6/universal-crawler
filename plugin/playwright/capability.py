"""PlaywrightCapability — Playwright 能力模型"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum


class PlaywrightCapability(str, Enum):
    BROWSER_LAUNCH = "browser_launch"
    PAGE_NAVIGATION = "page_navigation"
    DOM_EXTRACTION = "dom_extraction"
    SCREENSHOT = "screenshot"
    PDF_GENERATION = "pdf_generation"
    NETWORK_INTERCEPTION = "network_interception"
    COOKIE_MANAGEMENT = "cookie_management"
    EVALUATE_SCRIPT = "evaluate_script"
    FORM_INTERACTION = "form_interaction"
    WAIT_STRATEGY = "wait_strategy"
    MULTI_PAGE = "multi_page"
    TRACE_VIEWER = "trace_viewer"


@dataclass
class PlaywrightFeatureSet:
    capabilities: set[PlaywrightCapability] = field(default_factory=set)
    timeout_seconds: int = 30
    version: str = "1.42.0"
    supported_browsers: list[str] = field(default_factory=lambda: ["chromium", "firefox", "webkit"])

    @classmethod
    def default(cls) -> PlaywrightFeatureSet:
        return cls(
            capabilities={
                PlaywrightCapability.BROWSER_LAUNCH,
                PlaywrightCapability.PAGE_NAVIGATION,
                PlaywrightCapability.DOM_EXTRACTION,
                PlaywrightCapability.SCREENSHOT,
                PlaywrightCapability.COOKIE_MANAGEMENT,
                PlaywrightCapability.EVALUATE_SCRIPT,
                PlaywrightCapability.WAIT_STRATEGY,
                PlaywrightCapability.MULTI_PAGE,
            },
        )

    def has(self, cap: PlaywrightCapability) -> bool:
        return cap in self.capabilities
