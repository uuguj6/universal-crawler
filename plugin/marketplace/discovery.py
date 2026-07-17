"""PluginDiscovery — 插件发现服务（Stub）"""

from __future__ import annotations

from typing import Optional

from plugin.marketplace.models import (
    PluginManifest, DiscoveryResult, DiscoverySource,
)


class PluginDiscovery:
    async def discover_local(self, path: str = "") -> DiscoveryResult:
        return DiscoveryResult.ok(manifests=[])

    async def discover_compatible(self, version: str = "2.0.0") -> DiscoveryResult:
        return DiscoveryResult.ok(manifests=[])

    async def search(self, query: str) -> DiscoveryResult:
        return DiscoveryResult.ok(manifests=[])

    async def get_by_name(self, name: str) -> Optional[PluginManifest]:
        return None
