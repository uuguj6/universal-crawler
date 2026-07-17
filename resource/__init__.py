"""
resource — 统一资源处理流水线

负责资源的统一管理、过滤和路由。
Workflow 通过 Resource Pipeline 处理资源，不得直接操作。
"""

from resource.models import (
    ResourceType,
    ResourceStatus,
    ResourceMetadata,
    ResourceRequest,
    ResourceResult,
)
from resource.pipeline import (
    ResourcePipeline,
    PipelineConfig,
    PipelineReport,
    create_default_pipeline,
)
from resource.filter import ResourceFilter, FilterRule, FilterReport
from resource.registry import ResourceRegistry

__all__ = [
    "ResourceType",
    "ResourceStatus",
    "ResourceMetadata",
    "ResourceRequest",
    "ResourceResult",
    "ResourcePipeline",
    "PipelineConfig",
    "PipelineReport",
    "create_default_pipeline",
    "ResourceFilter",
    "FilterRule",
    "FilterReport",
    "ResourceRegistry",
]
