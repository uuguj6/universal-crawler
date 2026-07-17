"""
ResourceFilter — 资源过滤器

根据 DSL 中的 "资源：" 指令和配置，
筛选出需要处理的资源类型。
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional

from resource.models import ResourceType, ResourceMetadata, ResourceRequest


@dataclass
class FilterRule:
    """过滤规则"""
    include_types: set[ResourceType] = field(default_factory=set)
    """包含的资源类型（空表示全部）"""
    exclude_types: set[ResourceType] = field(default_factory=set)
    """排除的资源类型"""
    max_size: int = 0
    """最大文件大小（0 表示不限制）"""
    min_size: int = 0
    """最小文件大小（0 表示不限制）"""
    url_pattern: str = ""
    """URL 匹配模式（空表示不限制）"""


@dataclass
class FilterReport:
    """过滤报告"""
    total: int = 0
    passed: int = 0
    filtered_out: int = 0
    by_type: int = 0
    by_size: int = 0
    by_url: int = 0


class ResourceFilter:
    """资源过滤器

    根据规则筛选需要处理的资源。

    Usage:
        filter = ResourceFilter()
        passed, rejected = filter.filter(resources, rule)
    """

    def filter(
        self,
        resources: list[ResourceMetadata],
        rule: Optional[FilterRule] = None,
    ) -> tuple[list[ResourceMetadata], list[ResourceMetadata]]:
        """筛选资源

        Args:
            resources: 待筛选的资源列表
            rule: 过滤规则（None 表示全部通过）

        Returns:
            (通过的资源, 拒绝的资源) 元组
        """
        if rule is None:
            return list(resources), []

        passed: list[ResourceMetadata] = []
        rejected: list[ResourceMetadata] = []

        for res in resources:
            if self._passes(res, rule):
                passed.append(res)
            else:
                rejected.append(res)

        return passed, rejected

    def filter_request(
        self,
        request: ResourceRequest,
        rule: Optional[FilterRule] = None,
    ) -> ResourceRequest:
        """筛选请求中的资源"""
        passed, _ = self.filter(request.resources, rule)
        return ResourceRequest(
            resources=passed,
            filter_types=request.filter_types,
            site_name=request.site_name,
            output_dir=request.output_dir,
            config=request.config,
        )

    def _passes(self, resource: ResourceMetadata, rule: FilterRule) -> bool:
        """检查单个资源是否通过过滤"""
        # 类型过滤
        if rule.include_types and resource.resource_type not in rule.include_types:
            return False
        if resource.resource_type in rule.exclude_types:
            return False
        # 大小过滤
        if rule.max_size > 0 and resource.size > rule.max_size:
            return False
        if rule.min_size > 0 and resource.size < rule.min_size:
            return False
        return True

    def create_rule_from_dsl(
        self,
        resource_types: list[str],
    ) -> FilterRule:
        """从 DSL 资源指令创建过滤规则"""
        types = set()
        for t in resource_types:
            try:
                types.add(ResourceType(t.lower()))
            except ValueError:
                for rt in ResourceType:
                    if rt.value == t.lower():
                        types.add(rt)
                        break
        return FilterRule(include_types=types)
