"""PlaywrightPlugin — Playwright Plugin 封装（真实实现）

通过 PlaywrightEngine + CredentialManager 提供浏览器自动化能力。
替代之前所有 sites/*/adapter.py 中的 Playwright 逻辑。
"""

from __future__ import annotations

from typing import Optional

from plugin.base import BasePlugin
from plugin.metadata import PluginMetadata, PluginCapability, PluginCapabilitySet
from plugin.context import PluginContext
from plugin.result import PluginResult
from plugin.playwright.adapter import PlaywrightAdapter, PlaywrightAdapterConfig, AdapterResult
from plugin.playwright.engine import PlaywrightEngine
from plugin.credential.manager import CredentialManager


PLAYWRIGHT_CAPABILITIES = PluginCapabilitySet({
    PluginCapability.CRAWLER,
    PluginCapability.PARSER,
    PluginCapability.ANALYZER,
    PluginCapability.DOWNLOADER,
    PluginCapability.RESOURCE,
})


class PlaywrightPlugin(BasePlugin):
    metadata = PluginMetadata(
        name="playwright",
        version="2.0.0",
        author="universal_crawler",
        description="Playwright 浏览器自动化插件 — 浏览器生命周期管理 + Cookie注入 + JS执行 + DOM提取",
        capabilities=PLAYWRIGHT_CAPABILITIES,
    )
    capabilities = PLAYWRIGHT_CAPABILITIES

    def __init__(self) -> None:
        super().__init__()
        self._adapter: Optional[PlaywrightAdapter] = None

    async def initialize(self) -> None:
        self._adapter = PlaywrightAdapter(
            engine=PlaywrightEngine(),
            credential_mgr=CredentialManager(),
        )

    async def execute(self, context: PluginContext) -> PluginResult:
        if self._adapter is None:
            return PluginResult.failed("Playwright 未初始化")
        result = await self._adapter.execute(context)
        if result.plugin_result:
            return result.plugin_result
        return PluginResult.failed(error=result.error or "Playwright 执行失败")
