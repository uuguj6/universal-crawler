"""MarketplaceManager — 插件市场管理器（Stub）"""

from __future__ import annotations

from typing import Optional

from plugin.marketplace.models import (
    PluginManifest, DiscoveryResult,
)
from plugin.marketplace.discovery import PluginDiscovery
from plugin.marketplace.validator import MarketplaceValidator


class MarketplaceManager:
    def __init__(
        self,
        discovery: Optional[PluginDiscovery] = None,
        validator: Optional[MarketplaceValidator] = None,
    ) -> None:
        self._discovery = discovery or PluginDiscovery()
        self._validator = validator or MarketplaceValidator()

    @property
    def discovery(self) -> PluginDiscovery:
        return self._discovery

    @property
    def validator(self) -> MarketplaceValidator:
        return self._validator

    async def discover(self) -> DiscoveryResult:
        return await self._discovery.discover_local()

    async def search(self, query: str) -> DiscoveryResult:
        return await self._discovery.search(query)

    async def install(self, name: str) -> DiscoveryResult:
        return DiscoveryResult.failed("安装功能尚未实现（Stub）")

    async def validate(self, manifest: PluginManifest) -> bool:
        report = self._validator.validate_manifest(manifest)
        if not report:
            return False
        report2 = self._validator.validate_compatibility(manifest)
        return bool(report2) if report2 else report.is_valid


def create_default_manager() -> MarketplaceManager:
    return MarketplaceManager()
