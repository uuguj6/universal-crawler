"""
site_config — 站点配置管理系统

所有站点配置统一通过 ConfigManager 读写。
Workflow / Preview / FullRun / Plugin 不得直接读写配置文件。
"""

from site_config.models import (
    SiteConfigData,
    FieldMapping,
    OutputConfig,
    WorkflowSettings,
    PaginationSettings,
    ConfigMetadata,
    ConfigVersion,
)
from site_config.manager import (
    ConfigManager,
    create_default_manager,
)
from site_config.validator import (
    ConfigValidator,
    ConfigValidationReport,
)

__all__ = [
    "SiteConfigData",
    "FieldMapping",
    "OutputConfig",
    "WorkflowSettings",
    "PaginationSettings",
    "ConfigMetadata",
    "ConfigVersion",
    "ConfigManager",
    "create_default_manager",
    "ConfigValidator",
    "ConfigValidationReport",
]
