"""MarketplaceValidator — 插件市场和清单校验器"""

from __future__ import annotations

from dataclasses import dataclass, field

from plugin.marketplace.models import PluginManifest


@dataclass
class MarketplaceValidationReport:
    is_valid: bool
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)

    def __bool__(self) -> bool:
        return self.is_valid


class MarketplaceValidator:
    def validate_manifest(self, manifest: PluginManifest) -> MarketplaceValidationReport:
        errors = []
        warnings = []

        if not manifest.name:
            errors.append("name 不能为空")
        if not manifest.version:
            errors.append("version 不能为空")
        if not manifest.entry_point:
            warnings.append("entry_point 为空，插件可能无法加载")
        if not manifest.author:
            warnings.append("author 为空")

        for dep in manifest.dependencies.dependencies:
            if not dep.name:
                errors.append("依赖项名称不能为空")

        return MarketplaceValidationReport(is_valid=len(errors) == 0, errors=errors, warnings=warnings)

    def validate_compatibility(self, manifest: PluginManifest, system_version: str = "2.0.0") -> MarketplaceValidationReport:
        errors = []
        if manifest.compatible_min > system_version:
            errors.append(f"插件需要 {manifest.compatible_min}+，当前系统版本 {system_version}")
        return MarketplaceValidationReport(is_valid=len(errors) == 0, errors=errors)
