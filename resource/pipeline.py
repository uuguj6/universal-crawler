"""
ResourcePipeline — 统一资源处理流水线

Workflow 通过 ResourcePipeline 处理资源，不得直接操作。
Pipeline 负责资源的过滤、路由和结果汇总。

数据流:
    Workflow
        ↓
    ResourcePipeline.process(request)
        ├── ResourceFilter.filter()
        ├── ResourceRegistry lookup
        └── ResourceResult
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional

from resource.models import (
    ResourceType,
    ResourceMetadata,
    ResourceRequest,
    ResourceResult,
    ResourceStatus,
)
from resource.filter import ResourceFilter, FilterRule
from resource.registry import ResourceRegistry


@dataclass
class PipelineConfig:
    """流水线配置"""
    enabled: bool = True
    """是否启用资源处理"""
    max_resources: int = 1000
    """最大处理资源数"""
    default_output_dir: str = ""
    """默认输出目录"""


@dataclass
class PipelineReport:
    """流水线执行报告"""
    total: int = 0
    processed: int = 0
    skipped: int = 0
    failed: int = 0
    types_found: list[str] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)


class ResourcePipeline:
    """资源处理流水线

    Workflow 通过此 Pipeline 处理所有资源。

    Usage:
        pipeline = ResourcePipeline()
        result = await pipeline.process(request)
        if result.success:
            print(f"处理完成: {result.processed}/{result.total}")
    """

    def __init__(
        self,
        registry: Optional[ResourceRegistry] = None,
        resource_filter: Optional[ResourceFilter] = None,
        config: Optional[PipelineConfig] = None,
    ) -> None:
        self._registry = registry or ResourceRegistry()
        self._filter = resource_filter or ResourceFilter()
        self._config = config or PipelineConfig()

    @property
    def registry(self) -> ResourceRegistry:
        return self._registry

    @property
    def filter(self) -> ResourceFilter:
        return self._filter

    @property
    def config(self) -> PipelineConfig:
        return self._config

    async def process(
        self,
        request: ResourceRequest,
    ) -> ResourceResult:
        """处理资源请求

        Args:
            request: 资源处理请求

        Returns:
            ResourceResult 对象
        """
        if not self._config.enabled:
            return ResourceResult(success=True, total=request.count, skipped=request.count)

        if request.is_empty:
            return ResourceResult(success=True, total=0)

        # 1. 根据配置的 filter_types 过滤
        if request.filter_types:
            rule = FilterRule(include_types=set(request.filter_types))
            filtered_request = self._filter.filter_request(request, rule)
        else:
            filtered_request = request

        resources = filtered_request.resources
        if not resources:
            return ResourceResult(
                success=True,
                total=request.count,
                processed=0,
                skipped=request.count,
            )

        # 2. 统计资源类型分布
        type_counts: dict[ResourceType, int] = {}
        for res in resources:
            type_counts[res.resource_type] = type_counts.get(res.resource_type, 0) + 1

        # 3. 路由到注册的处理器（Stub: 不实际处理）
        processed = 0
        failed = 0
        output_files: list[str] = []

        for res in resources:
            handlers = self._registry.get(res.resource_type)
            if handlers:
                # 有注册的处理器时，标记为已处理（Stub）
                processed += 1
            else:
                # 无处理器时跳过
                continue

        skipped = len(request.resources) - processed - failed

        return ResourceResult(
            success=failed == 0,
            total=len(request.resources),
            processed=processed,
            skipped=skipped,
            failed=failed,
            output_files=output_files,
        )

    async def process_urls(
        self,
        urls: list[str],
        site_name: str = "",
        filter_types: Optional[list[ResourceType]] = None,
    ) -> ResourceResult:
        """从 URL 列表创建资源请求并处理

        Args:
            urls: 资源 URL 列表
            site_name: 来源站点
            filter_types: 需要处理的资源类型

        Returns:
            ResourceResult
        """
        resources = []
        for url in urls:
            ext = self._guess_extension(url)
            res_type = ResourceType.from_extension(ext)
            resources.append(ResourceMetadata(
                url=url,
                resource_type=res_type,
                filename=url.split("/")[-1] if "/" in url else url,
                source_url=url,
            ))
        request = ResourceRequest(
            resources=resources,
            filter_types=filter_types or [],
            site_name=site_name,
        )
        return await self.process(request)

    @staticmethod
    def _guess_extension(url: str) -> str:
        """从 URL 猜测文件扩展名"""
        import os
        _, ext = os.path.splitext(url.split("?")[0].split("#")[0])
        return ext.lower()


def create_default_pipeline() -> ResourcePipeline:
    """创建默认的资源处理流水线"""
    return ResourcePipeline(
        registry=ResourceRegistry(),
        resource_filter=ResourceFilter(),
    )
